# Laboratório 04 — Alteração, cancelamento e resiliência

> Capítulo 4 de 4 · execução em 04/12/2026 · diário de bordo AWS · documentação v0.5

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 03](../lab-03/README.md)

## Arquitetura apresentada no Laboratório 04

![Arquitetura de referência apresentada no quarto laboratório](../../assets/architectures/lab-04/lab-04-arquitetura-alteracao-cancelamento-resiliencia.png)

*Figura A.04 — Diagrama didático da Escola da Nuvem, mostrando o projeto completo. Autorização de publicação não verificada.*

**Como ler a figura:** encontre o EventBridge no centro. Observe os três caminhos à direita: o superior processa pedidos (Lab 03); os outros dois cancelam e alteram pedidos (Lab 04). Cada caminho tem sua fila de trabalho, uma Lambda e uma DLQ associada à fila. Todos escrevem na tabela de pedidos já criada. O rótulo de validação de arquivos depois da FIFO no desenho refere-se, na nossa implementação, à Lambda 02 de validação de pedidos. A Lambda 03 é a verdadeira responsável pelos arquivos.

## 1. Da criação ao ciclo de vida de um pedido

Nos primeiros capítulos aprendemos a receber pedidos pela API e pelo S3, transformar seus dados em um formato comum e armazená-los. Agora imagine que o cliente da nossa pizzaria muda de ideia: troca o sabor ou cancela a encomenda. Não queremos criar uma pizza fantasma nem começar outro sistema do zero.

Vamos adicionar dois caminhos independentes que atualizam o pedido existente. O EventBridge seleciona o destino; a SQS guarda a solicitação; a Lambda faz a alteração no DynamoDB. Cada serviço continua com uma responsabilidade pequena e compreensível.

```mermaid
flowchart LR
    O[Eventos enviados pelo console] --> EB[EventBridge Classic Lab 01]
    EB -->|NovoPedidoValidado| P[SQS pendentes Lab 03]
    P --> L4[Lambda 04]
    P -. falhas .-> DP[DLQ pendentes]
    EB -->|CancelarPedido| RC[Regra cancelamento]
    EB -->|AlterarPedido| RA[Regra alteração]
    RC --> QC[SQS cancelamento]
    RA --> QA[SQS alteração]
    QC --> L5[Lambda 05]
    QA --> L6[Lambda 06]
    QC -. falhas .-> DC[DLQ cancelamento]
    QA -. falhas .-> DA[DLQ alteração]
    L4 -->|PutItem| DB[DynamoDB pedidos Lab 03]
    L5 -->|UpdateItem| DB
    L6 -->|UpdateItem| DB
```

*Diagrama autoral do trecho de processamento e operações. A entrada NovoPedidoValidado vem da Lambda 02 dos Labs 01/02 (omitida para clareza). Os eventos de operação foram enviados pelo console, não por novos endpoints REST. Setas pontilhadas mostram configurações de isolamento, não redirecionamentos comprovados.*

### Dependências e entregas

| Recurso | Origem | Responsabilidade |
|---|---|---|
| API REST, FIFO e Lambda 02 | Lab 01 | Entrada e validação central |
| S3 e Lambda 03 | Lab 02 | Entrada alternativa |
| EventBridge Classic | Lab 01 | Barramento compartilhado |
| Fila de pendentes, DLQ e Lambda 04 | Lab 03 | Processamento inicial; alvo do teste de falha |
| DynamoDB pedidos | Lab 03 | Estado dos pedidos existentes |
| Role compartilhada | Lab 04 | Autorizar as duas funções de operação |
| Quatro filas Standard | Lab 04 | Duas filas de trabalho e duas DLQs |
| Duas Lambdas | Lab 04 | Cancelar e alterar pedidos |
| Duas regras e duas roles de entrega | Lab 04 | Roteamento das operações |

**Pré-requisitos:** conta AWS autorizada, us-east-1 e recursos dos [Labs 01](../lab-01/README.md), [02](../lab-02/README.md) e [03](../lab-03/README.md), incluindo pedidos previamente persistidos. Não é um projeto de produção nem um script de implantação automática.

### Navegação

