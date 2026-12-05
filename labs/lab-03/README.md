# Laboratório 03 — Processamento central de pedidos e persistência

> Capítulo 3 de 4 · execução em 04/12/2026 · diário de bordo AWS · versão documental 0.4

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 02](../lab-02/README.md) · [Lab 04 →](../lab-04/README.md)

## Arquitetura apresentada no Laboratório 03

![Arquitetura de referência apresentada no terceiro laboratório](../../assets/architectures/lab-03/lab-03-arquitetura-processamento-central-pedidos.png)

*Figura A.03 — Referência didática fornecida pela Escola da Nuvem, apresentada no terceiro dia. Mostra a arquitetura completa. Autorização de publicação ainda não verificada.*

**Como ler a arquitetura:** encontre o barramento de eventos no centro do desenho. Siga o ramo superior direito: regra → fila de pedidos pendentes → Lambda de processamento → tabela de pedidos. A saída lateral da fila representa a DLQ. Os ramos de alteração e cancelamento são assunto do próximo capítulo. A Lambda que aparece depois da FIFO, apesar do rótulo no desenho, valida pedidos, não arquivos.

## 1. De pedidos validados a pedidos armazenados

Até aqui tínhamos duas maneiras de receber pedidos: um cliente fazia uma requisição HTTP ou enviava um arquivo ao S3. Ambas chegavam ao mesmo ponto: a Lambda 02 publicava NovoPedidoValidado no EventBridge.

Imagine uma pizzaria. Já temos o balcão que recebe encomendas, a conferência dos ingredientes pedidos e o anúncio para a cozinha de que a comanda está correta. Só falta a cozinha registrar que trabalhou nela. Uma comanda validada não é uma pizza pronta. A diferença parece pequena, mas é exatamente o que vamos aprender hoje.

O Lab 03 adiciona esse consumidor central. Não estamos implementando estoque real, pagamento ou cálculo de frete: a lógica de negócio é simulada e o resultado é persistido. A infraestrutura é real, a pizza continua imaginária.

```mermaid
flowchart TD
    A["Lab 01: API Gateway e Lambda 01"] --> F["SQS FIFO compartilhada"]
    B["Lab 02: S3, SQS Standard e Lambda 03"] --> F
    F --> V["Lambda 02: validação"]
    V -->|"NovoPedidoValidado"| EB["EventBridge Classic"]
    subgraph L3["Lab 03: processamento central"]
        EB --> R["Regra: source + detail-type"]
        R --> Q["SQS Standard: pendentes"]
        Q --> L["Lambda 04"]
        Q -. "falhas persistentes" .-> D["DLQ Standard"]
        L --> T["DynamoDB: pedidos"]
    end
    T --> N["Lab 04: alterações e cancelamentos"]
```

*Diagrama autoral simplificado. O último vínculo indica a reutilização futura da tabela, não uma notificação originada pelo DynamoDB.*

### Dependências e entregas

| Recurso | Origem | Responsabilidade |
|---|---|---|
| API REST, Lambda 01 | Lab 01 | Receber o pedido individual |
| S3, Standard de arquivos, Lambda 03 | Lab 02 | Normalizar pedidos recebidos em lote |
| FIFO e Lambda 02 | Lab 01 | Validar o formato comum |
| Barramento Classic | Lab 01 | Receber eventos de negócio |
| Role de processamento | Lab 03 | Autorizar consumo e gravação |
| Standard de pendentes e DLQ | Lab 03 | Buffer de trabalho e isolamento de falhas |
| DynamoDB pedidos | Lab 03 | Armazenar estado final, reutilizado no Lab 04 |
| Lambda 04 | Lab 03 | Consumir, simular processamento e persistir |
| Regra e role de destino | Lab 03 | Encaminhar apenas eventos correspondentes |

**Pré-requisitos:** conta de laboratório autorizada, região us-east-1 e os recursos dos [Labs 01](../lab-01/README.md) e [02](../lab-02/README.md). Os nomes usam o identificador gabrielfalcao; em outra conta, adapte os recursos e as permissões. Não é um script de provisionamento automatizado.

### Navegação

