<a id="inicio"></a>

# Laboratório 02 — Ingestão via S3

> Capítulo 2 de 4 · Diário de bordo AWS · Escola da Nuvem · documentação v0.3.3

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 01](../lab-01/README.md) · [Lab 03 →](../lab-03/README.md)

### Arquitetura apresentada no Laboratório 02

![Arquitetura de referência apresentada no segundo laboratório](../../assets/architectures/lab-02/lab-02-arquitetura-ingestao-arquivos-s3.webp)

*Figura A.02 — Diagrama de referência da Escola da Nuvem apresentado no Lab 02. A figura também mostra o projeto completo; o foco deste laboratório é a entrada inferior via S3 e sua convergência na FIFO.*

**Como ler esse desenho:** encontre o bucket verde no canto inferior esquerdo. O upload dispara uma notificação para a fila Standard, que aciona a Lambda de arquivos. Dessa função saem três caminhos: pedidos transformados para a FIFO do Lab 01, resultado da validação para o DynamoDB e alerta de erro para o SNS. A partir da FIFO, seguimos pelo caminho que já construímos. As três filas à direita e a tabela final de pedidos são das etapas seguintes. Reaproveitar o que já funciona é uma parte importante do exercício.

**03/12/2026 · segundo canal de entrada.**

Imagine agora que outro sistema não envia um pedido por vez: ele entrega um arquivo com vários pedidos. Não faz sentido reimplementar toda a validação e o roteamento. Vamos transformar essa segunda forma de entrada no mesmo formato que a primeira já conhece. O S3 guarda o arquivo; a SQS Standard transporta a notificação; a Lambda baixa, interpreta e normaliza; a FIFO compartilhada continua sendo o ponto de encontro.

```mermaid
flowchart TD
    S[S3 arquivo JSON] -->|ObjectCreated e sufixo .json| Q[SQS Standard arquivos]
    Q -. limite de recebimentos .-> DLQ[DLQ Standard]
    Q --> L[Lambda 03]
    L -->|GetObject| S
    L -->|PutItem| D[DynamoDB histórico]
    L -->|erro de arquivo ou crítico| N[SNS Standard]
    N --> M[Email confirmado]
    L -->|pedidos normalizados| F[SQS FIFO Lab 01]
    F --> V[Lambda 02]
    V --> EB[EventBridge Classic]
```


<a id="navegacao"></a>

## O que você vai aprender e como este capítulo se conecta

**Ponto de partida:** o [Lab 01](../lab-01/README.md) já criou a fila FIFO, a Lambda 02 e o barramento Classic. Não vamos duplicá-los. Se estiver começando agora, leia primeiro o capítulo anterior ou o [guia de conceitos](../../docs/conceitos-fundamentais.md).

| Recurso | Origem | Responsabilidade |
|---|---|---|
| SQS FIFO, Lambda 02, EventBridge Classic | Herdados do Lab 01 | Caminho central de validação e eventos |
| S3 | Criado aqui | Armazenar o JSON original |
| SQS Standard e sua DLQ | Criado aqui | Receber notificações de objetos |
| Lambda 03 + role IAM | Criado aqui | Baixar, validar e transformar arquivos |
| DynamoDB de histórico | Criado aqui | Registrar status por nome de arquivo |
| SNS + assinatura | Criado aqui | Notificar erro de arquivo |

O novo canal converte os campos do arquivo para o contrato do Lab 01. A saída esperada dos pedidos válidos continua sendo NovoPedidoValidado no barramento, que será roteado pelo Lab 03.

## Passo a passo — índice