- [IAM e permissões](#iam)
- [Fila de cancelamento](#fila-cancela)
- [Lambda 05](#lambda-05)
- [Regra de cancelamento](#regra-cancela)
- [Fila de alteração](#fila-altera)
- [Lambda 06](#lambda-06)
- [Regra de alteração](#regra-altera)
- [Testes de operações](#testes)
- [Falha controlada e recuperação](#resiliencia)
- [Estado integrado e aprendizados](#resultados)
- [Apêndice de códigos e políticas](#apendice)

<a id="iam"></a>

## 2. IAM — preparar a identidade das duas Lambdas

### O que precisamos autorizar?

IAM controla quem pode fazer o quê. Uma role é uma identidade que o serviço assume temporariamente; a trust policy permite que Lambda a assuma. As políticas de permissões autorizam as operações específicas. Não basta criar a função: ela precisa conseguir receber mensagens e atualizar o banco.

Neste laboratório usamos uma role compartilhada, lambda-altera-cancela-role-gabrielfalcao. Como ambas as funções trabalham na mesma tabela, a configuração didática reutiliza a identidade, mas isso também concede a cada função acesso às duas filas. Em produção eu separaria as roles para reduzir o alcance de um eventual erro.

### Como configurei

1. IAM → Funções → Criar função → serviço AWS, caso de uso Lambda.
2. Associei AWSLambdaBasicExecutionRole para os registros no CloudWatch.
3. Criei a role com o nome indicado.
4. Depois da criação da fila de cancelamento, adicionei SQSReadCancelaTrigger-gabrielfalcao como política em linha.
5. Após criar a fila de alteração, adicionei SQSReadAlteraTrigger-gabrielfalcao.
6. Antes dos testes, adicionei ReadCancelAlterDynamoUpdate-gabrielfalcao para a tabela do Lab 03.
7. Conferi as quatro políticas e a relação de confiança. As fotos seguintes retratam o estado final.

| Política | Ações e motivo |
|---|---|
| AWSLambdaBasicExecutionRole | Criar grupo e stream de logs e registrar eventos; política gerenciada pela AWS. |
| SQSReadCancelaTrigger | ReceiveMessage, DeleteMessage e GetQueueAttributes na fila de cancelamento. |
| SQSReadAlteraTrigger | As mesmas ações na fila de alteração. |
| ReadCancelAlterDynamoUpdate | UpdateItem e GetItem na tabela de pedidos. GetItem foi concedido, mas não é chamado pelos dois códigos. |

ReceiveMessage permite que o mapeamento leia a mensagem, DeleteMessage permite sua remoção após o sucesso e GetQueueAttributes permite consultar propriedades necessárias à integração. UpdateItem altera campos do registro; não precisamos de DeleteItem para cancelá-lo. Cancelar não significa apagar a história do pedido.

**Figura 04.001 — Role compartilhada**

![Figura 04.001 — Role compartilhada](../../assets/screenshots/lab-04/lab-04-001-iam-role-altera-cancela.png)

*Role lambda-altera-cancela-role-gabrielfalcao criada em 04/12 às 14h51 BRT. Quatro políticas associadas: logs, consumo das duas filas e atualização da tabela.*

**Figura 04.002 — Relação de confiança**

![Figura 04.002 — Relação de confiança](../../assets/screenshots/lab-04/lab-04-002-iam-trust-policy.png)

*A entidade lambda.amazonaws.com pode assumir a role por sts:AssumeRole. Isso não substitui as políticas de permissões.*

**Figura 04.003 — Permissão SQS de cancelamento**

![Figura 04.003 — Permissão SQS de cancelamento](../../assets/screenshots/lab-04/lab-04-003-iam-policy-sqs-cancela.png)

*ReceiveMessage, DeleteMessage e GetQueueAttributes limitados à fila principal de cancelamento.*

**Figura 04.004 — Permissão SQS de alteração**

![Figura 04.004 — Permissão SQS de alteração](../../assets/screenshots/lab-04/lab-04-004-iam-policy-sqs-altera.png)

*As mesmas três ações, limitadas à fila principal de alteração.*

**Figura 04.005 — Permissão DynamoDB**

![Figura 04.005 — Permissão DynamoDB](../../assets/screenshots/lab-04/lab-04-005-iam-policy-dynamodb-update.png)

*UpdateItem e GetItem limitados à tabela pedidos-db-gabrielfalcao; a foto mostra o JSON da política inline.*

Os JSONs estão em [policies/lab-04](../../policies/lab-04/) e no [apêndice](#apendice), com o ID da conta substituído por 000000000000. A role das Lambdas é diferente das roles de entrega criadas para as regras EventBridge.

<a id="fila-cancela"></a>

## 3. SQS — separar o caminho de cancelamento

### Por que não enviar a operação diretamente ao banco?

Uma fila permite receber trabalho mesmo que o consumidor esteja temporariamente ocupado. Ela desacopla quem emite a solicitação de quem a executa. Se a função falhar, a mensagem pode voltar a ficar disponível e ser recebida novamente. A fila Standard oferece entrega pelo menos uma vez, sem garantir ordenação estrita. Escolhemos separar alterações e cancelamentos porque suas responsabilidades são diferentes; não porque isso garanta ordem entre elas.

### Passo a passo

1. SQS → Filas → Criar fila → Standard.
2. Criei cancela-pedido-dlq-gabrielfalcao primeiro. A DLQ deve existir antes de ser associada à fila principal.
3. Criei cancela-pedido-queue-gabrielfalcao como Standard, com SSE-SQS.
4. Ajustei o Visibility Timeout para 70 segundos e mantive os demais valores observados.
5. Habilitei fila de mensagens mortas, selecionei a DLQ correspondente e configurei três recebimentos máximos.
6. Associei a política de consumo da fila à role compartilhada, antes de adicionar o gatilho Lambda.

**Figura 04.006 — DLQ de cancelamento**

![Figura 04.006 — DLQ de cancelamento](../../assets/screenshots/lab-04/lab-04-006-sqs-cancela-dlq.png)

*Fila Standard cancela-pedido-dlq-gabrielfalcao, SSE-SQS; sem DLQ própria.*

**Figura 04.007 — Fila principal de cancelamento**

![Figura 04.007 — Fila principal de cancelamento](../../assets/screenshots/lab-04/lab-04-007-sqs-cancela-main.png)

*Standard cancela-pedido-queue-gabrielfalcao, SSE-SQS, DLQ habilitada.*

**Figura 04.008 — Configuração da fila de cancelamento**

![Figura 04.008 — Configuração da fila de cancelamento](../../assets/screenshots/lab-04/lab-04-008-sqs-cancela-configuration.png)

*Visibilidade 70 s, retenção 4 dias, atraso e espera de recebimento 0 s, limite de mensagem 1024 KiB.*

**Figura 04.009 — Redrive policy de cancelamento**

![Figura 04.009 — Redrive policy de cancelamento](../../assets/screenshots/lab-04/lab-04-009-sqs-cancela-redrive-policy.png)

*DLQ de cancelamento selecionada, máximo de três recebimentos.*

| Campo | Valor observado | Por que importa |
|---|---|---|
| Tipo | Standard | Consumo assíncrono com possibilidade de duplicatas e reordenação. |
| Visibility Timeout | 70 s | Após o recebimento, a mensagem fica temporariamente invisível. |
| Retenção | 4 dias | Tempo máximo de armazenamento da mensagem na fila principal. |
| Atraso | 0 s | Sem atraso adicional inicial. |
| Espera de recebimento | 0 s | Configuração da fila; o mapeamento Lambda faz polling gerenciado. |
| Limite por mensagem | 1024 KiB | Tamanho de uma mensagem, não da fila inteira. |
| Criptografia | SSE-SQS | Dados em repouso protegidos pelo serviço. |
| Maximum receives | 3 | Limite de recebimentos antes de possível isolamento na DLQ. |

A função tem timeout de 60 s. A visibilidade de 70 s foi a escolha didática, não uma margem ideal para produção. A recomendação de referência, já explicada no [Lab 03](../lab-03/README.md#sqs), é pelo menos seis vezes o timeout mais eventual janela de lote. A DLQ é a sala de investigação das mensagens problemáticas, não uma máquina de consertar pedidos.

A política baseada em recurso da fila de cancelamento não foi fotografada (010), mas o texto da tela de criação mostra o statement padrão do proprietário. Preservamos a [versão documental](../../policies/lab-04/sqs-cancela-resource-policy.json), identificada como transcrição textual. Não adicionamos autorização fictícia na política: o console registrou uma role de destino EventBridge separada.

<a id="lambda-05"></a>

## 4. Lambda 05 — cancelar sem apagar

### 4.1. Configuração da função

1. Lambda → Criar função → criar do zero.
2. Nome cancela-pedido-lambda-gabrielfalcao, Python 3.12, x86_64.
3. Escolhi a role existente lambda-altera-cancela-role-gabrielfalcao.
4. Colei o código em lambda_function.py e fiz Deploy.
5. Em Configuração → Variáveis de ambiente, defini DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao.
6. Em Configuração geral, ajustei timeout para 60 s. Mantive memória 128 MB e armazenamento efêmero 512 MB.
7. Adicionei a fila de cancelamento como gatilho SQS, com lote 1, e conferi o estado habilitado.

**Figura 04.011 — Visão geral Lambda 05**

![Figura 04.011 — Visão geral Lambda 05](../../assets/screenshots/lab-04/lab-04-011-lambda-cancela-overview.png)

*Função de cancelamento, gatilho SQS, zero Layers.*

**Figura 04.012 — Configuração geral Lambda 05**

![Figura 04.012 — Configuração geral Lambda 05](../../assets/screenshots/lab-04/lab-04-012-lambda-cancela-configuration.png)

*128 MB, 512 MB de armazenamento efêmero, timeout 1 min, SnapStart None.*

**Figura 04.013 — Runtime Lambda 05**

![Figura 04.013 — Runtime Lambda 05](../../assets/screenshots/lab-04/lab-04-013-lambda-cancela-runtime.png)

*Python 3.12, x86_64, handler lambda_function.lambda_handler, gerenciamento automático do runtime.*

**Figura 04.014 — Variável de ambiente Lambda 05**

![Figura 04.014 — Variável de ambiente Lambda 05](../../assets/screenshots/lab-04/lab-04-014-lambda-cancela-environment.png)

*DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao; consulta em 06/12 às 16h35 BRT.*

**Figura 04.015 — Role de execução Lambda 05**

![Figura 04.015 — Role de execução Lambda 05](../../assets/screenshots/lab-04/lab-04-015-lambda-cancela-execution-role.png)

*Role compartilhada associada; resumo mostra permissões de CloudWatch Logs.*

**Figura 04.016 — Gatilho Lambda 05**

![Figura 04.016 — Gatilho Lambda 05](../../assets/screenshots/lab-04/lab-04-016-lambda-cancela-sqs-trigger.png)

*Enabled, fila de cancelamento, lote 1, sem janela, sem relatório parcial ou destino de falha no mapeamento.*

| Configuração | O que significa |
|---|---|
| Python 3.12 / x86_64 | Runtime e arquitetura que executam o código. |
| lambda_function.lambda_handler | Arquivo e função de entrada da invocação. |
| 128 MB / 512 MB | Memória de execução e espaço temporário /tmp, respectivamente. |
| Timeout 60 s | Limite de tempo de uma invocação, não o tempo de retenção SQS. |
| DYNAMODB_TABLE_NAME | Nome da tabela existente; não é uma credencial. |
| Lote 1 / sem janela | Até uma mensagem por invocação, sem espera adicional de agrupamento configurada. |
| Sem relatório parcial de falhas | A integração avalia o sucesso do lote. |
| Zero Layers | Não utilizamos camadas adicionais nas duas funções deste laboratório. |

O gatilho é um event source mapping: o serviço Lambda consulta a fila, invoca o handler e remove mensagens após execução bem-sucedida. Não precisamos programar um while infinito.

### 4.2. Como o código entende o pedido

A fila contém o evento inteiro do EventBridge, não apenas o ID. O handler percorre event['Records'], interpreta record['body'] com json.loads e acessa detail. Se detail ou pedidoId não existir, usa continue. Isso pula a mensagem sem sinalizar uma falha técnica — uma decisão do código original que merece atenção.

O cliente Boto3 é criado fora do handler; isso pode reaproveitar o objeto de conexão entre invocações no mesmo ambiente. A variável pedido_id é reinicializada a cada registro para o log não carregar o ID de uma mensagem anterior. datetime.now(timezone.utc) gera o timestamp UTC de atualização.

### 4.3. UpdateItem — a parte mais importante

No Lab 03 usamos PutItem para criar ou substituir um registro. Aqui queremos alterar somente o status e o horário, mantendo cliente, itens, origem e timestamps anteriores. Não vamos reescrever a comanda inteira só para colocar um carimbo de cancelado.

```python
response = table.update_item(
    Key={'pedidoId': str(pedido_id)},
    UpdateExpression="SET statusPedido = :status, timestampAtualizacao = :ts",
    ConditionExpression="attribute_exists(pedidoId)",
    ExpressionAttributeValues={
        ':status': 'CANCELADO',
        ':ts': timestamp_atual
    },
    ReturnValues="UPDATED_NEW"
)
```

*Trecho equivalente, formatado para explicar a chamada; o código original integral está no apêndice.*

| Parâmetro | Tradução para iniciantes |
|---|---|
| Key | Identifica o item que queremos alterar usando pedidoId, a chave do Lab 03. |
| UpdateExpression | Diz quais atributos mudar. SET cria ou substitui os atributos selecionados. |
| ConditionExpression | A atualização só ocorre se o item identificado já existir. Evita criar um pedido fantasma por upsert. |
| ExpressionAttributeValues | Associa os marcadores :status e :ts aos valores concretos, sem concatenar valores na expressão. |
| ReturnValues=UPDATED_NEW | Retorna os atributos modificados com seus novos valores, úteis para verificar o resultado. |

Se o pedido não existir, a condição falha e a chamada lança uma exceção. O except registra e relança com raise, permitindo reentrega pela integração SQS. A condição não verifica se o pedido estava em um status válido para cancelar, nem impede duplicatas. Uma nova execução pode modificar o timestamp. Isso não é idempotência completa.

[Arquivo original da Lambda 05](../../src/lab-04/cancela-pedido-lambda.py) · [Código integral](#codigo-lambda-05).

<a id="regra-cancela"></a>

## 5. EventBridge — enviar somente cancelamentos à fila certa

O barramento é o ponto de entrada dos eventos. A regra é o filtro; o destino é o recurso que recebe o evento correspondente. É como uma central de triagem que lê a etiqueta da encomenda e a encaminha ao setor correto.

### Como configurei

1. EventBridge → Barramentos de eventos → pedidos-event-bus-gabrielfalcao-classic.
2. Criei cancela-pedido-rule-gabrielfalcao, regra padrão habilitada.
3. Em fonte do evento selecionei Outros e usei o editor JSON personalizado.
4. Configurei o padrão abaixo, com source e detail-type.
5. Destino: Serviço da AWS → Fila do SQS → cancela-pedido-queue-gabrielfalcao.
6. Mantive Evento correspondente como entrada, de modo que a Lambda receba o envelope completo com detail.
7. Usei a role de integração criada pelo console, revisei e criei a regra.

```json
{
  "source": [
    "lab.aula4.operacoes"
  ],
  "detail-type": [
    "CancelarPedido"
  ]
}
```

Source identifica a origem lógica, não o nome de um serviço AWS. Detail-type distingue a intenção de cancelamento da alteração. Os dois precisam corresponder. Se o tipo for AlterarPedido, esta regra não deve encaminhar o evento.

**Figura 04.017 — Regra de cancelamento**

![Figura 04.017 — Regra de cancelamento](../../assets/screenshots/lab-04/lab-04-017-eventbridge-cancela-rule-overview.png)

*Regra cancela-pedido-rule-gabrielfalcao habilitada no barramento Classic; padrão source/detail-type visível.*

**Figura 04.018 — Padrão de cancelamento**

![Figura 04.018 — Padrão de cancelamento](../../assets/screenshots/lab-04/lab-04-018-eventbridge-cancela-event-pattern.png)

*source lab.aula4.operacoes e detail-type CancelarPedido, ambos precisam corresponder.*

**Figura 04.019 — Destino de cancelamento**

![Figura 04.019 — Destino de cancelamento](../../assets/screenshots/lab-04/lab-04-019-eventbridge-cancela-target.png)

*SQS principal de cancelamento, entrada Evento correspondente, role Amazon_EventBridge_Invoke_Sqs_1565582233; sem DLQ do destino.*

**Figura 04.020 — Role de entrega do cancelamento**

![Figura 04.020 — Role de entrega do cancelamento](../../assets/screenshots/lab-04/lab-04-020-iam-eventbridge-cancela-invoke-role.png)

*Role de serviço criada em 04/12 às 15h01 BRT e uma política gerenciada pelo cliente. O conteúdo da política e a trust policy não estão abertos.*

A role Amazon_EventBridge_Invoke_Sqs_1565582233 autoriza a integração de destino. Sua existência e associação a uma política aparecem na foto 020; não recuperamos o JSON interno dessa política nem a trust policy. A role da Lambda, em contraste, autoriza consumo e escrita. Não configuramos uma DLQ no destino EventBridge. A DLQ da SQS trata falhas de consumo; uma DLQ de destino EventBridge trataria falhas de entrega do roteador.

<a id="fila-altera"></a>

## 6. SQS — criar o caminho independente de alteração

Agora a mesma ideia será aplicada à alteração de itens. Repetimos a configuração, mas trocamos nomes e responsabilidades. Isso permite que o consumidor de alteração evolua sem precisar mexer no código de cancelamento.

1. SQS → Filas → criar altera-pedido-dlq-gabrielfalcao como Standard.
2. Criar altera-pedido-queue-gabrielfalcao como Standard, SSE-SQS.
3. Ajustar a visibilidade para 70 s, mantendo retenção de 4 dias, atraso/espera 0 e limite de 1024 KiB.
4. Associar a DLQ de alteração, com máximo de três recebimentos.
5. Conferir a política de acesso padrão da conta.
6. Adicionar SQSReadAlteraTrigger-gabrielfalcao à role compartilhada.

**Figura 04.021 — DLQ de alteração**

![Figura 04.021 — DLQ de alteração](../../assets/screenshots/lab-04/lab-04-021-sqs-altera-dlq.png)

*Standard altera-pedido-dlq-gabrielfalcao, SSE-SQS, sem DLQ própria.*

**Figura 04.022 — Fila principal de alteração**

![Figura 04.022 — Fila principal de alteração](../../assets/screenshots/lab-04/lab-04-022-sqs-altera-main.png)

*Standard altera-pedido-queue-gabrielfalcao, SSE-SQS, DLQ habilitada.*

**Figura 04.023 — Configuração da fila de alteração**

![Figura 04.023 — Configuração da fila de alteração](../../assets/screenshots/lab-04/lab-04-023-sqs-altera-configuration.png)

*Visibilidade 70 s, retenção 4 dias, atraso e espera de recebimento 0 s, limite de mensagem 1024 KiB.*

**Figura 04.024 — Redrive policy de alteração**

![Figura 04.024 — Redrive policy de alteração](../../assets/screenshots/lab-04/lab-04-024-sqs-altera-redrive-policy.png)

*DLQ de alteração selecionada, máximo de três recebimentos.*

**Figura 04.025 — Política de acesso da fila de alteração**

![Figura 04.025 — Política de acesso da fila de alteração](../../assets/screenshots/lab-04/lab-04-025-sqs-altera-access-policy.png)

*Statement padrão do proprietário da conta, SQS:* restrito ao ARN da fila. Não mostra um statement direto de events.amazonaws.com.*

A foto 025 mostra a política baseada em recurso com o proprietário da conta e SQS:* limitado à fila. É uma política diferente da política IAM de consumo; uma controla o acesso pelo recurso e a outra concede permissões à identidade. A versão sanitizada está em [sqs-altera-resource-policy.json](../../policies/lab-04/sqs-altera-resource-policy.json).

**Um ponto importante:** as duas filas não garantem que uma alteração emitida depois de um cancelamento chegue depois dele. Não há ordenação entre filas Standard independentes. O controle de transições de estado deve ser responsabilidade da aplicação; o código atual ainda não faz isso.

<a id="lambda-06"></a>

## 7. Lambda 06 — substituir os itens de um pedido existente

### 7.1. Configuração

1. Lambda → Criar função, nome altera-pedido-lambda-gabrielfalcao, Python 3.12 e x86_64.
2. Escolher a role compartilhada, colocar o código no arquivo lambda_function.py e fazer Deploy.
3. Configurar DYNAMODB_TABLE_NAME com a mesma tabela do Lab 03.
4. Definir timeout 60 s, memória 128 MB e /tmp 512 MB.
5. Adicionar a fila principal de alteração como gatilho, lote 1, sem janela, habilitado.

**Figura 04.026 — Visão geral Lambda 06**

![Figura 04.026 — Visão geral Lambda 06](../../assets/screenshots/lab-04/lab-04-026-lambda-altera-overview.png)

*Função de alteração com gatilho SQS e zero Layers.*

**Figura 04.027 — Configuração geral Lambda 06**

![Figura 04.027 — Configuração geral Lambda 06](../../assets/screenshots/lab-04/lab-04-027-lambda-altera-configuration.png)

*128 MB, 512 MB de armazenamento efêmero, timeout 1 min, SnapStart None.*

**Figura 04.028 — Runtime Lambda 06**

![Figura 04.028 — Runtime Lambda 06](../../assets/screenshots/lab-04/lab-04-028-lambda-altera-runtime.png)

*Python 3.12, x86_64, handler lambda_function.lambda_handler, gerenciamento automático.*

**Figura 04.029 — Variável de ambiente Lambda 06**

![Figura 04.029 — Variável de ambiente Lambda 06](../../assets/screenshots/lab-04/lab-04-029-lambda-altera-environment.png)

*DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao; consulta em 06/12 às 16h43 BRT.*

**Figura 04.030 — Role de execução Lambda 06**

![Figura 04.030 — Role de execução Lambda 06](../../assets/screenshots/lab-04/lab-04-030-lambda-altera-execution-role.png)

*Role compartilhada e permissões de logs exibidas.*

**Figura 04.031 — Gatilho Lambda 06**

![Figura 04.031 — Gatilho Lambda 06](../../assets/screenshots/lab-04/lab-04-031-lambda-altera-sqs-trigger.png)

*Enabled, fila de alteração, lote 1, sem janela, sem relatório parcial ou destino de falha no mapeamento.*

Assim como a Lambda 05, não possui Layers, relatório parcial de falhas nem destino de falha no mapeamento. O código foi enviado integralmente pelo aluno após a coleta.

### 7.2. O que muda no código?

O começo do handler é semelhante: lê Records, decodifica body e busca detail. Agora também procura novosItens. A condição exige pedidoId não vazio e novosItens diferente de None. Isso permite uma lista vazia e não verifica se o valor é realmente uma lista de produtos. Não confundimos a validação atual com uma validação completa de schema.

```python
response = table.update_item(
    Key={'pedidoId': str(pedido_id)},
    UpdateExpression="SET itens = :i, statusPedido = :s, timestampAtualizacao = :ts",
    ConditionExpression="attribute_exists(pedidoId)",
    ExpressionAttributeValues={
        ':i': novos_itens,
        ':s': 'ALTERADO',
        ':ts': timestamp_atual
    },
    ReturnValues="UPDATED_NEW"
)
```

*Trecho equivalente formatado; a versão integral está no apêndice.*

| Campo | Efeito |
|---|---|
| itens = :i | Substitui a lista inteira de itens, não acrescenta automaticamente produtos. |
| statusPedido = :s | Define ALTERADO. |
| timestampAtualizacao = :ts | Registra a hora da atualização, em UTC. |
| attribute_exists(pedidoId) | Exige um pedido existente. |
| UPDATED_NEW | Retorna os novos valores dos atributos atualizados. |

Os demais atributos ficam preservados. Não usamos PutItem, que poderia substituir o registro inteiro. Também não usamos GetItem seguido de PutItem; a condição e a atualização são executadas na mesma operação do DynamoDB.

### 7.3. Comparando as funções

| Aspecto | Lambda 05 | Lambda 06 |
|---|---|---|
| Evento esperado pela regra | CancelarPedido | AlterarPedido |
| Entrada mínima em detail | pedidoId | pedidoId, novosItens |
| Atributos alterados | status, timestamp | itens, status, timestamp |
| Status gravado | CANCELADO | ALTERADO |
| Tabela | pedidos-db-gabrielfalcao | mesma tabela |
| Condição | pedidoId existente | pedidoId existente |

A Lambda confia no roteamento da regra; não verifica novamente source e detail-type. Se receber um evento de outro tipo por engano, o contrato pode ser interpretado incorretamente. Uma melhoria seria validar o envelope, a estrutura dos itens, a existência e a transição de status. Também devemos considerar que números fracionários decodificados como float não são aceitos diretamente pelo serializador DynamoDB do Boto3; nossos testes usaram inteiros. Nada disso foi alterado no código original.

[Arquivo original da Lambda 06](../../src/lab-04/altera-pedido-lambda.py) · [Código integral](#codigo-lambda-06).

<a id="regra-altera"></a>

## 8. EventBridge — rotear alterações

A segunda regra pertence ao mesmo barramento Classic. O filtro usa a mesma origem lógica, mas um tipo de evento diferente. Assim o publicador não precisa conhecer a Lambda ou o endereço da fila.

1. No barramento, criei altera-pedido-rule-gabrielfalcao como regra padrão habilitada.
2. Fonte Outros, padrão personalizado JSON com AlterarPedido.
3. Destino Serviço da AWS → SQS → altera-pedido-queue-gabrielfalcao.
4. Entrada Evento correspondente; role de entrega criada pelo console Amazon_EventBridge_Invoke_Sqs_1570291270.
5. Revisei e criei. O console confirmou a criação e o estado habilitado.

```json
{
  "source": [
    "lab.aula4.operacoes"
  ],
  "detail-type": [
    "AlterarPedido"
  ]
}
```

**Figura 04.035 — Role de entrega da alteração**

![Figura 04.035 — Role de entrega da alteração](../../assets/screenshots/lab-04/lab-04-035-iam-eventbridge-altera-invoke-role.png)

*Amazon_EventBridge_Invoke_Sqs_1570291270, criada em 04/12 às 15h10 BRT, política gerenciada pelo cliente associada; JSON interno não exibido.*

As fotos 032, 033 e 034 não foram recuperadas. O nome da regra, o padrão, o destino e a role constam no texto original de revisão/criação de 04/12; a foto 035 confirma a role e a política associada, mas não o JSON interno. A execução da alteração registrada em CloudWatch confirma que o roteamento funcionou naquele teste. Não inferimos detalhes adicionais.

Antes de enviar qualquer evento, conferimos os dois gatilhos habilitados e a política ReadCancelAlterDynamoUpdate-gabrielfalcao anexada à role das Lambdas. Sem UpdateItem, a função poderia receber a mensagem corretamente e falhar na etapa de gravação.

<a id="testes"></a>

## 9. Testes reais — cancelar e alterar pedidos existentes

Os testes foram feitos em 04/12/2026 usando o recurso Enviar eventos do EventBridge. Os pedidos tinham sido criados no Lab 03 por caminhos distintos. Não implementamos endpoints REST para operações de cancelamento/alteração; publicar pelo console foi suficiente para testar a integração.

### 9.1. Cancelamento do pedido vindo da API

No EventBridge → barramento Classic → Enviar eventos, informei:

| Campo | Valor |
|---|---|
| Fonte | lab.aula4.operacoes |
| Tipo de detalhe | CancelarPedido |
| Detalhe | JSON abaixo |

```json
{
  "pedidoId": "apiP001-gabrielfalcao"
}
```

A regra encaminha para a fila de cancelamento. O mapeamento invoca a Lambda 05, que busca a chave no detalhe e faz UpdateItem. Para conferir o resultado, consultamos o grupo /aws/lambda/cancela-pedido-lambda-gabrielfalcao e a tabela de pedidos.

O log original, recebido em texto, registrou às 18:13:13 UTC a atualização de apiP001-gabrielfalcao para CANCELADO. A resposta DynamoDB apresentou HTTP 200 e timestampAtualizacao=2026-12-04T18:13:13.248583Z. A consulta posterior mostrou a lista de itens original preservada. A foto 036 do log não veio no push.

### 9.2. Alteração do pedido vindo do S3

No mesmo barramento, informei a mesma fonte, tipo AlterarPedido e o detalhe:

```json
{
  "pedidoId": "s3P003-gabrielfalcao",
  "novosItens": [
    {
      "sku": "PROD-ALTERADO-1",
      "qtd": 1
    },
    {
      "sku": "PROD-ALTERADO-2",
      "qtd": 99
    }
  ]
}
```

A regra de alteração recebe o evento e encaminha à sua fila. Consultamos /aws/lambda/altera-pedido-lambda-gabrielfalcao e a mesma tabela. Às 18:15:39 UTC, o log original registrou s3P003-gabrielfalcao como ALTERADO, com os dois novos itens e HTTP 200. A consulta mostrou os dois pedidos nos estados esperados e a origem S3_FILE preservada para o segundo. A foto 037 não foi recuperada.

### 9.3. Como interpretar os registros

| Campo | Cancelamento | Alteração |
|---|---|---|
| EventId | a1e73196-bac0-54c5-28c6-7bb32bc31968 | 817a482b-28c9-f693-b22f-f820b2c8089d |
| RequestId Lambda | 5835d936-6282-5dc1-b974-babb666eb8fc | 7e2311d9-6988-5990-b6da-72546c0e1dda |
| Horário do evento UTC | 2026-12-04T18:13:11Z | 2026-12-04T18:15:38Z |
| HTTPStatusCode DynamoDB | 200 | 200 |
| RetryAttempts SDK | 0 | 0 |
| Duration | 284,29 ms | 334,70 ms |
| Billed Duration | 811 ms | 891 ms |
| Init Duration | 525,74 ms | 556,20 ms |
| Memória configurada / máxima | 128 / 90 MB | 128 / 90 MB |

Duration mede a execução da função; Billed Duration é a duração faturável reportada; Init Duration mede a inicialização do ambiente. Esses números não são a latência de ponta a ponta e não constituem teste de carga. RetryAttempts pertence ao SDK, não à SQS. Os IDs permitem relacionar o evento e a invocação. Os registros selecionados estão no [arquivo de resultados](../../tests/lab-04/resultados.md).

<a id="resiliencia"></a>

## 10. Resiliência — simular falha, entender retentativas e restaurar

### 10.1. O que acontece quando a Lambda falha?

A SQS mantém a mensagem invisível durante a janela de visibilidade. Se a invocação falhar e não houver exclusão da mensagem, ela pode reaparecer e ser recebida novamente. Se continuar falhando até atingir o limite da redrive policy, pode ir para a DLQ. A existência de DLQ não prova que uma mensagem chegou a ela. Redrive é a movimentação de mensagens para reprocessamento após investigar e corrigir o problema.

Neste exercício, o objetivo era provocar uma falha no **fluxo de pendentes do Lab 03**, não nas novas Lambdas de alteração e cancelamento. Para não afetar os outros pedidos, restringimos a exceção a um ID de teste.

### 10.2. Bloco temporário de falha

Na Lambda 04, após validar pedido_id e antes do PutItem, inserimos dentro do try:

```python
if pedido_id == "apiP0043-TESTE-FLUXO-AULA-4":

    print(
        f"Falha controlada para o pedido: {pedido_id}"
    )

    print(
        "Numero de recebimentos da mensagem: "
        f"{record.get('attributes', {}).get('ApproximateReceiveCount', 'N/A')}"
    )

    raise ValueError("Teste Forçado para DLQ!")
```

O ValueError interrompe a execução para esse pedido; o except existente relança a exceção. ApproximateReceiveCount permitiria verificar o número de recebimentos. O bloco não foi mantido na versão funcional. O registro completo está em [falha-controlada.md](../../tests/lab-04/falha-controlada.md).

### 10.3. Envio do pedido de teste

Usamos o endpoint de entrada do Lab 01, com o payload:

```json
{
  "pedidoId": "apiP0043-TESTE-FLUXO-AULA-4",
  "clienteId": "clienteAPI-TRE-gabrielfalcao",
  "itens": [
    {
      "item": "Produto X API",
      "qtd": 1
    }
  ]
}
```

A resposta de enfileiramento foi registrada com sqsMessageId 5b9a03d9-58bc-4103-8820-b463800fd989. Ela confirma que o pedido entrou na FIFO, não que já falhou três vezes ou chegou à DLQ de pendentes.

A verificação planejada era acompanhar CloudWatch e a DLQ pedidos-pendentes-dlq-gabrielfalcao, cuja configuração de 70 s de visibilidade e três recebimentos máximos foi registrada no Lab 03. Não recuperamos foto 038, log de contagem ou uma mensagem comprovadamente na DLQ. Por isso o teste de isolamento não é apresentado como bem-sucedido.

### 10.4. Restaurar o código e testar recuperação

Retiramos o bloco de falha, fizemos Deploy da [Lambda 04 funcional](../../src/lab-03/processa-pedidos-lambda.py) e enviamos um novo pedido:

```json
{
  "pedidoId": "apiP005-RECUPERACAO-gabrielfalcao",
  "clienteId": "clienteRECUPERACAO-gabrielfalcao",
  "itens": [
    {
      "item": "Produto teste de recuperacao",
      "qtd": 1
    }
  ]
}
```

A resposta da API confirmou enfileiramento, sqsMessageId abd67870-118d-4871-8578-adfebd4a6c75. O pedido de recuperação foi persistido às 18:21:16.957247 UTC. O pedido do teste de falha também foi encontrado processado às 18:21:31.813230 UTC, depois da restauração.

Isso comprova a recuperação do fluxo e a persistência dos dois pedidos. É compatível com reentrega da mensagem anterior, mas não comprova quantas tentativas ocorreram nem chegada à DLQ ou redrive manual. A foto 039 não veio; utilizamos o registro original da tabela. O aprendizado aqui é importante: restaurar a aplicação e observar sucesso não é a mesma coisa que demonstrar todos os mecanismos de resiliência.

> [!IMPORTANT]
> A falha temporária foi removida. O código funcional está no Lab 03; não copie o bloco de erro para a função de produção. Não repetimos a falha durante a documentação.

<a id="resultados"></a>

## 11. Resultado integrado e aprendizado

| pedidoId | Origem | Estado registrado em 04/12 | Itens ao final | timestampAtualizacao (UTC) | timestampCriacaoEvento (UTC) | timestampProcessamento (UTC) |
|---|---|---|---|---|---|---|
| apiP001-gabrielfalcao | API | CANCELADO | Produto X API × 1 | 2026-12-04T18:13:13.248583Z | 2026-12-04T16:01:50Z | 2026-12-04T16:01:50.762293Z |
| s3P003-gabrielfalcao | S3_FILE | ALTERADO | PROD-ALTERADO-1 × 1; PROD-ALTERADO-2 × 99 | 2026-12-04T18:15:39.277971Z | 2026-12-04T16:02:56Z | 2026-12-04T16:02:57.018193Z |
| apiP0043-TESTE-FLUXO-AULA-4 | API | PEDIDO_PROCESSADO | Produto X API × 1 | ausente | 2026-12-04T18:19:11Z | 2026-12-04T18:21:31.813230Z |
| apiP005-RECUPERACAO-gabrielfalcao | API | PEDIDO_PROCESSADO | Produto teste de recuperacao × 1 | ausente | 2026-12-04T18:21:16Z | 2026-12-04T18:21:16.957247Z |

**Figura 04.040 — Consulta final retrospectiva**

![Figura 04.040 — Consulta final retrospectiva](../../assets/screenshots/lab-04/lab-04-040-dynamodb-final-order-states.png)

*Em 06/12 às 16h50 BRT, quatro itens retornados e quatro verificados, 2 RCUs, eficiência do scan exibida como 100%. Os IDs aparecem parcialmente truncados; origens API/S3_FILE visíveis. Status e timestamps estão fora do recorte.*

A imagem foi coletada em 06/12; mostra quatro itens retornados e as origens, mas não os status e horários no recorte. A tabela acima foi reconstruída dos registros textuais completos de 04/12, não de uma leitura das colunas invisíveis. O pedido API foi cancelado preservando seus itens; o pedido S3 foi alterado preservando nome do arquivo e origem. As duas criações posteriores continuaram com PEDIDO_PROCESSADO.

### Como investigar problemas — exemplos didáticos, não incidentes inventados

| Sintoma | O que verificar |
|---|---|
| Evento aceito mas operação não executa | Barramento, padrão, regra habilitada, destino e permissões da role de entrega. |
| Mensagem na fila mas Lambda não consome | Mapeamento, estado, política SQS e métricas. |
| Lambda falha ao atualizar | Chave, variável de ambiente, permissão UpdateItem e ConditionExpression. |
| Pedido inexistente | A condição impede upsert; definir tratamento de erro de negócio sem retentar indefinidamente. |
| Pedido muda de estado inesperadamente | Ordem de entrega, duplicatas, concorrência e condições de transição. |

### Melhorias futuras, não entregas realizadas

- **Transições de estado:** verificar status permitido antes de cancelar ou alterar. Hoje attribute_exists evita criar um registro inexistente, mas não impede alteração de pedido cancelado.
- **Idempotência e concorrência:** utilizar identificador de operação estável, escrita condicional e controle de versão; a Standard pode entregar duplicatas. Uma criação repetida do Lab 03 também pode sobrescrever estado.
- **Validação:** exigir estrutura de novosItens, IDs válidos e evento correto. Os continue atuais podem confirmar mensagem inválida sem enviá-la à DLQ.
- **IAM:** separar a role compartilhada e retirar GetItem não utilizado; revisar permissões do destino.
- **Resiliência e observabilidade:** dimensionar visibilidade, avaliar limite de recebimentos e retenção, alarmes, logs estruturados, rastreamento e teste controlado de DLQ/redrive com evidência.
- **Engenharia:** testes unitários e integrados, IaC e CI/CD; autorização de API e proteção dos dados. São próximos passos, não funcionalidades já implementadas.

### Transparência sobre as evidências

Foram recebidas 32 capturas de 40 planejadas e um diagrama. As imagens estão abertas no capítulo, com legendas individuais. As oito fotos ausentes (010, 032–034, 036–039) estão identificadas no inventário; há registros textuais de configuração, testes e recuperação, mas não de chegada à DLQ. Os JSONs de políticas são transcrições sanitizadas; os documentos internos das duas roles EventBridge não foram recuperados. Nenhum recurso AWS foi alterado nesta etapa. Os originais contêm identificadores de sandbox; revisão de privacidade e autorização dos diagramas ainda pendentes.

[Inventário das evidências](../../docs/inventario-evidencias-lab-04.md) · [Resultados dos testes](../../tests/lab-04/resultados.md) · [Códigos Python](../../src/lab-04/) · [Políticas](../../policies/lab-04/)

## 12. Fechamento da jornada

Começamos com um POST e terminamos com dois canais de entrada, uma validação compartilhada, roteamento de três tipos de eventos e uma tabela de pedidos que registra criação, alteração e cancelamento. O histórico de arquivos e os alertas complementam o fluxo. Cada capítulo reutiliza aquilo que o anterior construiu. Não são quatro aplicações; é uma arquitetura que cresceu por etapas.

Ainda há melhorias e lacunas a investigar. Para mim, parte do valor deste laboratório está justamente em conseguir explicar o que a infraestrutura faz, identificar o que não foi comprovado e pensar em como melhorar. Se você está começando agora, não precisa saber tudo de uma vez: acompanhe uma seta da arquitetura por vez.

[Voltar à visão geral do projeto](../../README.md) · [Revisão integrada dos quatro capítulos](../../docs/arquitetura-integrada.md)

<a id="apendice"></a>

## Apêndice — códigos e políticas completos

As explicações e fotografias ficam abertas; apenas códigos e JSONs integrais são recolhíveis. Os arquivos originais das duas Lambdas foram preservados como enviados, sem refatorar a lógica.

<a id="codigo-lambda-05"></a>

### Lambda 05 — cancelamento

Leia na sequência: imports e configuração da tabela; leitura do envelope SQS; validação do ID; timestamp UTC; UpdateItem condicional; registro do resultado; tratamento e relançamento de exceções.

<details>
<summary><strong>Ver código Python completo — Lambda 05</strong></summary>

```python
import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print("Evento SQS de cancelamento recebido.")

    for record in event['Records']:

        pedido_id = None

        try:

            eventbridge_event = json.loads(record['body'])

            print(
                f"Evento EventBridge recebido via SQS: "
                f"{eventbridge_event}"
            )

            if 'detail' not in eventbridge_event:

                print("Erro: campo detail não encontrado.")

                continue

            pedido_data = eventbridge_event['detail']

            pedido_id = pedido_data.get('pedidoId')

            if not pedido_id:

                print("Erro: pedidoId não encontrado.")

                continue

            print(
                f"Processando cancelamento "
                f"para pedido: {pedido_id}"
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            response = table.update_item(

                Key={
                    'pedidoId': str(pedido_id)
                },

                UpdateExpression=(
                    "SET statusPedido = :status, "
                    "timestampAtualizacao = :ts"
                ),

                ConditionExpression=(
                    "attribute_exists(pedidoId)"
                ),

                ExpressionAttributeValues={
                    ':status': 'CANCELADO',
                    ':ts': timestamp_atual
                },

                ReturnValues="UPDATED_NEW"
            )

            print(
                f"Pedido {pedido_id} atualizado "
                f"para CANCELADO. "
                f"Resposta DynamoDB: {response}"
            )

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            print(
                f"Erro geral ao processar cancelamento "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de cancelamentos concluído'
    }
```

</details>

<a id="codigo-lambda-06"></a>

### Lambda 06 — alteração

A lógica compartilhada é semelhante, mas novosItens é extraído do detalhe e a expressão atualiza a lista inteira, status e timestamp. O código não exige uma lista não vazia nem valida transições de status.

<details>
<summary><strong>Ver código Python completo — Lambda 06</strong></summary>

```python
import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print("Evento SQS de alteração recebido.")

    for record in event['Records']:

        pedido_id = None

        try:

            eventbridge_event = json.loads(record['body'])

            print(
                f"Evento EventBridge recebido via SQS: "
                f"{eventbridge_event}"
            )

            if 'detail' not in eventbridge_event:

                print("Erro: campo detail não encontrado.")

                continue

            pedido_data = eventbridge_event['detail']

            pedido_id = pedido_data.get('pedidoId')

            novos_itens = pedido_data.get('novosItens')

            if not pedido_id or novos_itens is None:

                print(
                    "Erro: pedidoId ou novosItens "
                    "não encontrados."
                )

                continue

            print(
                f"Processando alteração para pedido: "
                f"{pedido_id} com novos itens: {novos_itens}"
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            response = table.update_item(

                Key={
                    'pedidoId': str(pedido_id)
                },

                UpdateExpression=(
                    "SET itens = :i, "
                    "statusPedido = :s, "
                    "timestampAtualizacao = :ts"
                ),

                ConditionExpression=(
                    "attribute_exists(pedidoId)"
                ),

                ExpressionAttributeValues={
                    ':i': novos_itens,
                    ':s': 'ALTERADO',
                    ':ts': timestamp_atual
                },

                ReturnValues="UPDATED_NEW"
            )

            print(
                f"Pedido {pedido_id} atualizado "
                f"para ALTERADO. "
                f"Resposta DynamoDB: {response}"
            )

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            print(
                f"Erro geral ao processar alteração "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de alterações concluído'
    }
```

</details>

### IAM — confiança e permissões

A primeira política permite ao serviço Lambda assumir a role; as duas seguintes permitem consumo das filas específicas; a última autoriza atualização e leitura pela chave na tabela. O ID da conta foi substituído em todos os ARNs documentais.

<details>
<summary><strong>Trust policy da role compartilhada</strong></summary>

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

<details>
<summary><strong>Consumo SQS de cancelamento</strong></summary>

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
      "Resource": [
        "arn:aws:sqs:us-east-1:000000000000:cancela-pedido-queue-gabrielfalcao"
      ]
    }
  ]
}
```

</details>

<details>
<summary><strong>Consumo SQS de alteração</strong></summary>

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
      "Resource": [
        "arn:aws:sqs:us-east-1:000000000000:altera-pedido-queue-gabrielfalcao"
      ]
    }
  ]
}
```

</details>

<details>
<summary><strong>Permissões DynamoDB</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "dynamodb:UpdateItem",
        "dynamodb:GetItem"
      ],
      "Resource": "arn:aws:dynamodb:us-east-1:000000000000:table/pedidos-db-gabrielfalcao"
    }
  ]
}
```

</details>

### SQS — políticas baseadas em recurso

A primeira foi preservada do texto do console, a segunda da foto 025. Ambas são as políticas padrão observadas da conta proprietária. Os JSONs não representam as políticas internas das roles EventBridge.

<details>
<summary><strong>Política da fila de cancelamento</strong></summary>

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
      "Resource": "arn:aws:sqs:us-east-1:000000000000:cancela-pedido-queue-gabrielfalcao"
    }
  ]
}
```

</details>

<details>
<summary><strong>Política da fila de alteração</strong></summary>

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
      "Resource": "arn:aws:sqs:us-east-1:000000000000:altera-pedido-queue-gabrielfalcao"
    }
  ]
}
```

</details>

---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 03](../lab-03/README.md)