- [IAM — identidade e confiança](#iam)
- [SQS — fila principal e DLQ](#sqs)
- [DynamoDB — tabela de pedidos](#dynamodb)
- [Permissões específicas](#permissoes)
- [Lambda 04 — código e configuração](#lambda)
- [EventBridge — roteamento](#eventbridge)
- [Testes ponta a ponta](#testes)
- [Aprendizados, limites e próximos passos](#aprendizados)
- [Apêndice — código e políticas](#apendice)

<a id="iam"></a>

## 2. IAM — primeiro, a identidade da função

### O que é e por que vem antes da Lambda?

IAM é o controle de acesso da AWS. Já o conhecemos nos dois primeiros capítulos. Agora precisamos de uma identidade específica para a função que vai trabalhar na fila de pendentes e na tabela de pedidos. Uma role é como um crachá que o serviço assume temporariamente. A trust policy diz quem pode usar o crachá; as permission policies dizem o que se pode fazer com ele.

Se eu apenas criar a função, ela não ganha automaticamente acesso a todas as filas ou tabelas. Esse é um bom exemplo de que autenticação (quem é você?) e autorização (o que você pode fazer?) não são a mesma coisa.

### Passo a passo no console

1. IAM → Funções → Criar função.
2. Selecionei Serviço da AWS e o caso de uso Lambda, para que o serviço seja a entidade confiável.
3. Associei AWSLambdaBasicExecutionRole. Ela permite gravar logs no CloudWatch; sem isso, investigar o código seria bem mais difícil.
4. Nomeei a função IAM lambda-processa-pedidos-role-gabrielfalcao. Após criar a fila e o banco, voltei para adicionar a política específica (seção 5).
5. Conferi a relação de confiança na aba correspondente. A ação sts:AssumeRole possibilita credenciais temporárias para a execução.

A primeira foto foi coletada depois da adição da segunda política. Ela mostra o estado final da role, não a sequência temporal de todos os cliques.

**Figura 03.001 — Role de processamento**

![Figura 03.001 — Role de processamento](../../assets/screenshots/lab-03/lab-03-001-iam-role-processa-pedidos.png)

*Criada em 04/12 às 12h44 (UTC-3); duas políticas associadas: AWSLambdaBasicExecutionRole e SQSReadDynamoWritePedidosDB-gabrielfalcao.*

**Figura 03.002 — Relação de confiança**

![Figura 03.002 — Relação de confiança](../../assets/screenshots/lab-03/lab-03-002-iam-trust-processa-pedidos.png)

*O principal lambda.amazonaws.com pode executar sts:AssumeRole. Isso autoriza a adoção da identidade, não as operações SQS ou DynamoDB.*

A role não precisa conter chaves de acesso no código Python. Quando o Boto3 executa na Lambda, usa as credenciais fornecidas pelo ambiente. Leia mais sobre políticas no [Lab 01](../lab-01/README.md).

<a id="sqs"></a>

## 3. Amazon SQS — uma nova fila, uma responsabilidade diferente

### Por que não reutilizar a FIFO de validação?

A FIFO antiga recebe pedidos ainda em validação. Esta nova fila recebe eventos já validados, prontos para o processamento central. Se misturarmos os dois trabalhos, os consumidores teriam de adivinhar o estágio de cada mensagem. Separar filas ajuda a separar responsabilidades e retentativas.

A Standard oferece entrega pelo menos uma vez e ordenação de melhor esforço. Não garante ordem estrita nem ausência de duplicatas. Neste exercício não exigimos ordem entre pedidos independentes, então a Standard é adequada. Um sistema real ainda precisa de proteção contra reprocessamento.

### Passo 1 — criar a DLQ

No SQS, criei primeiro pedidos-pendentes-dlq-gabrielfalcao como Standard. Uma Dead-letter Queue é a fila que separa mensagens que não puderam ser processadas dentro do limite de recebimentos. Ela não resolve a falha sozinha; funciona mais como uma bancada de investigação. A DLQ precisa existir para podermos referenciá-la na fila principal.

**Figura 03.004 — DLQ Standard**

![Figura 03.004 — DLQ Standard](../../assets/screenshots/lab-03/lab-03-004-sqs-pendentes-dlq.png)

*Nome pedidos-pendentes-dlq-gabrielfalcao, tipo Padrão e criptografia SSE-SQS. A captura não expõe o timeout da DLQ.*

### Passo 2 — criar a fila principal e vincular a DLQ

Criei pedidos-pendentes-queue-gabrielfalcao como Standard, habilitei a DLQ e selecionei a fila criada no passo anterior. As configurações recuperadas mostram:

| Campo | Valor observado | Por que importa |
|---|---|---|
| Visibility timeout | 70 s | Após receber a mensagem, o consumidor tem uma janela em que ela fica invisível para outros. |
| Retenção | 4 dias | Tempo máximo de permanência da mensagem na fila. |
| Atraso de entrega | 0 s | Sem atraso adicional para a disponibilidade inicial. |
| Espera do recebimento | 0 s | Configuração da fila; o polling do mapeamento Lambda é gerenciado pelo serviço. |
| Tamanho máximo | 1024 KiB | Limite do conteúdo de cada mensagem, não de toda a fila. |
| Criptografia | SSE-SQS | Criptografia em repouso gerenciada pelo SQS. |
| Maximum receives | 3 | Limite de recebimentos antes de eventual encaminhamento para a DLQ. |

**Por que 70 segundos?** A Lambda será configurada com timeout de 60 s. A invisibilidade precisa comportar o tempo de execução, para reduzir a possibilidade de outro consumidor receber o mesmo trabalho enquanto o primeiro ainda processa. Usamos 70 s na prática, mas não é um dimensionamento robusto para produção: a recomendação da AWS é pelo menos seis vezes o timeout da função, mais a janela de lote quando configurada. Neste caso, 360 s sem janela configurada seria um ponto de partida para avaliação, não uma mudança já realizada.

**Figura 03.005 — Fila principal Standard**

![Figura 03.005 — Fila principal Standard](../../assets/screenshots/lab-03/lab-03-005-sqs-pendentes-main.png)

*Fila pedidos-pendentes-queue-gabrielfalcao, SSE-SQS e indicação de DLQ habilitada.*

**Figura 03.006 — Parâmetros da fila**

![Figura 03.006 — Parâmetros da fila](../../assets/screenshots/lab-03/lab-03-006-sqs-pendentes-configuration.png)

*Visibilidade de 70 s, retenção de 4 dias, atraso de 0 s, espera de recebimento de 0 s e limite de 1024 KiB.*

**Figura 03.007 — Redrive policy**

![Figura 03.007 — Redrive policy](../../assets/screenshots/lab-03/lab-03-007-sqs-pendentes-redrive-policy.png)

*DLQ de pendentes selecionada, com número máximo de recebimentos igual a 3. Configuração não equivale a teste de redirecionamento.*

### Passo 3 — verificar quem pode acessar a fila

A política baseada em recurso observada contém o statement padrão da conta proprietária. Não é a mesma política de execução da Lambda. Esta fica na própria fila e declara um principal; a política IAM que veremos adiante fica associada a uma identidade.

O EventBridge usa uma role de destino configurada no console (seção 7), e a Lambda usa outra role para consumir. Dois serviços, duas autorizações diferentes. A política padrão da fila é preservada; não inventamos um statement de serviço que não aparece na captura.

**Figura 03.008 — Política de acesso da fila**

![Figura 03.008 — Política de acesso da fila](../../assets/screenshots/lab-03/lab-03-008-sqs-pendentes-access-policy.png)

*Statement padrão do proprietário da conta. Não aparece autorização direta para o principal events.amazonaws.com; a integração observada usa a role do destino.*

**Cuidado:** DLQ da fila SQS trata falhas persistentes de consumo. Uma eventual DLQ configurada no destino EventBridge trataria falhas de entrega do roteador. São pontos diferentes. Nesta implementação, não configuramos uma DLQ no destino do EventBridge.

<a id="dynamodb"></a>

## 4. Amazon DynamoDB — onde o pedido passa a ter estado

### Por que criar outra tabela?

O Lab 02 já usa DynamoDB, mas aquela tabela responde: “o arquivo foi validado?”. Agora queremos responder: “qual é o estado deste pedido?”. Um arquivo pode conter vários pedidos; são entidades diferentes. Misturar os dois na mesma tabela sem um modelo deliberado confundiria o propósito de cada registro.

DynamoDB é um banco NoSQL gerenciado. Uma tabela guarda itens, compostos de atributos. A chave primária permite localizar um item. Usamos somente a chave de partição pedidoId, como String: um pedido tem um identificador e pode ser consultado por ele. Não é necessário criar colunas para todos os demais atributos no momento da criação.

### Passo a passo

1. DynamoDB → Tabelas → Criar tabela.
2. Nomeei pedidos-db-gabrielfalcao.
3. Defini pedidoId como chave de partição do tipo String, sem chave de ordenação.
4. Mantive as configurações padrão e aguardei a tabela ficar ativa.
5. Copiei o nome para a variável de ambiente da Lambda e o ARN para a política IAM.

| Configuração observada | Significado |
|---|---|
| Sob demanda (on-demand) | Capacidade gerenciada, sem provisionar manualmente unidades de leitura e escrita para o exercício. |
| Classe Standard | Classe de tabela para uso geral. |
| Chave de propriedade da AWS | Criptografia em repouso com chave controlada pelo serviço. |
| PITR desativado | Não configuramos recuperação para um ponto no tempo. |
| TTL desativado | Não configuramos expiração automática dos itens. |
| Streams desativado | Não configuramos fluxo de mudanças dos itens. |
| Proteção contra exclusão desativada | Não há essa proteção adicional contra exclusão da tabela. |
| Sem índices adicionais ou réplicas | O modelo do exercício usa a chave primária, sem replicação multirregional. |

**Figura 03.009 — Visão geral DynamoDB**

*Original preservado em `lab-03-009-dynamodb-pedidos-overview.png`; não incorporado por privacidade.*

*Tabela ativa, pedidoId String, sem sort key, modo sob demanda, PITR desativado e quatro itens na captura retrospectiva. Original reservado por nomes de outros alunos na lista lateral.*

**Figura 03.010 — Chave de partição**

![Figura 03.010 — Chave de partição](../../assets/screenshots/lab-03/lab-03-010-dynamodb-pedidos-partition-key.png)

*Recorte mostra pedidoId (String), o identificador de cada pedido.*

**Figura 03.011 — Capacidade e configuração adicional**

![Figura 03.011 — Capacidade e configuração adicional](../../assets/screenshots/lab-03/lab-03-011-dynamodb-pedidos-capacity.png)

*Sob demanda, classe Standard, chave de propriedade da AWS, zero índices, Streams/TTL/proteção contra exclusão desativados. Criação em 04/12 às 12:47:46 BRT.*

A tabela é identificada por um ARN nas permissões, mas pelo nome na chamada Table do Boto3. O ARN é o identificador de recurso para autorização; o nome é suficiente para selecionar a tabela na região configurada pelo SDK.

**PutItem não é UpdateItem.** O primeiro pode criar ou substituir integralmente um item de mesma chave; o segundo altera atributos selecionados. Nosso Lab 03 usa PutItem. No próximo capítulo usaremos UpdateItem para alteração e cancelamento. A escolha é importante: se um evento de criação for reentregue depois de um cancelamento, a escrita sem condição pode sobrescrever o estado. Isso é uma limitação real do desenho atual.

<a id="permissoes"></a>

## 5. IAM — fechar as permissões depois de criar os recursos

Agora sabemos exatamente quais recursos serão acessados. Voltei à role de processamento, abri Permissões → Adicionar permissões → Criar política em linha e configurei o JSON SQSReadDynamoWritePedidosDB-gabrielfalcao.

| Ação | Tradução para a prática |
|---|---|
| sqs:ReceiveMessage | Ler mensagens da fila. |
| sqs:DeleteMessage | Permitir que a integração remova mensagens após sucesso. |
| sqs:GetQueueAttributes | Consultar propriedades da fila necessárias à integração. |
| dynamodb:PutItem | Gravar o pedido; ação realmente usada no código. |
| dynamodb:UpdateItem | Alterar atributos de um item; concedida, mas não chamada pela Lambda 04. |
| dynamodb:GetItem | Ler item pela chave; concedida, mas não chamada pela Lambda 04. |

A política restringe as ações à fila de pendentes e à tabela de pedidos. Isso é melhor que uma permissão genérica sobre todos os recursos. Ainda assim, uma política de produção poderia remover UpdateItem e GetItem da role desta função porque o código não os utiliza.

**Figura 03.003 — Política de execução**

![Figura 03.003 — Política de execução](../../assets/screenshots/lab-03/lab-03-003-iam-policy-sqs-dynamodb.png)

*Dois statements permitem consumir a fila de pendentes e operar na tabela de pedidos específica. A captura mostra as seis ações do JSON.*

O JSON foi transcrito da foto e está no [apêndice](#apendice) e em [policies/lab-03](../../policies/lab-03/). O ID de conta foi substituído nos arquivos JSON por 000000000000. Esse marcador deve ser trocado na reprodução autorizada; não é um ID de conta válido para implantar o laboratório.

<a id="lambda"></a>

## 6. AWS Lambda 04 — transformar o evento em registro

### 6.1. Criar e configurar a função

A função recebe as mensagens que o EventBridge enviou para a nova fila. Ela não precisa saber se o pedido começou pela API ou pelo S3. Basta entender o contrato comum e o envelope de eventos. Esse é o benefício de todo o trabalho dos dois primeiros capítulos.

1. Lambda → Criar função → criar do zero.
2. Nome: processa-pedidos-lambda-gabrielfalcao. Runtime Python 3.12, arquitetura x86_64.
3. Escolhi a role existente lambda-processa-pedidos-role-gabrielfalcao.
4. No editor, inseri o código e publiquei com Deploy.
5. Em Configuração → Variáveis de ambiente, defini DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao.
6. Na configuração geral, aumentei o timeout para 60 s. Mantive 128 MB de memória e 512 MB de armazenamento temporário.

| Configuração | O que significa |
|---|---|
| Python 3.12 | Ambiente que interpreta o código Python. |
| x86_64 | Arquitetura do ambiente de execução. |
| lambda_function.lambda_handler | Arquivo e função de entrada que o runtime chama. |
| 128 MB | Memória de execução; capacidade de CPU se relaciona à memória configurada. |
| 512 MB /tmp | Espaço efêmero, não armazenamento permanente. |
| 60 s | Limite de uma invocação, diferente do timeout de visibilidade da fila. |
| DYNAMODB_TABLE_NAME | Configuração externa ao código; não é uma credencial. |

O arquivo versionado tem nome descritivo [processa-pedidos-lambda.py](../../src/lab-03/processa-pedidos-lambda.py). Para publicar manualmente com o handler observado, o conteúdo precisa estar em lambda_function.py no ambiente Lambda. O código preservado é a versão enviada pelo aluno sem o bloco temporário de falha do Lab 04; não houve nova implantação nesta documentação.

**Figura 03.012 — Visão geral da Lambda 04**

![Figura 03.012 — Visão geral da Lambda 04](../../assets/screenshots/lab-03/lab-03-012-lambda-processamento-overview.png)

*Função processa-pedidos-lambda-gabrielfalcao com SQS conectada; zero layers.*

**Figura 03.013 — Configuração geral da Lambda**

![Figura 03.013 — Configuração geral da Lambda](../../assets/screenshots/lab-03/lab-03-013-lambda-processamento-configuration.png)

*128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 minuto, SnapStart None.*

**Figura 03.014 — Runtime e handler**

![Figura 03.014 — Runtime e handler](../../assets/screenshots/lab-03/lab-03-014-lambda-processamento-runtime.png)

*Python 3.12, x86_64, lambda_function.lambda_handler, gerenciamento de runtime automático.*

**Figura 03.015 — Variável de ambiente**

![Figura 03.015 — Variável de ambiente](../../assets/screenshots/lab-03/lab-03-015-lambda-processamento-environment.png)

*DYNAMODB_TABLE_NAME aponta para pedidos-db-gabrielfalcao. Consulta em 05/12 às 18:32 BRT.*

**Figura 03.016 — Perfil de execução**

![Figura 03.016 — Perfil de execução](../../assets/screenshots/lab-03/lab-03-016-lambda-processamento-execution-role.png)

*Role lambda-processa-pedidos-role-gabrielfalcao e ações de CloudWatch Logs para criar grupo/stream e gravar registros.*

### 6.2. Entender o envelope antes de entender o Python

No primeiro laboratório, a mensagem da FIFO carregava os dados do pedido diretamente no body. Agora, a mensagem contém o evento completo do EventBridge. É como receber uma encomenda dentro de uma caixa, com uma etiqueta identificando de onde veio. O body é a caixa; detail contém o pedido.

Exemplo didático simplificado (não é um log original):

```json
{
  "Records": [
    {
      "messageId": "exemplo-id",
      "body": "{\"source\":\"lab.aula1.pedidos.validacao\",\"detail-type\":\"NovoPedidoValidado\",\"time\":\"2026-12-04T16:01:50Z\",\"detail\":{\"pedidoId\":\"EXEMPLO\",\"clienteId\":\"C001\",\"itens\":[{\"item\":\"Produto\",\"qtd\":1}]}}"
    }
  ]
}
```

Repare que body é uma string JSON dentro do evento SQS. Para acessar detail, o código precisa interpretar essa string antes. Se tentarmos acessar pedidoId diretamente em record, não estaremos procurando no lugar correto.

### 6.3. Ler o código em pequenas partes

| Trecho | O que faz e por que |
|---|---|
| import json | Converte texto JSON em estruturas Python. |
| import os | Lê variáveis de ambiente; o nome da tabela fica fora do código. |
| import boto3 | SDK usado para conversar com a AWS. |
| datetime, timezone | Gera timestamp UTC explícito. |
| boto3.resource('dynamodb').Table(...) | Prepara uma referência à tabela fora do handler, que pode ser reutilizada em invocações do mesmo ambiente. |
| lambda_handler(event, context) | Ponto de entrada. Event contém o lote de registros; context informa sobre a invocação. |
| for record in event['Records'] | Processa cada mensagem do lote. |
| pedido_data = {} | Reinicia a variável a cada registro para que o log de erro não reutilize o pedido anterior. |
| json.loads(record['body']) | Converte o envelope EventBridge em dicionário Python. |
| detail e pedidoId | Verifica se existem dados mínimos do pedido; se faltarem, pula o registro. |
| status_processamento | Define PEDIDO_PROCESSADO; é uma simulação, não uma transação de pagamento ou estoque. |
| item_to_put | Monta o registro com origem, itens e timestamps. |
| item_final | Remove atributos com valor None. |
| table.put_item(Item=item_final) | Persiste o item, podendo substituir outro com a mesma chave. |
| except + raise | Registra erros de JSON ou técnicos e relança a exceção para o mapeamento reconhecer a falha. |

### 6.4. O que vai para o banco?

| Atributo | Origem / significado |
|---|---|
| pedidoId | Chave primária, convertida em string. |
| clienteId | Identificador de cliente convertido em string. |
| itens | Lista de produtos/quantidades, ou lista vazia por padrão. |
| statusPedido | PEDIDO_PROCESSADO para a execução simulada. |
| origem | Valor recebido; API como padrão. |
| nomeArquivoOriginal | Nome original, quando enviado pelo fluxo S3. |
| timestampCriacaoEvento | Campo time do EventBridge; fallback para timestamp do pedido ou momento atual. |
| timestampProcessamento | Momento calculado pela Lambda em UTC. |

Duas sutilezas: o código converte clienteId ausente em string "None", e não valida novamente todos os itens. Ele confia parcialmente nas validações anteriores. O filtro remove None reais, mas não a string "None". Em produção, validaríamos o contrato e usaríamos escrita condicional/idempotência. Não alterei silenciosamente o código para esconder esses pontos.

### 6.5. Gatilho SQS: o consumidor que não precisa de while infinito

Em Configuração → Gatilhos, associei a fila de pendentes à função. O event source mapping é uma configuração gerenciada: o serviço Lambda consulta a fila, entrega um lote ao handler e remove mensagens de uma execução bem-sucedida.

O roteiro previa batch size 1. A foto 017, porém, mostra **batch size 10**. Não sabemos se o valor permaneceu assim desde o dia do teste ou foi alterado posteriormente. Documentamos o valor observado em 05/12; não o valor desejado. Essa é uma ótima oportunidade de aprender a ler a configuração de verdade.

| Parâmetro | Observado | Consequência |
|---|---|---|
| Estado | Enabled | O mapeamento está ativo. |
| Tamanho do lote | 10 | Até dez mensagens por invocação, sujeito aos limites e disponibilidade. |
| Janela de lote | Nenhuma | Sem espera adicional configurada para agrupar mensagens. |
| Relatar falhas de itens | Não | Sem partial batch response; uma exceção pode fazer o lote inteiro voltar a ser entregue. |
| Destino de falha | Nenhum | A rota de falhas persistentes configurada aqui é a DLQ da fila. |

**Figura 03.017 — Event source mapping**

![Figura 03.017 — Event source mapping](../../assets/screenshots/lab-03/lab-03-017-lambda-processamento-sqs-trigger.png)

*Gatilho habilitado, lote de 10, nenhuma janela configurada, sem relatório parcial de falhas e sem destino de falha na integração. Diverge do lote 1 planejado.*

Imagine um lote de três pedidos. O primeiro é gravado, o segundo falha, e a exceção interrompe a execução. Sem resposta de falhas parciais, o primeiro também pode reaparecer. O exemplo mostra por que SQS Standard e PutItem sem condição exigem atenção à idempotência. Não foi um teste executado no laboratório.

Outro detalhe: os continue para detail ou pedidoId ausentes não lançam erro, então o consumidor pode confirmar essas mensagens como processadas. Retornar statusCode 200 também não é uma resposta à requisição HTTP inicial; o mapeamento SQS avalia o sucesso da invocação, e não interpreta esse número como contrato HTTP.

<a id="eventbridge"></a>

## 7. EventBridge — escolher quem recebe cada evento

### 7.1. Barramento, regra e destino

O barramento funciona como o lugar onde acontecimentos são publicados. A regra verifica se o acontecimento corresponde ao seu filtro. O destino é para onde o evento correspondente será entregue. Não são três nomes para a mesma coisa.

No Lab 01, a Lambda 02 já publicava o evento com Source e DetailType. Aqui construímos a ligação que transforma esse anúncio em trabalho para a fila. Sem uma regra correspondente, o sucesso de PutEvents não prova que houve processamento posterior.

### 7.2. Configuração passo a passo

1. EventBridge → Barramentos de eventos → pedidos-event-bus-gabrielfalcao-classic.
2. Criei novo-pedido-validado-rule-gabrielfalcao como regra de eventos, habilitada.
3. No padrão personalizado JSON, usei os valores publicados pela Lambda 02.
4. Selecionei Serviço da AWS → Fila SQS → pedidos-pendentes-queue-gabrielfalcao.
5. Mantive como entrada Evento correspondente (o envelope completo).
6. Usei a role criada para a integração de destino, revisei e criei a regra.

```json
{
  "source": [
    "lab.aula1.pedidos.validacao"
  ],
  "detail-type": [
    "NovoPedidoValidado"
  ]
}
```

| Campo | Por que existe |
|---|---|
| source | Identifica a origem lógica do evento de validação, não o nome de um serviço AWS. |
| detail-type | Identifica o tipo de acontecimento. |
| Arrays de valores | O filtro aceita os valores declarados; os dois campos precisam corresponder. |

O padrão é a contraparte de Source e DetailType do código Python do Lab 01. Se escrever NovoPedidoValidado com uma letra diferente, o evento pode entrar no barramento mas não corresponder à regra. O EventBridge não é corretor ortográfico.

**Figura 03.018 — Regra e padrão de eventos**

![Figura 03.018 — Regra e padrão de eventos](../../assets/screenshots/lab-03/lab-03-018-eventbridge-rule-overview.png)

*Regra novo-pedido-validado-rule-gabrielfalcao habilitada no barramento Classic; o JSON source/detail-type também está visível nesta mesma tela.*

Não há foto 019 separada: a foto 018 já mostra o padrão. O JSON está também em [event-pattern.json](../../docs/architecture/lab-03-event-pattern.json).

### 7.3. Entrega do EventBridge à fila

**Figura 03.020 — Destino da regra**

![Figura 03.020 — Destino da regra](../../assets/screenshots/lab-03/lab-03-020-eventbridge-rule-target.png)

*Fila principal de pendentes, entrada Evento correspondente, role Amazon_EventBridge_Invoke_Sqs_89973571; nenhuma DLQ de destino do EventBridge.*

**Figura 03.021 — Role automática do EventBridge**

![Figura 03.021 — Role automática do EventBridge](../../assets/screenshots/lab-03/lab-03-021-iam-eventbridge-sqs-invoke-role.png)

*Role no caminho service-role, criada em 04/12 às 12h59, com política gerenciada pelo cliente do mesmo nome. A captura não mostra o JSON dessa política.*

A captura de destino mostra a role Amazon_EventBridge_Invoke_Sqs_89973571. Sua existência e a política gerenciada de mesmo nome estão na foto 021. A role de execução da Lambda, por outro lado, autoriza consumo e persistência. O EventBridge precisa de autorização para entregar à SQS, enquanto a Lambda precisa de autorização para receber e apagar da fila.

Não recuperamos o documento JSON interno da política gerenciada do EventBridge nem a trust policy dessa role; por isso não os apresentamos como se fossem transcritos. A entrega foi demonstrada pelos testes históricos. A fila não tem uma DLQ de destino do EventBridge; sua própria DLQ está configurada na seção 3.

<a id="testes"></a>

## 8. Testar as duas entradas — da API ou do S3 até o DynamoDB

A infraestrutura está conectada. Agora é hora de provar o que acontece quando enviamos um pedido. Os testes foram realizados em 04/12, por volta das 13h no horário de Brasília. O objetivo era verificar o caminho completo, não medir capacidade de produção.

### 8.1. Teste via API REST

No CloudShell, enviamos um POST para o recurso /dev/pedidos com o conteúdo registrado abaixo:

```json
{
  "pedidoId": "apiP001-gabrielfalcao",
  "clienteId": "clienteAPI-XYZ-gabrielfalcao",
  "itens": [
    {
      "item": "Produto X API",
      "qtd": 1
    }
  ]
}
```

Para reproduzir em uma conta autorizada, defina API_BASE_URL com a URL de invocação incluindo o estágio dev e execute o comando na pasta de testes:

```bash
curl -X POST "$API_BASE_URL/pedidos" \
  -H "Content-Type: application/json" \
  -d @pedido-api.json
```

A resposta registrada no dia foi:

```json
{
  "message": "Pedido recebido e enfileirado",
  "sqsMessageId": "c7b65358-5620-4476-a5f4-ddd4494d40db"
}
```

O retorno confirma enfileiramento no Lab 01, não persistência. A mensagem passou pela Lambda 02, pelo EventBridge e pela nova fila. Nos registros históricos da Lambda 04, o pedido apiP001-gabrielfalcao foi processado e armazenado com origem API e status PEDIDO_PROCESSADO.

### 8.2. Teste via arquivo S3

Preparei arquivo_pedidos_lab03.json com um pedido no formato do Lab 02 e fiz upload no bucket existente. A notificação envia à Standard de arquivos; a Lambda 03 baixa, valida e normaliza o pedido. A partir da FIFO, o fluxo é o mesmo da API.

```json
{
  "metadata_arquivo": {
    "data_geracao": "2026-12-04"
  },
  "lista_pedidos": [
    {
      "id_pedido_arquivo": "s3P003-gabrielfalcao",
      "id_cliente_arquivo": "clienteS3-ABC",
      "itens_pedido_arquivo": [
        {
          "sku": "PROD-S3-001",
          "qtd": 10
        }
      ]
    }
  ]
}
```

**Figura 03.026 — Payload do arquivo de teste**

![Figura 03.026 — Payload do arquivo de teste](../../assets/screenshots/lab-03/lab-03-026-test-s3-json-file.png)

*JSON com data 2026-12-04, s3P003-gabrielfalcao, clienteS3-ABC, SKU PROD-S3-001 e quantidade 10.*

**Figura 03.027 — Objeto armazenado**

![Figura 03.027 — Objeto armazenado](../../assets/screenshots/lab-03/lab-03-027-s3-lab03-uploaded-file.png)

*arquivo_pedidos_lab03.json presente no bucket do Lab 02, 406 bytes, última modificação em 04/12 às 13:02:55 BRT.*

A evidência do objeto mostra que ele está armazenado; por si só, não prova a persistência do pedido. O registro histórico do DynamoDB comprova a origem S3_FILE e o status PEDIDO_PROCESSADO do pedido s3P003-gabrielfalcao.

### 8.3. CloudWatch — acompanhar o pedido sem confundir identificadores

No CloudWatch, os grupos de logs relevantes são /aws/lambda/validacao-pedidos-lambda-gabrielfalcao e /aws/lambda/processa-pedidos-lambda-gabrielfalcao. O primeiro ajuda a verificar a publicação do fato; o segundo, a leitura do envelope e a gravação. Na prática, buscamos pedidoId e a mensagem de sucesso da persistência.

O ID do pedido pertence ao domínio da aplicação. O MessageId pertence à fila que recebeu uma mensagem; o mesmo pedido pode ter um MessageId na FIFO e outro na fila de pendentes. O EventId é o identificador do evento publicado. O RequestId identifica uma execução da Lambda. Aprender a correlacioná-los é mais importante do que decorar todos os códigos.

| Medida registrada na Lambda 04 | API | S3 |
|---|---|---|
| Horário do evento (UTC) | 16:01:50 | 16:02:56 |
| Horário da persistência (UTC) | 16:01:50.762293 | 16:02:57.018193 |
| Duration | 376,94 ms | 92 ms |
| Billed Duration | 797 ms | 93 ms |
| Init Duration | 419,86 ms | não registrada |
| Memória máxima utilizada | 90 MB | 90 MB |
| Recebimentos registrados | 1 | 1 |

A inicialização pode explicar diferenças de duração faturável. Não podemos concluir que o caminho S3 é mais rápido que o da API com apenas dois registros da Lambda central. A duração não inclui todo o caminho anterior.

Não recuperamos as imagens 023–025 e 028–029 nem a métrica 022 da regra. A comprovação histórica é textual, e os IDs e timestamps estão no arquivo [resultados.md](../../tests/lab-03/resultados.md). Nenhum print foi reconstruído. Não fizemos uma nova execução de teste durante a documentação.

### 8.4. DynamoDB — o resultado que procurávamos

Ao explorar a tabela em 04/12, os registros originais tinham os seguintes valores:

| Campo | Pedido via API | Pedido via S3 |
|---|---|---|
| pedidoId | apiP001-gabrielfalcao | s3P003-gabrielfalcao |
| origem | API | S3_FILE |
| statusPedido | PEDIDO_PROCESSADO | PEDIDO_PROCESSADO |
| itens | Produto X API × 1 | PROD-S3-001 × 10 |
| nomeArquivoOriginal | ausente | arquivo_pedidos_lab03.json |

**Figura 03.030 — Consulta retrospectiva de pedidos**

![Figura 03.030 — Consulta retrospectiva de pedidos](../../assets/screenshots/lab-03/lab-03-030-dynamodb-pedidos-final-results.png)

*Em 05/12 às 18h44, quatro itens retornados; origens API e S3_FILE visíveis. Status/timestamps não estão na área visível. Os dois pedidos adicionais são do Lab 04.*

> [!NOTE]
> A foto 030 foi tirada em 05/12, depois do Lab 04. Ela mostra quatro itens, incluindo os dois pedidos de teste de recuperação. Não exibe os status ou timestamps no recorte; os pedidos originais já haviam sido cancelado e alterado, respectivamente. O estado original acima vem dos registros textuais de 04/12. Não foi necessário modificar o banco para recriar o passado.

Duas origens diferentes, um consumidor e uma tabela final. Essa é a entrega funcional do terceiro laboratório.

<a id="aprendizados"></a>

## 9. O que aprendemos, o que falta provar e o que eu melhoraria

Não encontrei registro de um incidente novo de IAM no Lab 03 que precisasse de correção. O aprendizado de troubleshooting aqui foi principalmente interpretar as integrações e revisar os valores reais, como o lote de 10 e o destino do EventBridge. Não vou criar uma história de erro só porque fica bonita no currículo.

| Situação a investigar (exemplos didáticos) | Onde procurar |
|---|---|
| Evento publicado, mas não chega na fila | Regra habilitada, padrão source/detail-type, barramento, destino e autorização do EventBridge. |
| Mensagem fica disponível e Lambda não executa | Mapeamento habilitado, permissões SQS, métricas e visibilidade. |
| Lambda executa, mas não grava | Grupo de logs, variável da tabela, tipo da chave e permissão PutItem. |
| Mensagem retorna mais de uma vez | Timeout, exceções, política de recebimentos, idempotência e métricas da fila. |

**Melhorias futuras (não implementadas):** escrita condicional para evitar duplicatas e regressão de status, validação de contrato, resposta de falhas parciais, visibilidade dimensionada com folga, alarmes e logs estruturados sem imprimir envelopes completos. A chave por pedidoId facilita consulta, mas não é um histórico de versões. Também seria importante avaliar GetItem/UpdateItem excedentes na role, PITR conforme necessidade, e eventual DLQ de entrega do EventBridge.

### Evidências e transparência

- 23 de 30 capturas numeradas recebidas, 22 abertas no capítulo. Foto 009 reservada porque mostra nomes de outros alunos; os recortes 010 e 011 preservam detalhes de configuração sem a listagem lateral.
- A foto 019 está coberta pela 018. Seis outras capturas ficaram indisponíveis.
- Uma arquitetura de referência movida para a pasta definitiva; 23 capturas mantidas nas pastas originais e sem alteração dos bytes.
- O código é a versão fornecida pelo aluno, restaurada sem a falha temporária do Lab 04; não foi extraído novamente da AWS. Políticas documentais foram transcritas das imagens com ID de conta substituído.
- A configuração da DLQ de pendentes está comprovada; o redirecionamento de uma mensagem não está. Nenhum teste de carga foi executado.
- As capturas são retrospectivas. Os originais contêm identificadores da conta educacional; a revisão de privacidade do repositório e histórico permanece pendente. Autorização de publicação do diagrama didático não verificada.

[Inventário individual de evidências](../../docs/inventario-evidencias-lab-03.md) · [Testes e registros](../../tests/lab-03/resultados.md) · [Arquivos Python](../../src/lab-03/) · [Políticas JSON](../../policies/lab-03/)

## 10. O que entregamos ao próximo capítulo

Agora temos uma tabela de pedidos que as próximas Lambdas podem consultar e atualizar. O Lab 04 vai reutilizar o barramento e a tabela, acrescentando regras e filas para CancelarPedido e AlterarPedido. Não vamos criar quatro sistemas diferentes: cada laboratório amplia o mesmo sistema.

[Continue para o Lab 04 →](../lab-04/README.md)

<a id="apendice"></a>

## Apêndice — código completo e políticas

As imagens e explicações ficam abertas. Apenas os arquivos integrais podem ser recolhidos. Consulte as versões nos diretórios src, policies e tests para reaproveitamento.

<a id="codigo-lambda-04"></a>

### Lambda 04 — processamento central

O handler interpreta o body SQS, extrai detail, prepara os dados do pedido, grava com PutItem e relança erros técnicos. O código usa timestamps UTC conscientes do fuso e reinicializa pedido_data em cada registro. Mantivemos o código real, sem o bloco temporário de falha controlada.

<details>
<summary><strong>Ver código Python completo</strong></summary>

```python
import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print(f"Evento SQS (pedidos pendentes) recebido: {event}")

    for record in event['Records']:

        pedido_data = {}

        try:

            # Interpretar o evento EventBridge recebido pela SQS
            eventbridge_event = json.loads(record['body'])

            print(
                f"Evento EventBridge recebido via SQS: "
                f"{eventbridge_event}"
            )

            # Extrair os detalhes reais do pedido
            if 'detail' not in eventbridge_event:

                print(
                    f"Erro: Campo 'detail' não encontrado "
                    f"no evento: {eventbridge_event}"
                )

                continue

            pedido_data = eventbridge_event['detail']

            print(f"Processando detalhes do pedido: {pedido_data}")

            pedido_id = pedido_data.get('pedidoId')

            if not pedido_id:

                print(
                    f"Erro: pedidoId não encontrado nos "
                    f"detalhes do evento: {pedido_data}"
                )

                continue

            # Simular a lógica de processamento do pedido
            status_processamento = "PEDIDO_PROCESSADO"

            print(
                f"Lógica de processamento para pedido "
                f"{pedido_id} concluída (simulada)."
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            # Preparar os dados para persistência
            item_to_put = {

                'pedidoId': str(pedido_id),

                'clienteId': str(
                    pedido_data.get('clienteId')
                ),

                'itens': pedido_data.get('itens', []),

                'statusPedido': status_processamento,

                'origem': pedido_data.get('origem', 'API'),

                'nomeArquivoOriginal': pedido_data.get(
                    'nomeArquivoOriginal'
                ),

                'timestampCriacaoEvento': eventbridge_event.get(
                    'time',
                    pedido_data.get(
                        'timestamp',
                        timestamp_atual
                    )
                ),

                'timestampProcessamento': timestamp_atual
            }

            # Remover atributos com valor None
            item_final = {
                k: v
                for k, v in item_to_put.items()
                if v is not None
            }

            # Persistir o pedido no DynamoDB
            table.put_item(Item=item_final)

            print(
                f"Pedido {pedido_id} salvo/atualizado "
                f"no DynamoDB com status "
                f"{status_processamento}."
            )

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            pedido_id_para_log = 'N/A'

            if isinstance(pedido_data, dict):

                pedido_id_para_log = pedido_data.get(
                    'pedidoId',
                    'N/A'
                )

            print(
                f"Erro geral ao processar registro "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id_para_log}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de pedidos pendentes concluído'
    }
```

</details>

### Relação de confiança da Lambda

Autoriza lambda.amazonaws.com a assumir a role. Não concede acesso a filas ou tabelas.

<details>
<summary><strong>Ver JSON da trust policy</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "lambda.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

</details>

### Permissões específicas da Lambda

Seis ações, divididas entre a fila de pendentes e a tabela de pedidos. Os ARNs têm o ID de conta substituído.

<details>
<summary><strong>Ver JSON da política de execução</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:GetQueueAttributes"
      ],
      "Resource": "arn:aws:sqs:us-east-1:000000000000:pedidos-pendentes-queue-gabrielfalcao"
    },
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:000000000000:table/pedidos-db-gabrielfalcao"
    }
  ]
}
```

</details>

### Política de acesso SQS

Statement padrão observado da conta proprietária, não uma política nova de entrega EventBridge. A integração tem uma role própria; seu JSON não foi recuperado.

<details>
<summary><strong>Ver JSON da política da fila</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Id": "__default_policy_ID",
  "Statement": [
    {
      "Sid": "__owner_statement",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::000000000000:root"
      },
      "Action": "SQS:*",
      "Resource": "arn:aws:sqs:us-east-1:000000000000:pedidos-pendentes-queue-gabrielfalcao"
    }
  ]
}
```

</details>

---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 02](../lab-02/README.md) · [Lab 04 →](../lab-04/README.md)