- [2.1 IAM: permissões antes das integrações](#etapa-2-1)
- [2.2 SQS Standard: receber o aviso sem carregar o arquivo](#etapa-2-2)
- [2.3 DynamoDB: quem foi processado e quem deu trabalho?](#etapa-2-3)
- [2.4 SNS: quando o arquivo dá ruim, alguém fica sabendo](#etapa-2-4)
- [2.5 Lambda 03: o tradutor de pedidos](#etapa-2-5)
- [2.6 Event source mapping e permissões de consumo](#etapa-2-6)
- [2.7 S3: o cofre digital e a notificação de upload](#etapa-2-7)
- [2.8 Teste 01: arquivo de schema válido](#etapa-2-8)
- [2.9 Teste 02: arquivo de schema inválido](#etapa-2-9)
- [Apêndice — códigos completos](#apendice-codigos)

<a id="etapa-2-1"></a>

### 2.1 IAM: permissões antes das integrações

A role `lambda-s3-validation-role-gabrielfalcao` recebeu AWSLambdaBasicExecutionRole, SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao e S3ReadSQSProcessDynamoSNSSQSFiFOPermissions-gabrielfalcao. A segunda política dá acesso ao consumo da Standard de entrada, e a terceira aos recursos específicos de leitura, persistência, notificação e envio para a FIFO.

Separar as ações deixa claro quem envia o quê e de onde: o S3 publica a notificação por uma política da própria fila; a Lambda consome pela sua role; depois usa outras ações IAM. Uma autorização não substitui a outra. [Política de consumo](../../policies/lab-02/sqs-consume.json) · [Política de integração](../../policies/lab-02/s3-dynamo-sns-fifo.json).

#### Uma nova Lambda, novas responsabilidades

No Lab 01, cada role tinha um trabalho relativamente pequeno. Agora a Lambda de arquivos precisa ler uma fila, baixar um objeto, registrar um resultado, publicar um alerta e enviar pedidos para outra fila. Isso não significa dar acesso a todos os serviços da AWS. Significa conceder exatamente essas operações nos recursos do projeto.

#### Como configurei

1. IAM → Funções → Criar função para o serviço Lambda.
2. Criei lambda-s3-validation-role-gabrielfalcao e associei AWSLambdaBasicExecutionRole para gravar logs.
3. Depois de criar as filas, acrescentei a política de consumo SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao.
4. Acrescentei a política de integração S3ReadSQSProcessDynamoSNSSQSFiFOPermissions-gabrielfalcao com os destinos específicos. Ela não precisa dar acesso administrativo a S3, DynamoDB ou SNS.
5. Conferi a relação de confiança e associei a role à Lambda 03.

| Permissão | Para quê? |
|---|---|
| ReceiveMessage, DeleteMessage, GetQueueAttributes | Receber e tratar as notificações na Standard de arquivos. |
| s3:GetObject | Baixar o objeto do bucket; o ARN termina em /* porque o acesso é aos objetos. |
| dynamodb:PutItem | Gravar ou substituir o registro do arquivo na tabela de histórico. |
| sns:Publish | Enviar a notificação ao tópico configurado. |
| sqs:SendMessage | Enfileirar pedidos transformados na FIFO compartilhada do Lab 01. |

Essas permissões pertencem à identidade da Lambda. A permissão para o **S3 publicar na fila Standard** será configurada separadamente na própria fila (resource-based policy). É como separar a chave de quem entrega uma encomenda da chave de quem abre e processa as encomendas.

#### Evidências — IAM — a identidade da Lambda de arquivos

**Figura 02.001 — Role de validação S3**

![Figura 02.001 — Role de validação S3](../../assets/screenshots/lab-02/lab-02-001-iam-role-s3-validation.png)

*Role da Lambda 03 criada em 03/12 às 16:32 BRT, três políticas: logs, consumo da Standard e integração S3/DynamoDB/SNS/FIFO.*

**Figura 02.002 — Relação de confiança**

![Figura 02.002 — Relação de confiança](../../assets/screenshots/lab-02/lab-02-002-iam-trust-s3-validation.png)

*Trust policy para lambda.amazonaws.com com sts:AssumeRole. Assim o runtime assume a identidade que autoriza o SDK.*



<a id="etapa-2-2"></a>

### 2.2 SQS Standard: receber o aviso sem carregar o arquivo

Criei `s3-arquivos-json-queue-gabrielfalcao` e `s3-arquivos-json-dlq-gabrielfalcao`. Ambas são Standard, com SSE-SQS. A notificação direta S3 → SQS utiliza uma fila Standard; o pedido já normalizado é enviado posteriormente à FIFO. O S3 não entrega o arquivo inteiro na notificação: ela fornece metadados do evento, incluindo bucket e chave do objeto.

A Standard oferece entrega pelo menos uma vez e ordenação de melhor esforço. Isso exige atenção a duplicatas e reprocessamento. A FIFO reaproveitada atende à necessidade de ordenar por grupo no fluxo de pedidos.

| Configuração observada | Valor |
|---|---|
| Visibility Timeout | 60 s |
| Retenção | 4 dias |
| Atraso / espera de recebimento | 0 s / 0 s |
| Tamanho máximo | 1024 KiB |
| DLQ | Standard de arquivos |
| Máximo de recebimentos | 3 |

A visibilidade foi ajustada para 60 s, igual ao timeout da Lambda 03. Para um ambiente de produção, revisar a margem recomendada entre visibilidade e timeout (a prática recomendada para Lambda com SQS é pelo menos seis vezes o timeout, acrescido da janela de lote), em vez de copiar os valores didáticos.

#### Por que outra fila, e por que Standard?

No Lab 01 o conteúdo da mensagem era um pedido. Aqui, o conteúdo da primeira mensagem é um aviso de que um arquivo chegou ao S3. Esse arquivo pode conter vários pedidos; a Lambda ainda precisa baixá-lo e interpretá-lo.

O S3 envia notificações diretamente para SQS Standard, não para FIFO nesse tipo de integração. Escolhemos a Standard para receber os avisos e reutilizamos a FIFO depois que os pedidos foram convertidos ao formato central. A fila Standard pode entregar uma mensagem mais de uma vez e fora da ordem original, então o consumidor deve ser preparado para duplicatas.

#### Como configurei

1. SQS → Filas → Criar fila Standard para s3-arquivos-json-dlq-gabrielfalcao.
2. Criei s3-arquivos-json-queue-gabrielfalcao também como Standard.
3. Mantive a criptografia SSE-SQS e configurei 60 segundos de visibilidade.
4. Associei a DLQ Standard à fila principal, com máximo de três recebimentos.
5. Conferi os detalhes e guardei a URL e o ARN para as integrações seguintes.

**Por que 60 segundos aqui e 30 no Lab 01?** A nova Lambda faz mais trabalho: download de objeto e chamadas a múltiplos serviços. O timeout de execução ficou em 60 s e a visibilidade também em 60 s. Essa configuração foi usada na prática, mas oferece pouca folga para retentativas. A recomendação de produção é dimensionar a visibilidade com uma margem maior (pelo menos seis vezes o timeout, somada à janela de lote).

O restante das propriedades tem o mesmo sentido explicado na seção 1.2: retenção determina por quanto tempo a fila guarda uma mensagem; atraso controla disponibilidade inicial; limite de tamanho limita a mensagem. A DLQ é uma rota de isolamento de falhas, não um backup do arquivo. O objeto continua no S3.

#### Evidências — SQS Standard — fila de ingestão e DLQ

**Figura 02.003 — DLQ Standard de arquivos**

![Figura 02.003 — DLQ Standard de arquivos](../../assets/screenshots/lab-02/lab-02-003-sqs-standard-dlq.png)

*DLQ Standard s3-arquivos-json-dlq-gabrielfalcao com SSE-SQS. Isola mensagens com falhas técnicas do processamento de arquivos.*

**Figura 02.004 — Fila Standard de arquivos**

![Figura 02.004 — Fila Standard de arquivos](../../assets/screenshots/lab-02/lab-02-004-sqs-standard-main.png)

*Fila principal Standard s3-arquivos-json-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. Recebe notificações de objetos, não o conteúdo inteiro do arquivo.*

**Figura 02.005 — Configuração da fila principal**

![Figura 02.005 — Configuração da fila principal](../../assets/screenshots/lab-02/lab-02-005-sqs-standard-configuration.png)

*Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB.*

**Figura 02.006 — Associação da DLQ**

![Figura 02.006 — Associação da DLQ](../../assets/screenshots/lab-02/lab-02-006-sqs-standard-redrive-policy.png)

*Redrive policy: fila DLQ de arquivos e máximo de 3 recebimentos. Não foi demonstrada mensagem efetivamente redirecionada.*



<a id="etapa-2-3"></a>

### 2.3 DynamoDB: quem foi processado e quem deu trabalho?

Criei a tabela `controle-arquivos-historico-gabrielfalcao`, chave de partição `nomeArquivo` (String), sem sort key, modo sob demanda. A classe Standard e a chave de propriedade AWS aparecem nas telas. O objetivo é consultar o estado de validação de cada arquivo sem depender de ler todos os logs.

A Lambda usa PutItem com nomeArquivo, timestamp, statusValidacao, bucket e, quando aplicável, detalhesErro. É um registro por nome de arquivo, não um histórico imutável de cada tentativa. O reenvio do mesmo nome pode substituir o estado anterior. PITR, Streams, TTL e proteção contra exclusão não estavam habilitados; não alego backup ou alta disponibilidade além das características do serviço.

#### Por que precisamos de um banco se o S3 já guarda os arquivos?

O S3 guarda o arquivo original. Precisamos de outro recurso para saber se ele foi validado, quando foi processado e qual erro ocorreu. Procurar essas informações apenas nos logs seria possível, mas menos prático para uma aplicação que precisa consultar o estado de um arquivo pelo nome.

DynamoDB é um banco NoSQL gerenciado. Uma tabela guarda itens (registros) compostos por atributos (campos). Cada item é identificado por uma chave primária. Aqui usamos somente uma chave de partição; não criamos uma chave de ordenação.

#### Como configurei

1. DynamoDB → Tabelas → Criar tabela.
2. Nome: controle-arquivos-historico-gabrielfalcao.
3. Chave de partição: nomeArquivo, tipo String. Sem sort key.
4. Mantive o modo de capacidade sob demanda observado na captura, sem definir manualmente unidades de leitura e escrita provisionadas.
5. Aguardei o estado Ativo e configurei o nome da tabela como variável de ambiente da Lambda.

| Atributo gravado pelo código | Significado |
|---|---|
| nomeArquivo | Identificador do item, extraído da chave S3. |
| timestamp | Momento em que o resultado foi preparado. |
| statusValidacao | ARQUIVO_VALIDADO ou ERRO_VALIDACAO_ARQUIVO. |
| bucket | Nome do bucket de origem. |
| detalhesErro | Mensagem de erro, adicionada quando aplicável. |

PutItem cria um item ou substitui o item com a mesma chave. Se enviarmos novamente um arquivo com o mesmo nome, o registro pode ser sobrescrito. Portanto “histórico” neste laboratório significa o estado registrado por arquivo, e não um diário imutável de todas as tentativas. Para guardar versões, precisaríamos de outra modelagem (por exemplo, chave de ordenação por tentativa ou versão).

PITR é recuperação para um ponto no tempo; TTL permite expirar itens; Streams registra alterações; proteção contra exclusão ajuda a evitar a remoção acidental da tabela. As capturas mostram que esses recursos não estavam habilitados. Não foram tratados como implementações já realizadas.

#### Evidências — DynamoDB — o diário do arquivo

**Figura 02.007 — Visão geral da tabela de histórico**

Tabela de histórico ativa, sob demanda, chave nomeArquivo String, sem sort key, PITR desativado; contagem retrospectiva de 3 itens. A listagem lateral contém recursos de terceiros.

*Captura preservada: `lab-02-007-dynamodb-table-overview.png`. Exibição direta reservada para revisão de privacidade: Nomes de outros alunos na listagem.*

**Figura 02.008 — Chave de partição**

![Figura 02.008 — Chave de partição](../../assets/screenshots/lab-02/lab-02-008-dynamodb-partition-key.png)

*Recorte da chave de partição nomeArquivo (String), sem sort key, estado ativo e 3 itens. PutItem usa o nome do arquivo como identidade, logo pode sobrescrever uma versão anterior.*

**Figura 02.009 — Modo de capacidade DynamoDB**

![Figura 02.009 — Modo de capacidade DynamoDB](../../assets/screenshots/lab-02/lab-02-009-dynamodb-capacity.png)

*DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados. Não é uma estratégia completa de backup.*



<a id="etapa-2-4"></a>

### 2.4 SNS: quando o arquivo dá ruim, alguém fica sabendo

Criei o tópico Standard `notificacao-erro-arquivos-gabrielfalcao` e confirmei a assinatura por e-mail. A Lambda 03 publica uma notificação quando o arquivo não possui o schema esperado ou quando ocorre erro crítico. Não precisamos abrir o console a cada upload para descobrir se ocorreu problema. O SNS entrega ao assinante, e a SQS continua responsável pela fila de trabalho.

A confirmação da assinatura não prova que o alerta específico foi entregue; o e-mail do teste inválido prova essa entrega. As imagens 010–012 não são incorporadas diretamente por conterem dados pessoais.

#### SNS e SQS: dois serviços de mensagem, dois trabalhos

A SQS guarda trabalho para consumo. O SNS (Simple Notification Service) distribui mensagens publicadas em um tópico aos assinantes configurados. Aqui, o objetivo do SNS não é processar pedidos, mas avisar que houve um problema com um arquivo.

O tópico é o canal lógico; a assinatura associa um destinatário ao tópico; o protocolo indica como a mensagem chega ao destinatário. Escolhemos e-mail.

#### Como configurei

1. Amazon SNS → Tópicos → Criar tópico Standard, nome notificacao-erro-arquivos-gabrielfalcao.
2. Copiei o ARN do tópico, que seria usado em SNS_TOPIC_ARN e na política sns:Publish.
3. Na seção Assinaturas, criei uma assinatura com protocolo Email e um endereço próprio.
4. Abri a mensagem de confirmação e confirmei a assinatura. No console, o status passou a Confirmado.
5. A Lambda foi configurada para chamar sns.publish quando o arquivo não atende ao schema ou quando há uma exceção crítica.

O assunto do e-mail ajuda a identificar o arquivo. O corpo contém o nome, o status e a mensagem de erro. Isso não substitui o DynamoDB: a tabela é a referência consultável do estado, enquanto o e-mail é uma notificação para uma pessoa.

**Quando não esperamos um alerta?** Para um arquivo cujo schema é aceito, o código não envia a notificação de erro de arquivo, ainda que um pedido individual seja descartado. Isso é uma característica do código atual, e não uma afirmação de que todo pedido foi entregue. A assinatura confirmada prova a configuração; o e-mail recebido no segundo teste prova que o alerta específico chegou.

#### Evidências — SNS — o mensageiro dos erros

**Figura 02.010 — Tópico SNS Standard**

Tópico Standard notificacao-erro-arquivos-gabrielfalcao, máximo de 256 KiB mostrado, uma assinatura de e-mail confirmada; a tela contém e-mail pessoal.

*Captura preservada: `lab-02-010-sns-standard-topic.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*

**Figura 02.011 — Assinaturas do tópico**

Listagem da assinatura EMAIL com estado Confirmado. A inscrição precisa ser confirmada antes da entrega; endereço omitido da narrativa.

*Captura preservada: `lab-02-011-sns-topic-subscription.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*

**Figura 02.012 — Confirmação da assinatura**

Detalhes da mesma assinatura confirmada; vincula o endpoint ao tópico, não prova envio de uma mensagem específica.

*Captura preservada: `lab-02-012-sns-subscription-confirmed.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*



<a id="etapa-2-5"></a>

### 2.5 Lambda 03: o tradutor de pedidos

Criei `validacao-s3-arquivos-lambda-gabrielfalcao` em Python 3.12, com 128 MB de memória, /tmp 512 MB, timeout 60 s. Três variáveis separam a configuração do código:

| Variável | Destino |
|---|---|
| DYNAMODB_TABLE_NAME | controle-arquivos-historico-gabrielfalcao |
| SNS_TOPIC_ARN | ARN do tópico de erros |
| SQS_FIFO_PEDIDOS_URL | URL da FIFO do Lab 01 |

O handler interpreta o evento SQS, admite um envelope SNS se houver Message em formato string e ignora o evento de teste `s3:TestEvent`. Para cada evento S3 real, extrai bucket e chave, decodifica a chave com unquote_plus, chama GetObject e lê o conteúdo UTF-8. O schema aceito é um objeto JSON com `lista_pedidos` do tipo list.

Cada item precisa ser um dicionário contendo id_pedido_arquivo e id_cliente_arquivo. O item que não atende é ignorado com log. A transformação produz pedidoId, clienteId, itens, origem S3_FILE, nomeArquivoOriginal e timestamp_extracao_arquivo. Assim, a Lambda 02 não precisa saber se o pedido veio de uma requisição ou de um arquivo.

```text
id_pedido_arquivo        → pedidoId
id_cliente_arquivo       → clienteId
itens_pedido_arquivo     → itens
origem                   → S3_FILE
nome do objeto           → nomeArquivoOriginal
```

O envio usa MessageGroupId igual ao pedidoId e MessageDeduplicationId montado com nome do arquivo, pedidoId e UUID aleatório. A implementação original mantém o estado ARQUIVO_VALIDADO para um arquivo cujo schema seja válido mesmo que um pedido individual seja descartado ou seu envio falhe. O catch interno de falhas SQS apenas registra o erro; isso é uma limitação importante, não uma garantia de entrega. Se ocorrer falha crítica fora desse bloco, tenta publicar aviso SNS e relança a exceção.

O código foi preservado exatamente na lógica fornecida; não troquei datetime.utcnow, raise e ou a política de deduplicação por versões idealizadas. As fotos 014–021 foram substituídas pelo código-fonte integral.

[Abrir arquivo-fonte: src/lab-02/validacao-s3-arquivos-lambda.py](../../src/lab-02/validacao-s3-arquivos-lambda.py)

[Consultar código completo original — validação de arquivos no apêndice](#codigo-lambda-03).

#### A Lambda que transforma um arquivo em pedidos

Aqui está a conexão mais importante entre os dois laboratórios. O arquivo de um sistema externo usa nomes de campos diferentes dos que a API usa. Se enviássemos esse JSON inteiro à FIFO do Lab 01, a segunda Lambda não encontraria o pedido no formato esperado.

A Lambda 03 atua como adaptador: transforma a entrada externa no contrato que já usamos. Assim, o fluxo central continua igual. Não é preciso criar uma segunda Lambda de validação de pedidos só porque o canal de entrada mudou.

#### Como configurei

1. Lambda → Criar função → validacao-s3-arquivos-lambda-gabrielfalcao, Python 3.12 e role existente de validação S3.
2. Colei o código e publiquei a função. O código original completo está no apêndice.
3. Configurei DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL com os recursos criados anteriormente.
4. Em Configuração geral, alterei o timeout para 60 s. Mantive 128 MB de memória e /tmp de 512 MB.
5. Na etapa seguinte, associei a Standard de notificações como gatilho.

#### Entendendo o algoritmo sem precisar decorar Python

| Etapa | O que o código faz | Por que faz isso |
|---|---|---|
| 1. Ler Records | Percorre as mensagens da SQS. | Uma invocação recebe um conjunto de registros, ainda que o lote configurado seja 1. |
| 2. Interpretar body | Converte texto em JSON e trata um eventual envelope SNS. | A mensagem precisa ser interpretada antes de acessar os campos. No fluxo real, S3 publica diretamente na Standard. |
| 3. Ignorar s3:TestEvent | Detecta o aviso de teste e usa continue. | O evento de teste não tem a mesma estrutura de uma notificação de objeto. |
| 4. Identificar o objeto | Extrai bucket e key; usa unquote_plus. | A chave pode estar codificada na notificação, por exemplo espaços e caracteres especiais. |
| 5. Baixar o conteúdo | s3.get_object, Body.read, decode UTF-8. | A notificação contém o endereço lógico do objeto, não o conteúdo do arquivo. |
| 6. Validar JSON e schema | json.loads; verifica objeto e lista_pedidos como lista. | Um JSON pode ser sintaticamente correto e ainda não possuir os campos exigidos. |
| 7. Verificar pedidos | Percorre a lista, ignora itens que não sejam objetos ou não tenham os dois campos obrigatórios. | Um pedido malformado não precisa impedir a leitura dos outros pedidos do mesmo arquivo. |
| 8. Normalizar | Renomeia os campos e acrescenta origem, arquivo e timestamp. | O consumidor do Lab 01 recebe o contrato que já conhece. |
| 9. Enfileirar | Envia cada pedido transformado à FIFO compartilhada. | Reaproveita a validação e a publicação no EventBridge. |
| 10. Registrar e notificar | PutItem na tabela; Publish no SNS se o arquivo for inválido. | Permite consultar o resultado e avisa sobre erros de arquivo. |
| 11. Tratar falha crítica | Registra a exceção, tenta enviar alerta e relança. | Permite que a integração trate a invocação como falha e possa tentar novamente. |

#### Um exemplo de transformação

O trecho abaixo é apenas uma ilustração baseada no formato real; não é uma nova execução de teste.

Antes (formato de entrada):
```json
{"id_pedido_arquivo":"P001","id_cliente_arquivo":"C001","itens_pedido_arquivo":[{"sku":"PROD-A","qtd":2}]}
```

Depois (campos centrais transformados):
```json
{"pedidoId":"P001","clienteId":"C001","itens":[{"sku":"PROD-A","qtd":2}],"origem":"S3_FILE","nomeArquivoOriginal":"exemplo.json"}
```

A função também acrescenta timestamp_extracao_arquivo. Os nomes se tornam compatíveis com o Lab 01, e a origem permite identificar que o pedido veio do S3.

**O que eu melhoraria depois?** O código usa UUID aleatório na deduplicação e registra falhas de envio de pedidos sem relançá-las no catch interno. Por isso, não posso usar ARQUIVO_VALIDADO como garantia de entrega de todos os pedidos. Também não exige que cada valor de ID seja não vazio. Esses pontos são aprendizados para uma futura versão, não alterações silenciosas na implementação.

#### Evidências — Lambda 03 — a ponte entre os dois laboratórios

**Figura 02.013 — Visão geral da Lambda 03**

![Figura 02.013 — Visão geral da Lambda 03](../../assets/screenshots/lab-02/lab-02-013-lambda-s3-validation-overview.png)

*Visão geral da validacao-s3-arquivos-lambda-gabrielfalcao: gatilho SQS, zero Layers. A Lambda recebe o envelope de notificação.*

**Figura 02.022 — Variáveis de ambiente**

![Figura 02.022 — Variáveis de ambiente](../../assets/screenshots/lab-02/lab-02-022-lambda-s3-environment-variables.png)

*Variáveis DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL apontam para os recursos reais; não é necessário embutir credenciais no código.*

**Figura 02.023 — Configuração geral e timeout**

![Figura 02.023 — Configuração geral e timeout](../../assets/screenshots/lab-02/lab-02-023-lambda-s3-timeout.png)

*128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado. O tempo maior contempla download e chamadas a outros serviços.*



<a id="etapa-2-6"></a>

### 2.6 Event source mapping e permissões de consumo

O gatilho da Standard está habilitado, batch size 1, sem janela de lote e sem relatório de falhas parciais. O polling e a exclusão após sucesso são responsabilidade da integração Lambda/SQS. A função precisa das permissões de consumo, embora não invoque ReceiveMessage manualmente no código.

#### Como a Lambda fica sabendo que chegou uma mensagem?

Não precisamos escrever um while infinito chamando ReceiveMessage. A integração Lambda/SQS faz essa consulta e invoca a função quando encontra trabalho. É a mesma ideia do Lab 01, mas agora a fila recebe notificações de arquivos, não pedidos.

1. Lambda → validacao-s3-arquivos-lambda-gabrielfalcao → Configuração → Gatilhos → Adicionar gatilho.
2. Selecionei SQS e a fila s3-arquivos-json-queue-gabrielfalcao, não a DLQ nem a FIFO.
3. Configurei tamanho do lote 1, sem janela de lote, e habilitei o mapeamento.
4. Conferi a política SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao e a role de execução.
5. Confirmei que o gatilho aparecia habilitado.

O UUID do mapeamento identifica a configuração de integração. Não é o ARN da função nem o ID de uma mensagem. As permissões ReceiveMessage/DeleteMessage/GetQueueAttributes dão acesso ao consumo. O sucesso do handler permite que o serviço remova a mensagem; uma exceção relançada impede que ela seja tratada como sucesso.

**Importante:** a DLQ configurada pertence à fila SQS, não a um destino de invocação assíncrona Lambda. Aqui usamos uma fonte de eventos SQS. A política de recebimentos da fila define quando uma mensagem pode ser isolada.

#### Evidências — IAM e event source mapping

**Figura 02.024 — Política de consumo da Standard**

![Figura 02.024 — Política de consumo da Standard](../../assets/screenshots/lab-02/lab-02-024-iam-sqs-consume-policy.png)

*Política SQSReadFromArquivosJsonQueueTrigger permite ReceiveMessage, DeleteMessage e GetQueueAttributes apenas na Standard de arquivos.*

**Figura 02.025 — Gatilho SQS Standard**

![Figura 02.025 — Gatilho SQS Standard](../../assets/screenshots/lab-02/lab-02-025-lambda-s3-sqs-trigger.png)

*Mapeamento de eventos habilitado na Standard: batch size 1, sem janela de lote, sem relatório parcial de falhas, sem destino de falha próprio da Lambda.*

**Figura 02.026 — Role de execução da Lambda 03**

![Figura 02.026 — Role de execução da Lambda 03](../../assets/screenshots/lab-02/lab-02-026-lambda-s3-execution-role.png)

*Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada.*



<a id="etapa-2-7"></a>

### 2.7 S3: o cofre digital e a notificação de upload

Criei o bucket `datalake-arquivos-gabrielfalcao` na região us-east-1, com bloqueio de todo acesso público e SSE-S3. Versionamento estava desabilitado. Configurei a notificação `s3-json-upload-to-sqs-gabrielfalcao` para todos os eventos de criação de objetos (`s3:ObjectCreated:*`), prefixo vazio e sufixo `.json`, com destino na fila Standard. O filtro considera o nome da chave; não valida o conteúdo JSON. Essa responsabilidade continua na Lambda.

Para o S3 publicar na fila, precisamos de uma **resource-based policy na SQS** autorizando o principal s3.amazonaws.com e sqs:SendMessage, com condições aws:SourceAccount e aws:SourceArn. Isso limita a origem ao bucket/conta esperados e reduz o risco de confused deputy. O OwnerAccess permite SQS:* ao principal da conta na fila específica, não a qualquer conta externa. Não é a role da Lambda que autoriza esse primeiro envio.

A foto 030 foi substituída pelo JSON fornecido. A cópia no apêndice preserva a estrutura e o escopo; o número da conta foi substituído por 000000000000.

[Abrir arquivo-fonte: policies/lab-02/sqs-resource-based-policy.json](../../policies/lab-02/sqs-resource-based-policy.json)

[Consultar política sqs — versão documental sanitizada no apêndice](#codigo-politica-sqs).

#### O S3: onde o arquivo realmente fica

Amazon S3 é armazenamento de objetos. Um bucket é o recipiente lógico; um objeto contém os dados do arquivo e seus metadados; a key é o nome/caminho lógico daquele objeto. Ao contrário de uma fila, o S3 é o lugar onde armazenamos o arquivo original para consulta ou download.

#### Como configurei o bucket

1. S3 → Buckets → Criar bucket, nome datalake-arquivos-gabrielfalcao, região us-east-1.
2. Mantive o bloqueio de todo acesso público. Não precisamos tornar o objeto público para a Lambda baixá-lo, pois ela recebe autorização por IAM.
3. Conferi criptografia padrão SSE-S3. O S3 gerencia a criptografia em repouso.
4. Mantive o versionamento desabilitado conforme as capturas. Isso significa que não configurei um histórico de versões recuperáveis de objetos.

#### Antes da notificação: autorizar o S3 a enviar mensagens

Para o S3 publicar na Standard, a fila precisa aceitar a ação desse serviço. Em SQS → fila principal de arquivos → Políticas de filas, configurei a política baseada em recurso. Diferentemente da role, essa política fica associada à fila e define quais principais podem realizar ações nela.

| Campo do JSON | Por que existe |
|---|---|
| Statement | Conjunto de regras de autorização. |
| Sid | Nome identificador de cada regra. |
| Principal | Identidade autorizada. Aqui há o principal da conta e o serviço s3.amazonaws.com. |
| Action | Operação permitida. Para o S3, somente SQS:SendMessage. |
| Resource | ARN da fila específica. |
| Condition / aws:SourceAccount | Restringe a origem à conta configurada. |
| Condition / aws:SourceArn | Restringe a origem ao bucket definido na política. |

Essas condições ajudam a evitar que uma origem não autorizada use o serviço como intermediário. O ID de conta do JSON publicado foi substituído por 000000000000; para reproduzir em outra conta, ajuste as referências reais antes de aplicar.

#### Como configurei o aviso de upload

1. Voltei a S3 → bucket → Propriedades → Notificações de eventos.
2. Criei a notificação s3-json-upload-to-sqs-gabrielfalcao.
3. Deixei prefixo vazio e defini sufixo .json. Prefixo filtraria o começo da chave; sufixo filtra o final. Com isso, não pedimos ao S3 para ler e validar o conteúdo.
4. Marquei todos os eventos de criação de objetos (s3:ObjectCreated:*).
5. Escolhi Fila do SQS como destino e selecionei a Standard de arquivos.
6. Salvei a notificação. O S3 enviou um evento de teste, registrado nos logs. O código ignora esse aviso e espera eventos reais de objeto.

Exemplo: arquivo_com_pedidos.json corresponde ao sufixo; documento.txt não corresponde. Já um arquivo chamado errado.json pode corresponder ao filtro e mesmo assim ter conteúdo inválido. A validação de conteúdo fica com a Lambda. O filtro e a permissão têm objetivos distintos: um escolhe eventos, o outro autoriza a entrega.

#### Evidências — S3 — armazenamento, segurança e integração

**Figura 02.027 — Propriedades do bucket**

![Figura 02.027 — Propriedades do bucket](../../assets/screenshots/lab-02/lab-02-027-s3-bucket-properties.png)

*Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados.*

**Figura 02.028 — Criptografia SSE-S3**

![Figura 02.028 — Criptografia SSE-S3](../../assets/screenshots/lab-02/lab-02-028-s3-encryption.png)

*Criptografia padrão SSE-S3. A tela também mostra bucket key habilitada (relevante para SSE-KMS), mas não se deve confundir com uso de KMS; SSE-C aparece bloqueado.*

**Figura 02.029 — Bloqueio de acesso público**

![Figura 02.029 — Bloqueio de acesso público](../../assets/screenshots/lab-02/lab-02-029-s3-public-access-block.png)

*Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas. O acesso da função continua condicionado às permissões IAM.*

**Figura 02.031 — Notificação de eventos S3**

![Figura 02.031 — Notificação de eventos S3](../../assets/screenshots/lab-02/lab-02-031-s3-event-notification.png)

*Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos.*

**Figura 02.032-v1 — Filtro .json e nome da notificação**

![Figura 02.032-v1 — Filtro .json e nome da notificação](../../assets/screenshots/lab-02/lab-02-032-v1-s3-notification-json-filter.png)

*Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json. Filtra a chave, não o conteúdo do objeto.*

**Figura 02.032-v2 — Eventos de criação de objetos**

![Figura 02.032-v2 — Eventos de criação de objetos](../../assets/screenshots/lab-02/lab-02-032-v2-s3-notification-json-filter.png)

*Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart.*

**Figura 02.032-v3 — Destino SQS da notificação**

![Figura 02.032-v3 — Destino SQS da notificação](../../assets/screenshots/lab-02/lab-02-032-v3-s3-notification-json-filter.png)

*Terceira parte: destino Fila do SQS, ARN da Standard específica. A política baseada em recurso permite que o S3 publique ali.*

**Figura 02.033 — Política de integração da Lambda 03**

![Figura 02.033 — Política de integração da Lambda 03](../../assets/screenshots/lab-02/lab-02-033-iam-s3-dynamo-sns-fifo-policy.png)

*Política S3ReadSQSProcessDynamoSNSSQSFiFOPermissions: s3:GetObject no bucket/*, dynamodb:PutItem na tabela, sns:Publish no tópico e sqs:SendMessage na FIFO compartilhada.*



<a id="etapa-2-8"></a>

### 2.8 Teste 01: arquivo de schema válido

O primeiro teste utilizou [arquivo_com_pedidos.json](../../tests/lab-02/arquivo_com_pedidos.json), contendo os pedidos S3P001-gabrielfalcao e S3P002-gabrielfalcao com os campos esperados e um terceiro propositalmente incompleto. A intenção foi verificar a separação entre schema do arquivo e validação individual dos pedidos.

O log mostra que a Lambda recebeu o evento de teste do S3 às 19:52:44 UTC e o ignorou corretamente. Às 19:57:40 UTC do dia 03/12, recebeu a notificação do arquivo real. A tabela registrou ARQUIVO_VALIDADO às 19:57:40.771389Z, conforme histórico do teste e captura retrospectiva. Os dois primeiros pedidos deveriam seguir o fluxo FIFO/validação; o incompleto deveria ser descartado. Entretanto as capturas 036 e 037 terminam antes das linhas de envio, e os logs individuais 039 e 040 ficaram indisponíveis. Não há confirmação visual individual de publicação dos dois eventos, nem seus IDs. Um arquivo válido não prova por si só que cada pedido chegou ao destino.

#### Como preparei o teste válido

O objetivo era testar o caminho de entrada S3 com um arquivo contendo dois pedidos com campos esperados e um terceiro propositalmente incompleto. Isso permite verificar que a validade do arquivo (a estrutura externa) é diferente da validade de cada pedido.

1. Preparei arquivo_com_pedidos.json com a chave lista_pedidos e a lista de três objetos.
2. Entrei em S3 → bucket de arquivos → Objetos → Fazer upload.
3. Enviei o arquivo. A notificação de criação deveria entrar na SQS Standard e invocar a Lambda 03.
4. No CloudWatch, procurei o nome do objeto no grupo de logs da Lambda de arquivos. As capturas registram o início do processamento.
5. No DynamoDB → Explorar itens, selecionei a tabela de histórico e conferi o status ARQUIVO_VALIDADO.
6. Para verificar cada pedido de ponta a ponta, o ideal seria também encontrar S3P001 e S3P002 nos logs da Lambda 02 e os retornos de PutEvents. Essas capturas não foram recuperadas.

O registro de status e o início de processamento são evidências reais. O código prevê que os dois pedidos válidos sejam enviados e o incompleto seja ignorado, mas não vamos transformar essa previsão em confirmação visual individual. Um bom laboratório também ensina a distinguir o que foi observado do que foi planejado.

O teste não tem como objetivo medir throughput, custo, latência normal ou processamento exatamente uma vez.

#### Evidências — Teste do arquivo válido

**Figura 02.034 — JSON de teste válido**

![Figura 02.034 — JSON de teste válido](../../assets/screenshots/lab-02/lab-02-034-test-valid-json.png)

*Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto. O schema do arquivo e a validade de cada pedido são verificações diferentes.*

**Figura 02.035 — Objetos enviados ao S3**

![Figura 02.035 — Objetos enviados ao S3](../../assets/screenshots/lab-02/lab-02-035-s3-uploaded-test-files.png)

*Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12. O arquivo do Lab 03 foi enviado em 04/12. Classe Standard.*

**Figura 02.036 — CloudWatch — início do processamento**

![Figura 02.036 — CloudWatch — início do processamento](../../assets/screenshots/lab-02/lab-02-036-cloudwatch-s3-valid-schema.png)

*Log de 03/12: s3:TestEvent recebido e ignorado às 19:52:44 UTC; nova execução às 19:57:40 UTC inicia processamento de arquivo_com_pedidos.json. A captura não chega à linha de sucesso do schema.*

**Figura 02.037 — CloudWatch — recorte do mesmo stream**

![Figura 02.037 — CloudWatch — recorte do mesmo stream](../../assets/screenshots/lab-02/lab-02-037-cloudwatch-s3-fifo-orders.png)

*Outro recorte do mesmo stream, mostrando o evento de teste e o início do processamento do arquivo. Não mostra as linhas de envio dos pedidos nem descarte do inválido; nome planejado não é prova do resultado.*

**Figura 02.038 — Histórico do arquivo válido**

![Figura 02.038 — Histórico do arquivo válido](../../assets/screenshots/lab-02/lab-02-038-dynamodb-valid-file.png)

*Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO. Também há registro inválido e arquivo posterior do Lab 03.*



<a id="etapa-2-9"></a>

### 2.9 Teste 02: arquivo de schema inválido

O segundo arquivo [arquivo_schema_invalido.json](../../tests/lab-02/arquivo_schema_invalido.json) continha:

```json
{
  "alguma_outra_chave": "sem_lista_pedidos"
}
```

Ele é um JSON válido, mas não atende ao contrato da aplicação. Às 19:59:55 UTC, o histórico registrou ERRO_VALIDACAO_ARQUIVO, com detalhe: “Schema do arquivo inválido. Esperada chave 'lista_pedidos' contendo uma lista.” Às 16:59 BRT, chegou o e-mail correspondente do SNS. Essa foi a comprovação do caminho de erro de negócio; não é prova de falha técnica com retentativas e DLQ.

A foto 046, coletada em 05/12, contém três registros, incluindo o arquivo adicional do Lab 03. O terceiro registro mostra que o histórico permaneceu sendo reutilizado, não um terceiro teste do Lab 02. As fotos 042 e 043 dos logs não foram recuperadas; a tabela e o e-mail sustentam o resultado. A foto 047 de estado final das filas não foi obtida porque as filas já não apareciam no console na coleta; não é possível determinar a causa da indisponibilidade.

#### Como testei um arquivo inválido, sem precisar quebrar a infraestrutura

O segundo teste foi proposital: um arquivo com extensão .json e sintaxe válida, mas sem a chave obrigatória lista_pedidos. É uma maneira de verificar a regra de negócio sem provocar indisponibilidade de serviços.

1. Preparei arquivo_schema_invalido.json com uma chave diferente da esperada.
2. Fiz o upload para o mesmo bucket. Como o nome termina em .json, o filtro permite que o S3 envie a notificação.
3. O código interpreta o conteúdo, verifica o schema e registra o erro em controle-arquivos-historico-gabrielfalcao.
4. A função chama SNS Publish quando o arquivo não é validado. Recebi a mensagem de erro por e-mail.
5. No DynamoDB, consultei os registros e confirmei que o arquivo inválido ficou com ERRO_VALIDACAO_ARQUIVO. As capturas de CloudWatch específicas desse erro não foram recuperadas.

| Cenário | Comportamento previsto pelo código |
|---|---|
| JSON malformado | Registra erro de conteúdo e notifica se o restante da execução for bem-sucedido. |
| JSON válido sem lista_pedidos | Registra erro de schema e notifica. Foi o teste realizado. |
| Arquivo válido com pedido individual incompleto | Pula aquele pedido; arquivo pode continuar marcado como válido. |
| Exceção técnica crítica | Tenta notificar e relança a exceção para a integração tratar como falha. |

O arquivo inválido não precisa ir para a DLQ só por ser inválido. Se a função tratou o erro de negócio, gravou o status, enviou o alerta e terminou com sucesso, ela cumpriu sua responsabilidade. DLQ é relevante quando a mensagem não consegue ser processada após tentativas. Não realizamos comprovação de redirecionamento nesse teste.

Quando voltamos para coletar as fotos, algumas filas já não apareciam no console. Não sabemos a causa e não vamos reconstruir uma captura como se fosse original. A tabela e o e-mail recebido são a evidência disponível.

#### Evidências — Teste do arquivo inválido

**Figura 02.041 — JSON de schema inválido**

![Figura 02.041 — JSON de schema inválido](../../assets/screenshots/lab-02/lab-02-041-test-invalid-json.png)

*JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos. Falha de schema, não de sintaxe JSON.*

**Figura 02.044 — Registro do arquivo inválido**

![Figura 02.044 — Registro do arquivo inválido](../../assets/screenshots/lab-02/lab-02-044-dynamodb-invalid-file.png)

*Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe. O histórico textual do teste e e-mail complementam.*

**Figura 02.045 — Notificação de erro recebida por e-mail**

Notificação recebida às 16:59 de 03/12: erro de validação para arquivo_schema_invalido.json, ERRO_VALIDACAO_ARQUIVO e mensagem de ausência da lista esperada. O original contém endereço e link de cancelamento, por isso não é exibido.

*Captura preservada: `lab-02-045-sns-email-received.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal e link de cancelamento da assinatura.*

**Figura 02.046 — Resultado consolidado no DynamoDB**

![Figura 02.046 — Resultado consolidado no DynamoDB](../../assets/screenshots/lab-02/lab-02-046-dynamodb-final-results.png)

*Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03. É retrospectiva, não uma captura de apenas dois itens.*



**Resultado do Lab 02:** ingestão S3, registro de arquivo válido e tratamento de schema inválido com e-mail confirmados. A publicação individual dos pedidos do arquivo não foi recuperada como evidência independente; DLQ associada, sem teste de redirecionamento comprovado. [Registro dos testes](../../tests/lab-02/resultados.md).

### O que os dois laboratórios têm em comum?

| Elemento | Entrada API | Entrada por arquivo |
|---|---|---|
| Unidade de entrada | Pedido HTTP | Objeto JSON, possivelmente vários pedidos |
| Primeira função | Lambda 01 | Lambda 03 |
| Buffer inicial | FIFO de pedidos | Standard de notificações |
| Contrato central | pedidoId, clienteId, itens | Mesmo contrato, após normalização |
| Validação central | Lambda 02 | Lambda 02 |
| Evento de saída | NovoPedidoValidado | NovoPedidoValidado |
| Evidência de erro de arquivo | Não se aplica | Histórico DynamoDB + SNS |

A reutilização do pipeline foi o principal aprendizado. A entrada pode mudar sem que o consumidor central tenha de conhecer todos os formatos externos. Isso é desacoplamento por contrato; não é sinônimo de ausência de dependências.

## Conexão com o próximo laboratório

Temos duas entradas e um contrato central. O próximo laboratório adiciona uma regra para NovoPedidoValidado, uma fila Standard de trabalho e a Lambda que registra pedidos na tabela final do DynamoDB. O histórico de arquivos permanece separado da tabela de pedidos.

**Continue:** [Lab 03 — Processamento central](../lab-03/README.md).

<a id="apendice-codigos"></a>

## Apêndice — códigos completos

Os exemplos e explicações estão abertos. Os códigos integrais abaixo podem ser expandidos; foram mantidos como registrados na implementação. Consulte os arquivos versionados para reutilização.

<a id="codigo-lambda-03"></a>

### Código completo original — validação de arquivos

Esta é a função mais extensa porque conecta vários serviços. Em vez de decorar as linhas, procure as responsabilidades na ordem em que são executadas.

| Bloco | Leia procurando |
|---|---|
| Imports | urllib.parse decodifica a chave S3; uuid gera o identificador usado na deduplicação; datetime gera timestamps. |
| Configuração | Três variáveis de ambiente e quatro clientes/recursos AWS. |
| Leitura do evento | Records, body, eventual Message e tratamento de s3:TestEvent. |
| Download | get_object, leitura e decode UTF-8. |
| Validação | json.loads e verificação de lista_pedidos; distingue schema de sintaxe. |
| Transformação | Campos do arquivo convertidos para pedidoId, clienteId e itens; acrescenta origem. |
| SQS | send_message por pedido, com MessageGroupId e deduplication_id. |
| DynamoDB | put_item grava o resultado por nomeArquivo. |
| SNS | publish quando o arquivo é inválido ou na tentativa de notificar falha crítica. |
| Tratamento de exceções | Erro de envio individual apenas registrado; erro crítico relançado. Essa distinção é uma limitação importante. |

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```python
import json
import os
import boto3
from datetime import datetime
import urllib.parse
import uuid


# Variáveis de ambiente

DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']
SNS_TOPIC_ARN = os.environ['SNS_TOPIC_ARN']
SQS_FIFO_PEDIDOS_URL = os.environ['SQS_FIFO_PEDIDOS_URL']


# Clientes AWS

s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')
sqs = boto3.client('sqs')

table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print(f"Evento SQS (arquivos) recebido: {event}")

    for record in event['Records']:

        s3_event_message_body = record['body']

        object_key = None
        bucket_name = None

        try:

            s3_event_message = json.loads(
                s3_event_message_body
            )

            if (
                'Message' in s3_event_message
                and isinstance(s3_event_message['Message'], str)
            ):
                s3_notification = json.loads(
                    s3_event_message['Message']
                )
            else:
                s3_notification = s3_event_message

            # Ignorar evento de teste enviado pelo S3

            if s3_notification.get('Event') == 's3:TestEvent':
                print("Evento de teste do S3 recebido.")
                continue

            for s3_record in s3_notification['Records']:

                bucket_name = s3_record['s3']['bucket']['name']

                object_key_encoded = (
                    s3_record['s3']['object']['key']
                )

                object_key = urllib.parse.unquote_plus(
                    object_key_encoded
                )

                print(
                    f"Processando arquivo: "
                    f"s3://{bucket_name}/{object_key}"
                )

                # Download do arquivo S3

                s3_object = s3.get_object(
                    Bucket=bucket_name,
                    Key=object_key
                )

                file_content = (
                    s3_object['Body'].read().decode('utf-8')
                )

                status_validacao_arquivo = (
                    "ERRO_VALIDACAO_ARQUIVO"
                )

                detalhes_erro_arquivo = (
                    "Conteúdo do arquivo não é JSON válido."
                )

                arquivo_data = None

                try:

                    arquivo_data = json.loads(file_content)

                    # Validar schema do arquivo

                    if (
                        isinstance(arquivo_data, dict)
                        and 'lista_pedidos' in arquivo_data
                        and isinstance(
                            arquivo_data['lista_pedidos'], list
                        )
                    ):

                        status_validacao_arquivo = (
                            "ARQUIVO_VALIDADO"
                        )

                        detalhes_erro_arquivo = None

                        print(
                            f"Schema do arquivo "
                            f"{object_key} validado."
                        )

                        # Extrair pedidos

                        for pedido_item in (
                            arquivo_data['lista_pedidos']
                        ):

                            if (
                                not isinstance(pedido_item, dict)
                                or 'id_pedido_arquivo'
                                not in pedido_item
                                or 'id_cliente_arquivo'
                                not in pedido_item
                            ):

                                print(
                                    f"Pedido inválido no arquivo "
                                    f"{object_key}: {pedido_item}. "
                                    "Campos obrigatórios ausentes."
                                )

                                continue

                            # Transformar pedido para o
                            # padrão do Laboratório 01

                            pedido_formatado = {

                                'pedidoId': str(
                                    pedido_item.get(
                                        'id_pedido_arquivo'
                                    )
                                ),

                                'clienteId': str(
                                    pedido_item.get(
                                        'id_cliente_arquivo'
                                    )
                                ),

                                'itens': pedido_item.get(
                                    'itens_pedido_arquivo', []
                                ),

                                'origem': 'S3_FILE',

                                'nomeArquivoOriginal': object_key,

                                'timestamp_extracao_arquivo':
                                    datetime.utcnow().isoformat()
                                    + "Z"
                            }

                            try:

                                deduplication_id = (
                                    f"{object_key}-"
                                    f"{pedido_formatado['pedidoId']}-"
                                    f"{uuid.uuid4()}"
                                )

                                # Enviar para a FIFO do Lab 01

                                sqs.send_message(

                                    QueueUrl=SQS_FIFO_PEDIDOS_URL,

                                    MessageBody=json.dumps(
                                        pedido_formatado
                                    ),

                                    MessageGroupId=str(
                                        pedido_formatado['pedidoId']
                                    ),

                                    MessageDeduplicationId=(
                                        deduplication_id
                                    )
                                )

                                print(
                                    f"Pedido "
                                    f"{pedido_formatado['pedidoId']} "
                                    f"do arquivo {object_key} "
                                    "enviado para SQS FIFO Pedidos."
                                )

                            except Exception as sqs_e:

                                print(
                                    f"Erro ao enviar pedido do "
                                    f"arquivo {object_key} "
                                    f"para SQS FIFO: {str(sqs_e)}"
                                )

                    else:

                        detalhes_erro_arquivo = (
                            "Schema do arquivo inválido. "
                            "Esperada chave 'lista_pedidos' "
                            "contendo uma lista."
                        )

                        print(detalhes_erro_arquivo)

                except json.JSONDecodeError as je:

                    print(
                        f"Arquivo {object_key} não é "
                        f"um JSON válido: {str(je)}"
                    )

                # Registrar resultado no DynamoDB

                item_to_put = {

                    'nomeArquivo': object_key,

                    'timestamp':
                        datetime.utcnow().isoformat() + "Z",

                    'statusValidacao':
                        status_validacao_arquivo,

                    'bucket': bucket_name
                }

                if detalhes_erro_arquivo:

                    item_to_put['detalhesErro'] = (
                        detalhes_erro_arquivo
                    )

                table.put_item(Item=item_to_put)

                # Notificar via SNS em caso de arquivo inválido

                if (
                    status_validacao_arquivo
                    != "ARQUIVO_VALIDADO"
                ):

                    message_sns = (
                        f"Erro de validação no ARQUIVO: "
                        f"{object_key} do bucket "
                        f"{bucket_name}.\n"
                    )

                    message_sns += (
                        f"Status: "
                        f"{status_validacao_arquivo}\n"
                    )

                    if detalhes_erro_arquivo:

                        message_sns += (
                            f"Detalhes: "
                            f"{detalhes_erro_arquivo}"
                        )

                    sns.publish(

                        TopicArn=SNS_TOPIC_ARN,

                        Message=message_sns,

                        Subject=(
                            "Erro de Validação de ARQUIVO S3 - "
                            f"{object_key}"
                        )
                    )

                    print(
                        "Notificação de erro de ARQUIVO "
                        f"enviada para SNS para {object_key}"
                    )

        except Exception as e:

            err_msg = (
                "Erro crítico ao processar SQS record "
                f"(body: {s3_event_message_body}): {str(e)}"
            )

            if object_key:

                err_msg = (
                    "Erro crítico ao processar SQS record "
                    f"para arquivo {object_key} "
                    f"(body: {s3_event_message_body}): {str(e)}"
                )

            print(err_msg)

            try:

                sns.publish(

                    TopicArn=SNS_TOPIC_ARN,

                    Message=err_msg,

                    Subject=(
                        "Erro Crítico no Processamento "
                        "de Arquivo S3"
                    )
                )

            except Exception as sns_e:

                print(
                    "Falha ao enviar notificação SNS "
                    f"sobre erro crítico: {str(sns_e)}"
                )

            raise e

    return {

        'statusCode': 200,

        'body': (
            'Processamento de arquivos S3 '
            'e envio de pedidos concluído'
        )
    }
```

</details>

<a id="codigo-politica-sqs"></a>

### Política SQS — versão documental sanitizada

Esta não é uma função Python. É a política da própria fila Standard que autoriza o S3 a entregar a notificação. A primeira declaração preserva o acesso do principal da conta à fila; a segunda restringe o serviço S3 à ação SendMessage e às condições do bucket e da conta. O número 000000000000 é um marcador documental, não um ID de conta para uso.

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Id": "PolicyForS3ToSQS",
  "Statement": [
    {
      "Sid": "OwnerAccess",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::000000000000:root"
      },
      "Action": "SQS:*",
      "Resource": "arn:aws:sqs:us-east-1:000000000000:s3-arquivos-json-queue-gabrielfalcao"
    },
    {
      "Sid": "AllowS3ToSendMessage",
      "Effect": "Allow",
      "Principal": {
        "Service": "s3.amazonaws.com"
      },
      "Action": "SQS:SendMessage",
      "Resource": "arn:aws:sqs:us-east-1:000000000000:s3-arquivos-json-queue-gabrielfalcao",
      "Condition": {
        "StringEquals": {
          "aws:SourceAccount": "000000000000"
        },
        "ArnLike": {
          "aws:SourceArn": "arn:aws:s3:::datalake-arquivos-gabrielfalcao"
        }
      }
    }
  ]
}
```

</details>

[Voltar ao índice](#navegacao)


---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 01](../lab-01/README.md) · [Lab 03 →](../lab-03/README.md)
