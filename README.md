# 📦 AWS Serverless Event-Driven Order Pipeline — Diário de Bordo

> Quatro laboratórios, dois canais de entrada e uma boa dose de aprendizado. Uma jornada prática na Semana do Desenvolvedor da Escola da Nuvem, na preparação para AWS Certified Developer Associate.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900)
![Event driven](https://img.shields.io/badge/Arquitetura-Event--Driven-7C3AED)
![Documentação](https://img.shields.io/badge/Documentação-v0.3-blue)

## 📋 TL;DR (Resumo executivo)

| Aspecto | Descrição |
|---|---|
| **O que é** | Pipeline serverless de ingestão, validação e processamento assíncrono de pedidos, construído em quatro laboratórios complementares. |
| **Problema** | Receber pedidos tanto por API REST quanto por arquivos JSON, sem exigir que o cliente espere todas as etapas de processamento e sem duplicar a lógica central de validação. |
| **Stack dos Labs 01 e 02** | Python 3.12 · Boto3 · API Gateway REST · AWS Lambda · Amazon SQS FIFO/Standard · EventBridge Classic · S3 · DynamoDB · SNS · IAM · CloudWatch. |
| **Resultado comprovado** | POST recebido e enfileirado; primeiro pedido rastreado até a publicação bem-sucedida no EventBridge; arquivo válido registrado no DynamoDB; arquivo de schema inválido registrado e notificado por e-mail. |
| **Estado** | Labs 01 e 02 documentados nesta versão; Labs 03 e 04 implementados e com evidências de testes registradas no histórico, documentação detalhada pendente de coleta. Redirecionamento efetivo para DLQ não comprovado. |

Não é um sistema em produção, nem um benchmark de escala. É um laboratório educacional em sandbox, na região us-east-1. O objetivo é aprender a construir, investigar e explicar integrações reais — inclusive quando elas resolvem não colaborar. 😄

## Índice

- [Contexto e arquitetura](#contexto-e-arquitetura)
- [Laboratório 01 — Ingestão via API REST](#laboratorio-01)
- [Laboratório 02 — Ingestão via S3](#laboratorio-02)
- [Laboratórios 03 e 04 — Próximas seções](#laboratorios-03-e-04)
- [Resultados, limites e melhorias](#resultados-e-limites)
- [Organização e créditos](#organizacao-e-creditos)

<a id="contexto-e-arquitetura"></a>

## 🏗️ Contexto e arquitetura

A ideia é parecida com uma central de pedidos: alguns chegam individualmente pelo balcão (API); outros chegam em lotes, numa caixa de arquivos (S3). Em vez de criar dois departamentos completos para fazer a mesma validação, construímos dois pontos de entrada que convergem para a mesma fila de pedidos.

No primeiro laboratório, montamos a entrada HTTP e a validação assíncrona. No segundo, adicionamos a ingestão de objetos, o histórico de arquivos e alertas. Os dois canais convergem na FIFO. A partir do EventBridge, os laboratórios seguintes estendem o sistema com processamento central e operações de alteração/cancelamento.

### Visão geral — evolução dos quatro laboratórios

```mermaid
flowchart LR
    subgraph L1["Lab 01 — API e validação"]
        C[Cliente HTTP] --> API[API Gateway REST]
        API --> L01[Lambda 01]
        L01 --> QF[SQS FIFO pedidos]
        QF -. falhas .-> DF[DLQ FIFO]
        QF --> L02[Lambda 02]
        L02 --> EB[EventBridge Classic]
    end
    subgraph L2["Lab 02 — Ingestão S3"]
        S3[S3 JSON] --> QS[SQS Standard arquivos]
        QS -. falhas .-> DS[DLQ Standard]
        QS --> L03[Lambda 03]
        L03 --> H[DynamoDB histórico]
        L03 -->|erro de arquivo ou crítico| SNS[SNS]
        SNS --> E[Email]
    end
    L03 -->|pedidos normalizados| QF
    subgraph L34["Labs 03 e 04 — documentação pendente"]
        P[SQS pendentes] --> LP[Lambda 04]
        P -.-> DP[DLQ pendentes]
        CA[SQS cancelamento] --> LC[Lambda 05]
        CA -.-> DC[DLQ cancelamento]
        AL[SQS alteração] --> LA[Lambda 06]
        AL -.-> DA[DLQ alteração]
        LP --> DB[DynamoDB pedidos]
        LC --> DB
        LA --> DB
    end
    EB -->|NovoPedidoValidado| P
    EB -->|CancelarPedido| CA
    EB -->|AlterarPedido| AL
```

*Diagrama autoral elaborado a partir do fluxo implementado e dos registros dos laboratórios. As setas pontilhadas representam a configuração de isolamento de falhas, não testes concluídos. IAM e CloudWatch são transversais e foram omitidos para facilitar a leitura.*

As duas imagens de referência da arquitetura geral apresentadas na escola foram organizadas em `assets/architectures/overview/` e `assets/architectures/lab-02/`. Como ambas mostram os quatro fluxos e a autorização de publicação não está confirmada, não as reproduzo diretamente nesta narrativa. No diagrama original, a Lambda após a FIFO aparece rotulada como validação de arquivos; no código implementado, ela valida **pedidos**. A validação de arquivos é a Lambda 03.

### Como ler as evidências

Cada captura tem um identificador estável `lab-XX-NNN` (a 032 do Lab 02 foi dividida em três versões). Todas as capturas recebidas foram revisadas visualmente e organizadas em seus diretórios. As imagens selecionadas aparecem junto à respectiva configuração; os originais com dados de conta, endpoints, endereços, receipt handles ou recursos de terceiros ficam indicados pelo nome, sem serem destacados no README. **Isso não remove os originais já enviados nem os dados do histórico Git.** A revisão de exposição ainda está pendente. Algumas telas foram capturadas retrospectivamente em 05/12/2026 e já mostram recursos dos laboratórios posteriores. Não confunda evidência de configuração com resultado de um teste.

<a id="laboratorio-01"></a>

## 🚀 Laboratório 01 — Ingestão de pedidos via API REST

**03/12/2026 · primeira etapa.**

O cliente envia uma solicitação POST. Uma Lambda valida o mínimo necessário e entrega o trabalho à SQS FIFO. Outra Lambda consome, valida os itens e publica um evento de negócio. O cliente recebe a confirmação de enfileiramento, não uma promessa de que o pedido já foi processado. É a diferença entre pegar uma senha no atendimento e sair de lá com o problema resolvido.

```mermaid
flowchart LR
    A[Cliente HTTP] -->|POST /pedidos| B[API Gateway REST]
    B --> C[Lambda pré-validação]
    C -->|SendMessage| D[SQS FIFO pedidos]
    D -->|polling| E[Lambda validação]
    E -->|PutEvents| F[EventBridge Classic]
    D -. limite de recebimentos .-> G[DLQ FIFO]
    C -. logs .-> H[CloudWatch Logs]
    E -. logs .-> H
```

### Ato I — A base de segurança: IAM

Antes de pedir à Lambda para sair trabalhando, é necessário dar a ela as permissões apropriadas. Uma role é o crachá; a trust policy diz quem pode usá-lo e as permission policies dizem quais portas ele abre. Não confundir os dois é uma pequena vitória para a paz de espírito de quem depura `AccessDenied`.

| Role | Permissões associadas |
|---|---|
| `lambda-prevalidacao-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSSendMessageToPedidosFIFO-gabrielfalcao |
| `lambda-validacao-pedidos-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSReadEventBridgePutPolicy-gabrielfalcao |

A primeira só envia mensagens à fila de pedidos. A segunda consome mensagens (ReceiveMessage, DeleteMessage e GetQueueAttributes) e publica eventos no barramento específico (events:PutEvents). Ambas possuem a política gerenciada para logs. Não configuramos chaves de acesso estáticas no handler: Boto3 usa as credenciais temporárias da role.

Políticas de referência com ID de conta substituído: [envio FIFO](./policies/lab-01/sqs-send-message.json) · [consumo e publicação](./policies/lab-01/sqs-read-eventbridge-put.json). Os originais foram consultados nas fotos 002 e 005; estes JSONs são referências documentais e exigem adaptação antes do uso.

<details>
<summary>1. IAM — cada Lambda com seu crachá — 6 captura(s)</summary>

**Lab 01 · 001 — iam role prevalidacao**

Role de pré-validação criada em 03/12 às 11:53 BRT; duas políticas, a gerenciada de logs e a inline de envio. Separa a identidade do produtor da identidade do consumidor.

Arquivo organizado: `lab-01-001-iam-role-prevalidacao.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 002 — iam policy sqs send message**

Política SQSSendMessageToPedidosFIFO: permite exclusivamente sqs:SendMessage na FIFO principal. O produtor não precisa receber ou excluir mensagens.

Arquivo organizado: `lab-01-002-iam-policy-sqs-send-message.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 003 — iam trust lambda prevalidacao**

Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole. Identifica quem assume a role; não concede acesso a filas por si só.

![Lab 01 — 003: Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole](./assets/screenshots/lab-01/lab-01-003-iam-trust-lambda-prevalidacao.png)

---

**Lab 01 · 004 — iam role validacao pedidos**

Role da validação criada às 11:54 BRT; política de logs e política inline de consumo/publicação. A função tem uma responsabilidade diferente da pré-validação.

Arquivo organizado: `lab-01-004-iam-role-validacao-pedidos.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 005 — iam policy sqs eventbridge**

SQSReadEventBridgePutPolicy: ReceiveMessage, DeleteMessage e GetQueueAttributes na FIFO, mais events:PutEvents no barramento. Corrige a falta de permissão do gatilho.

Arquivo organizado: `lab-01-005-iam-policy-sqs-eventbridge.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 006 — iam trust lambda validacao**

Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS.

![Lab 01 — 006: Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS.](./assets/screenshots/lab-01/lab-01-006-iam-trust-lambda-validacao.png)

</details>


### Ato II — As filas FIFO e a DLQ

Criei `pedidos-fifo-queue-gabrielfalcao.fifo` e `pedidos-fifo-dlq-gabrielfalcao.fifo`, ambas FIFO com SSE-SQS. A primeira é a fila de pedidos e a segunda recebe mensagens que não puderam ser processadas dentro da política de recebimentos.

| Configuração observada na fila principal | Valor |
|---|---|
| Visibility Timeout | 30 s |
| Retenção | 4 dias |
| Atraso de entrega | 0 s |
| Tempo de espera de recebimento da fila | 0 s |
| Tamanho máximo | 1024 KiB |
| Deduplicação baseada em conteúdo | Desabilitada |
| Alto throughput | Desabilitado |
| Escopo de deduplicação / throughput | Por fila |
| DLQ | FIFO de pedidos |
| Máximo de recebimentos | 3 |

O Visibility Timeout não é o tempo de retenção: ele deixa uma mensagem temporariamente invisível para outros consumidores após o recebimento. Se a função falha e a mensagem não é removida, ela pode voltar a ficar disponível. O limite de recebimentos permite isolar falhas persistentes; isso não substitui uma estratégia de investigação e redrive.

A ordenação FIFO ocorre por grupo de mensagens, não globalmente entre todos os pedidos. Usamos o ID do pedido como MessageGroupId. O ID de deduplicação precisa ser enviado porque a deduplicação por conteúdo foi desativada. Ainda assim, uma FIFO não torna toda a aplicação magicamente idempotente.

<details>
<summary>2. SQS FIFO — o amortecedor entre produtor e consumidor — 4 captura(s)</summary>

**Lab 01 · 007 — sqs fifo dlq**

DLQ FIFO de pedidos com SSE-SQS, sem DLQ própria e sem modo de alto throughput. É a fila de isolamento de falhas do consumo.

Arquivo organizado: `lab-01-007-sqs-fifo-dlq.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 008 — sqs fifo main queue**

FIFO principal com SSE-SQS, alto throughput desativado e DLQ habilitada. É a fronteira assíncrona entre entrada e validação.

Arquivo organizado: `lab-01-008-sqs-fifo-main-queue.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 009 — sqs fifo configuration**

Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila.

![Lab 01 — 009: Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila.](./assets/screenshots/lab-01/lab-01-009-sqs-fifo-configuration.png)

---

**Lab 01 · 010 — sqs fifo redrive policy**

Política de redirecionamento: associa pedidos-fifo-dlq-gabrielfalcao.fifo e define máximo de 3 recebimentos. Configuração, não prova de redrive executado.

Arquivo organizado: `lab-01-010-sqs-fifo-redrive-policy.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato III — Lambda 01: o porteiro dos pedidos

Função `pre-validacao-lambda-gabrielfalcao`, Python 3.12, memória 128 MB, armazenamento efêmero 512 MB e timeout de 3 s. A variável `SQS_QUEUE_URL` define o destino, e a role de pré-validação permite enviar à fila. A função é invocada de forma síncrona pela integração REST.

O código interpreta o body, extrai pedidoId e clienteId, rejeita valores ausentes, envia o corpo original à SQS e devolve um JSON. Se o JSON não puder ser interpretado, retorna 400; em falhas inesperadas retorna 500. A resposta 200 significa que o envio para a fila foi concluído, não que todas as etapas posteriores terminaram.

```python
response = sqs.send_message(
    QueueUrl=SQS_QUEUE_URL,
    MessageBody=json.dumps(body),
    MessageGroupId=str(pedido_id),
    MessageDeduplicationId=str(context.aws_request_id)
)
```

O Request ID é único por invocação. Uma nova requisição do cliente para o mesmo pedido pode gerar outro ID de deduplicação; por isso a implementação não assegura deduplicação de negócio entre tentativas independentes. A escolha foi mantida como no laboratório, não refatorada silenciosamente.

[Abrir arquivo-fonte: src/lab-01/pre-validacao-lambda.py](./src/lab-01/pre-validacao-lambda.py)

<details>
<summary>Código completo original — pré-validação</summary>

```python
import json
import os
import boto3

SQS_QUEUE_URL = os.environ['SQS_QUEUE_URL']

sqs = boto3.client('sqs')


def lambda_handler(event, context):

    print(f"Evento recebido do API Gateway: {event}")

    try:
        body_str = event.get('body', '{}')

        if not body_str:
            body_str = '{}'

        body = json.loads(body_str)

        pedido_id = body.get('pedidoId')
        cliente_id = body.get('clienteId')

        if not pedido_id or not cliente_id:

            print("Erro: pedidoId ou clienteId ausente.")

            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'message': 'pedidoId e clienteId são obrigatórios'
                })
            }

        response = sqs.send_message(
            QueueUrl=SQS_QUEUE_URL,
            MessageBody=json.dumps(body),
            MessageGroupId=str(pedido_id),
            MessageDeduplicationId=str(context.aws_request_id)
        )

        print(f"Mensagem enviada para SQS: {response['MessageId']}")

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'Pedido recebido e enfileirado',
                'sqsMessageId': response['MessageId']
            })
        }

    except json.JSONDecodeError:

        print("Erro: Corpo da requisição não é um JSON válido.")

        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'Corpo da requisição inválido, não é um JSON válido'
            })
        }

    except Exception as e:

        print(f"Erro inesperado: {str(e)}")

        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': f'Erro interno do servidor: {str(e)}'
            })
        }
```

</details>


<details>
<summary>3. Lambda 01 — pré-validação — 4 captura(s)</summary>

**Lab 01 · 011 — lambda prevalidacao overview**

Visão geral de pre-validacao-lambda-gabrielfalcao com API Gateway como gatilho e zero Layers. É a função síncrona de entrada.

Arquivo organizado: `lab-01-011-lambda-prevalidacao-overview.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 013 — lambda prevalidacao configuration**

Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado.

![Lab 01 — 013: Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado.](./assets/screenshots/lab-01/lab-01-013-lambda-prevalidacao-configuration.png)

---

**Lab 01 · 014 — lambda prevalidacao environment**

SQS_QUEUE_URL aponta para a FIFO principal. A URL é configuração de ambiente; o SDK usa as credenciais temporárias da role.

Arquivo organizado: `lab-01-014-lambda-prevalidacao-environment.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 015 — lambda prevalidacao permissions**

Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch.

![Lab 01 — 015: Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch.](./assets/screenshots/lab-01/lab-01-015-lambda-prevalidacao-permissions.png)

</details>


### Ato IV — API Gateway: a porta de entrada REST

Criei a API REST `pedidos-api-gabrielfalcao`, recurso `/pedidos`, método POST, integração Lambda proxy e estágio `dev`. A integração proxy entrega o evento HTTP ao handler, e o retorno com statusCode, headers e body permite construir a resposta HTTP. O timeout de integração na tela era de 29 s; o timeout da Lambda de entrada era 3 s. O estágio foi implantado antes dos testes.

Para reproduzir em uma conta própria, use o endpoint da sua API, não o endpoint do sandbox:

```bash
# Exemplo didático, não é a transcrição integral do comando histórico.
curl -X POST "https://<API_ID>.execute-api.us-east-1.amazonaws.com/dev/pedidos" \
  -H "Content-Type: application/json" \
  -d '{"pedidoId":"exemplo-001","clienteId":"cliente-exemplo","itens":[{"produto":"Caneta","qtd":1}]}'
```

O histórico registrou HTTP 200 e a mensagem “Pedido recebido e enfileirado”. A foto 020 é um registro do JSON, não uma imagem original do PowerShell. Não foi necessário disparar um novo pedido apenas para simular a prova.

<details>
<summary>4. API Gateway — a porta de entrada — 5 captura(s)</summary>

**Lab 01 · 016 — apigateway rest api**

Árvore de recursos da API REST: /pedidos com método POST. A raiz selecionada não tem método; o POST está no recurso filho.

Arquivo organizado: `lab-01-016-apigateway-rest-api.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 017 — apigateway post pedidos**

Diagrama de execução POST /pedidos: cliente, solicitação de método, integração Lambda e resposta proxy. O API Gateway encaminha o corpo e recebe status/headers/body.

Arquivo organizado: `lab-01-017-apigateway-post-pedidos.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 018 — apigateway lambda integration**

Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao.

![Lab 01 — 018: Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao.](./assets/screenshots/lab-01/lab-01-018-apigateway-lambda-integration.png)

---

**Lab 01 · 019 — apigateway stage dev**

Estágio dev com implantação ativa de 03/12 às 12:11 BRT, cache inativo, taxa 10000 e pico 5000 na tela. Não são resultados de teste de carga.

Arquivo organizado: `lab-01-019-apigateway-stage-dev.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 020 — apigateway test response**

Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333. É captura do retorno registrado, não do terminal nem dos headers HTTP.

![Lab 01 — 020: Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333](./assets/screenshots/lab-01/lab-01-020-apigateway-test-response.png)

</details>


### Ato V — EventBridge e o primeiro plot twist

O plano era publicar o pedido validado em um barramento personalizado. No ambiente educacional, durante a tentativa com EventBridge V2 encontramos uma restrição de `schemas:ListDiscoverers`. A função também falhou ao tentar inicializar `boto3.client('eventbridgev2')`: o SDK do runtime utilizado retornou `UnknownServiceError`. Essas são ocorrências diferentes, uma de autorização e outra de identificação do serviço no SDK.

A solução adotada foi o barramento Classic `pedidos-event-bus-gabrielfalcao-classic`, com o cliente `boto3.client('events')`, o ARN correto na política IAM e a variável `EVENT_BUS_NAME`. Não afirmo que toda versão de EventBridge seja incompatível; relato o que ocorreu com o cliente naquele ambiente. O recurso V2 inicialmente criado não foi usado no fluxo final.

O EventBridge desacopla o publicador dos futuros consumidores: o evento descreve um fato, `NovoPedidoValidado`, e as regras adicionadas depois encaminham os eventos compatíveis. Não é a mesma função de uma fila SQS.

<details>
<summary>5. EventBridge Classic — o ponto de encontro — 2 captura(s)</summary>

**Lab 01 · 021 — eventbridge classic bus**

Listagem filtrada do barramento pedidos-event-bus-gabrielfalcao-classic, tipo Classic; descoberta de schemas não iniciada.

Arquivo organizado: `lab-01-021-eventbridge-classic-bus.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 022 — eventbridge bus details**

Detalhes do barramento Classic, criado em 03/12 às 12:27 BRT. A captura retrospectiva já apresenta três regras, adicionadas nos Labs 03/04; não atribuí-las ao Lab 01.

Arquivo organizado: `lab-01-022-eventbridge-bus-details.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato VI — Lambda 02: consumindo e publicando eventos

Função `validacao-pedidos-lambda-gabrielfalcao` (Python 3.12; 128 MB; /tmp 512 MB; timeout 3 s). O event source mapping da FIFO está habilitado, com batch size 1 e sem janela de lote. A Lambda gerencia o polling e a remoção das mensagens em caso de processamento bem-sucedido; a função não precisa chamar DeleteMessage diretamente.

O código carrega o body da mensagem, verifica se itens é uma lista não vazia, adiciona timestamp se ausente e publica com PutEvents. A resposta da API pode conter falhas por entrada; por isso verificamos FailedEntryCount em vez de assumir que uma chamada sem exceção foi um sucesso completo.

```python
response = event_bridge.put_events(
    Entries=[{
        'Source': 'lab.aula1.pedidos.validacao',
        'DetailType': 'NovoPedidoValidado',
        'Detail': json.dumps(pedido_data),
        'EventBusName': EVENT_BUS_NAME
    }]
)
if response.get('FailedEntryCount', 0) > 0:
    raise RuntimeError(f"Falha ao publicar evento: {response}")
```

A ausência de itens é tratada com continue; esse pedido é descartado do fluxo de publicação e o handler não sinaliza falha para a SQS. Erros de JSON e exceções de publicação são relançados para que o processamento falhe. O retorno statusCode 200 ao fim do handler não é uma resposta HTTP ao cliente original, pois essa invocação vem da SQS.

[Abrir arquivo-fonte: src/lab-01/validacao-pedidos-lambda.py](./src/lab-01/validacao-pedidos-lambda.py)

<details>
<summary>Código completo original — validação de pedidos</summary>

```python
import json
import os
import boto3

from datetime import datetime

EVENT_BUS_NAME = os.environ['EVENT_BUS_NAME']

event_bridge = boto3.client('events')


def lambda_handler(event, context):

    print(f"Evento SQS recebido: {event}")

    for record in event['Records']:

        try:

            pedido_data_str = record['body']
            pedido_data = json.loads(pedido_data_str)

            print(f"Processando pedido do SQS: {pedido_data}")

            if (
                not pedido_data.get('itens')
                or not isinstance(pedido_data.get('itens'), list)
                or len(pedido_data.get('itens')) == 0
            ):

                print(
                    f"Erro de validacao: Pedido "
                    f"{pedido_data.get('pedidoId')} "
                    "nao possui itens validos."
                )

                continue

            print(
                f"Pedido {pedido_data.get('pedidoId')} "
                "validado com sucesso."
            )

            if 'timestamp' not in pedido_data:
                pedido_data['timestamp'] = (
                    datetime.utcnow().isoformat() + "Z"
                )

            response = event_bridge.put_events(
                Entries=[
                    {
                        'Source': 'lab.aula1.pedidos.validacao',
                        'DetailType': 'NovoPedidoValidado',
                        'Detail': json.dumps(pedido_data),
                        'EventBusName': EVENT_BUS_NAME
                    }
                ]
            )

            if response.get('FailedEntryCount', 0) > 0:
                raise RuntimeError(
                    f"Falha ao publicar evento: {response}"
                )

            print(f"Evento publicado no EventBridge: {response}")

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            print(
                f"Erro geral ao processar registro "
                f"{record['messageId']}: {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de mensagens SQS concluído'
    }
```

</details>


<details>
<summary>6. Lambda 02 — validação e publicação — 5 captura(s)</summary>

**Lab 01 · 023 — lambda validacao overview**

Visão geral da Lambda 02 com SQS como gatilho e zero Layers. O consumidor não é acionado diretamente pelo cliente HTTP.

Arquivo organizado: `lab-01-023-lambda-validacao-overview.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 025 — lambda validacao configuration**

Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado.

![Lab 01 — 025: Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado.](./assets/screenshots/lab-01/lab-01-025-lambda-validacao-configuration.png)

---

**Lab 01 · 026 — lambda validacao environment**

EVENT_BUS_NAME contém o nome do barramento Classic. A escolha do destino não fica hardcoded no handler.

![Lab 01 — 026: EVENT_BUS_NAME contém o nome do barramento Classic](./assets/screenshots/lab-01/lab-01-026-lambda-validacao-environment.png)

---

**Lab 01 · 027 — lambda validacao permissions**

Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas.

![Lab 01 — 027: Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas.](./assets/screenshots/lab-01/lab-01-027-lambda-validacao-permissions.png)

---

**Lab 01 · 028 — lambda validacao sqs trigger**

Event source mapping habilitado, FIFO principal, batch size 1, sem janela, sem relatório parcial de falhas; polling gerenciado pela Lambda.

Arquivo organizado: `lab-01-028-lambda-validacao-sqs-trigger.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato VII — Troubleshooting e evidências de ponta a ponta

| Problema real | Investigação e solução | Evidência |
|---|---|---|
| Gatilho SQS inicialmente sem ReceiveMessage | Revisar execution role; incluir ReceiveMessage, DeleteMessage e GetQueueAttributes na fila. | Política 005 e gatilho 028 habilitado. |
| Acesso negado a ListDiscoverers | Ambiente restrito; optar pelo fluxo Classic sem descoberta de schemas. | Registro da execução e barramento 021/022. |
| UnknownServiceError: eventbridgev2 | Erro de inicialização Boto3; corrigir nome do cliente para events, destino e política. | Log 033 e publicação 030 posterior. |

O mais interessante desse teste é a rastreabilidade: às 15:13:39 UTC, a Lambda 01 registrou o envio da mensagem com ID `4eb14e69-8193-4c1f-a0fc-cb1cbf36a333`. Às 15:41:49 UTC, após as correções, a Lambda 02 recebeu o mesmo ID e validou `lab001-gabrielfalcao`, publicando o evento `b820b87b-f887-c7b4-c62e-07671932a334`, com FailedEntryCount 0. O intervalo não é latência normal de processamento, pois inclui a sessão de troubleshooting.

| Métrica registrada | Lambda 01 | Lambda 02 (lab001) |
|---|---:|---:|
| Duration | 296,23 ms | 327,12 ms |
| Billed Duration | 784 ms | 821 ms |
| Memória alocada | 128 MB | 128 MB |

O segundo pedido lab002 foi registrado como validado no histórico original com publicação bem-sucedida e EventId `74d93604-e64a-5408-2cd7-fd496497e81f`. A foto 031 não foi enviada: esse resultado tem evidência textual, não a captura individual. A imagem 032 mostra ambas as filas sem mensagens disponíveis/em trânsito no momento da coleta posterior; não permite concluir que todas as mensagens foram processadas exatamente uma vez.

<details>
<summary>7. CloudWatch e testes — o que realmente aconteceu — 4 captura(s)</summary>

**Lab 01 · 029 — cloudwatch prevalidacao success**

Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB.

![Lab 01 — 029: Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB.](./assets/screenshots/lab-01/lab-01-029-cloudwatch-prevalidacao-success.png)

---

**Lab 01 · 030 — cloudwatch validacao pedido 001**

Log de 03/12 às 15:41:49 UTC: mesmo messageId, lab001-gabrielfalcao validado, FailedEntryCount 0, EventId b820b87b-f887-c7b4-c62e-07671932a334; Duration 327,12 ms e Billed 821 ms.

Arquivo organizado: `lab-01-030-cloudwatch-validacao-pedido-001.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 032 — sqs fifo final state**

Na listagem retrospectiva ambas as filas próprias aparecem com zero mensagens disponíveis e em trânsito, deduplicação por conteúdo desabilitada e SSE-SQS. Não prova entrega exatamente uma vez nem redrive. A tela contém recursos de outros alunos.

Arquivo organizado: `lab-01-032-sqs-fifo-final-state.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 01 · 033 — troubleshooting eventbridge unknown service error**

Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2. A correção foi usar o cliente events e o barramento Classic.

![Lab 01 — 033: Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2](./assets/screenshots/lab-01/lab-01-033-troubleshooting-eventbridge-unknown-service-error.png)

</details>


**Resultado do Lab 01:** fluxo de API até EventBridge comprovado para o primeiro pedido e segundo resultado registrado no histórico. A criação e associação de DLQ foi comprovada; o redirecionamento efetivo não foi testado neste laboratório. [Registro dos testes](./tests/lab-01/resultados.md).

<a id="laboratorio-02"></a>

## 📂 Laboratório 02 — Ingestão de arquivos via S3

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

### Ato I — IAM: permissões antes das integrações

A role `lambda-s3-validation-role-gabrielfalcao` recebeu AWSLambdaBasicExecutionRole, SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao e S3ReadSQSProcessDynamoSNSSQSFiFOPermissions-gabrielfalcao. A segunda política dá acesso ao consumo da Standard de entrada, e a terceira aos recursos específicos de leitura, persistência, notificação e envio para a FIFO.

Separar as ações deixa claro quem envia o quê e de onde: o S3 publica a notificação por uma política da própria fila; a Lambda consome pela sua role; depois usa outras ações IAM. Uma autorização não substitui a outra. [Política de consumo](./policies/lab-02/sqs-consume.json) · [Política de integração](./policies/lab-02/s3-dynamo-sns-fifo.json).

<details>
<summary>1. IAM — a identidade da Lambda de arquivos — 2 captura(s)</summary>

**Lab 02 · 001 — iam role s3 validation**

Role da Lambda 03 criada em 03/12 às 16:32 BRT, três políticas: logs, consumo da Standard e integração S3/DynamoDB/SNS/FIFO.

Arquivo organizado: `lab-02-001-iam-role-s3-validation.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 002 — iam trust s3 validation**

Trust policy para lambda.amazonaws.com com sts:AssumeRole. Assim o runtime assume a identidade que autoriza o SDK.

![Lab 02 — 002: Trust policy para lambda.amazonaws.com com sts:AssumeRole](./assets/screenshots/lab-02/lab-02-002-iam-trust-s3-validation.png)

</details>


### Ato II — SQS Standard: receber o aviso sem carregar o arquivo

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

<details>
<summary>2. SQS Standard — fila de ingestão e DLQ — 4 captura(s)</summary>

**Lab 02 · 003 — sqs standard dlq**

DLQ Standard s3-arquivos-json-dlq-gabrielfalcao com SSE-SQS. Isola mensagens com falhas técnicas do processamento de arquivos.

Arquivo organizado: `lab-02-003-sqs-standard-dlq.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 004 — sqs standard main**

Fila principal Standard s3-arquivos-json-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. Recebe notificações de objetos, não o conteúdo inteiro do arquivo.

Arquivo organizado: `lab-02-004-sqs-standard-main.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 005 — sqs standard configuration**

Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB.

![Lab 02 — 005: Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB.](./assets/screenshots/lab-02/lab-02-005-sqs-standard-configuration.png)

---

**Lab 02 · 006 — sqs standard redrive policy**

Redrive policy: fila DLQ de arquivos e máximo de 3 recebimentos. Não foi demonstrada mensagem efetivamente redirecionada.

Arquivo organizado: `lab-02-006-sqs-standard-redrive-policy.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato III — DynamoDB: quem foi processado e quem deu trabalho?

Criei a tabela `controle-arquivos-historico-gabrielfalcao`, chave de partição `nomeArquivo` (String), sem sort key, modo sob demanda. A classe Standard e a chave de propriedade AWS aparecem nas telas. O objetivo é consultar o estado de validação de cada arquivo sem depender de ler todos os logs.

A Lambda usa PutItem com nomeArquivo, timestamp, statusValidacao, bucket e, quando aplicável, detalhesErro. É um registro por nome de arquivo, não um histórico imutável de cada tentativa. O reenvio do mesmo nome pode substituir o estado anterior. PITR, Streams, TTL e proteção contra exclusão não estavam habilitados; não alego backup ou alta disponibilidade além das características do serviço.

<details>
<summary>3. DynamoDB — o diário do arquivo — 3 captura(s)</summary>

**Lab 02 · 007 — dynamodb table overview**

Tabela de histórico ativa, sob demanda, chave nomeArquivo String, sem sort key, PITR desativado; contagem retrospectiva de 3 itens. A listagem lateral contém recursos de terceiros.

Arquivo organizado: `lab-02-007-dynamodb-table-overview.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 008 — dynamodb partition key**

Recorte da chave de partição nomeArquivo (String), sem sort key, estado ativo e 3 itens. PutItem usa o nome do arquivo como identidade, logo pode sobrescrever uma versão anterior.

Arquivo organizado: `lab-02-008-dynamodb-partition-key.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 009 — dynamodb capacity**

DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados. Não é uma estratégia completa de backup.

![Lab 02 — 009: DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados](./assets/screenshots/lab-02/lab-02-009-dynamodb-capacity.png)

</details>


### Ato IV — SNS: quando o arquivo dá ruim, alguém fica sabendo

Criei o tópico Standard `notificacao-erro-arquivos-gabrielfalcao` e confirmei a assinatura por e-mail. A Lambda 03 publica uma notificação quando o arquivo não possui o schema esperado ou quando ocorre erro crítico. Não precisamos abrir o console a cada upload para descobrir se ocorreu problema. O SNS entrega ao assinante, e a SQS continua responsável pela fila de trabalho.

A confirmação da assinatura não prova que o alerta específico foi entregue; o e-mail do teste inválido prova essa entrega. As imagens 010–012 não são incorporadas diretamente por conterem dados pessoais.

<details>
<summary>4. SNS — o mensageiro dos erros — 3 captura(s)</summary>

**Lab 02 · 010 — sns standard topic**

Tópico Standard notificacao-erro-arquivos-gabrielfalcao, máximo de 256 KiB mostrado, uma assinatura de e-mail confirmada; a tela contém e-mail pessoal.

Arquivo organizado: `lab-02-010-sns-standard-topic.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 011 — sns topic subscription**

Listagem da assinatura EMAIL com estado Confirmado. A inscrição precisa ser confirmada antes da entrega; endereço omitido da narrativa.

Arquivo organizado: `lab-02-011-sns-topic-subscription.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 012 — sns subscription confirmed**

Detalhes da mesma assinatura confirmada; vincula o endpoint ao tópico, não prova envio de uma mensagem específica.

Arquivo organizado: `lab-02-012-sns-subscription-confirmed.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato V — Lambda 03: o tradutor de pedidos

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

[Abrir arquivo-fonte: src/lab-02/validacao-s3-arquivos-lambda.py](./src/lab-02/validacao-s3-arquivos-lambda.py)

<details>
<summary>Código completo original — validação de arquivos</summary>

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


<details>
<summary>5. Lambda 03 — a ponte entre os dois laboratórios — 3 captura(s)</summary>

**Lab 02 · 013 — lambda s3 validation overview**

Visão geral da validacao-s3-arquivos-lambda-gabrielfalcao: gatilho SQS, zero Layers. A Lambda recebe o envelope de notificação.

Arquivo organizado: `lab-02-013-lambda-s3-validation-overview.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 022 — lambda s3 environment variables**

Variáveis DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL apontam para os recursos reais; não é necessário embutir credenciais no código.

Arquivo organizado: `lab-02-022-lambda-s3-environment-variables.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 023 — lambda s3 timeout**

128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado. O tempo maior contempla download e chamadas a outros serviços.

![Lab 02 — 023: 128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado](./assets/screenshots/lab-02/lab-02-023-lambda-s3-timeout.png)

</details>


### Ato VI — Event source mapping e permissões de consumo

O gatilho da Standard está habilitado, batch size 1, sem janela de lote e sem relatório de falhas parciais. O polling e a exclusão após sucesso são responsabilidade da integração Lambda/SQS. A função precisa das permissões de consumo, embora não invoque ReceiveMessage manualmente no código.

<details>
<summary>6. IAM e event source mapping — 3 captura(s)</summary>

**Lab 02 · 024 — iam sqs consume policy**

Política SQSReadFromArquivosJsonQueueTrigger permite ReceiveMessage, DeleteMessage e GetQueueAttributes apenas na Standard de arquivos.

Arquivo organizado: `lab-02-024-iam-sqs-consume-policy.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 025 — lambda s3 sqs trigger**

Mapeamento de eventos habilitado na Standard: batch size 1, sem janela de lote, sem relatório parcial de falhas, sem destino de falha próprio da Lambda.

Arquivo organizado: `lab-02-025-lambda-s3-sqs-trigger.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 026 — lambda s3 execution role**

Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada.

![Lab 02 — 026: Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada.](./assets/screenshots/lab-02/lab-02-026-lambda-s3-execution-role.png)

</details>


### Ato VII — S3: o cofre digital e a notificação de upload

Criei o bucket `datalake-arquivos-gabrielfalcao` na região us-east-1, com bloqueio de todo acesso público e SSE-S3. Versionamento estava desabilitado. Configurei a notificação `s3-json-upload-to-sqs-gabrielfalcao` para todos os eventos de criação de objetos (`s3:ObjectCreated:*`), prefixo vazio e sufixo `.json`, com destino na fila Standard. O filtro considera o nome da chave; não valida o conteúdo JSON. Essa responsabilidade continua na Lambda.

Para o S3 publicar na fila, precisamos de uma **resource-based policy na SQS** autorizando o principal s3.amazonaws.com e sqs:SendMessage, com condições aws:SourceAccount e aws:SourceArn. Isso limita a origem ao bucket/conta esperados e reduz o risco de confused deputy. O OwnerAccess permite SQS:* ao principal da conta na fila específica, não a qualquer conta externa. Não é a role da Lambda que autoriza esse primeiro envio.

A foto 030 foi substituída pelo JSON fornecido. A cópia abaixo preserva a estrutura e o escopo; o número da conta foi substituído por 000000000000.

[Abrir arquivo-fonte: policies/lab-02/sqs-resource-based-policy.json](./policies/lab-02/sqs-resource-based-policy.json)

<details>
<summary>Política SQS — versão documental sanitizada</summary>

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


<details>
<summary>7. S3 — armazenamento, segurança e integração — 8 captura(s)</summary>

**Lab 02 · 027 — s3 bucket properties**

Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados.

![Lab 02 — 027: Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados.](./assets/screenshots/lab-02/lab-02-027-s3-bucket-properties.png)

---

**Lab 02 · 028 — s3 encryption**

Criptografia padrão SSE-S3. A tela também mostra bucket key habilitada (relevante para SSE-KMS), mas não se deve confundir com uso de KMS; SSE-C aparece bloqueado.

![Lab 02 — 028: Criptografia padrão SSE-S3](./assets/screenshots/lab-02/lab-02-028-s3-encryption.png)

---

**Lab 02 · 029 — s3 public access block**

Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas. O acesso da função continua condicionado às permissões IAM.

![Lab 02 — 029: Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas](./assets/screenshots/lab-02/lab-02-029-s3-public-access-block.png)

---

**Lab 02 · 031 — s3 event notification**

Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos.

![Lab 02 — 031: Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos.](./assets/screenshots/lab-02/lab-02-031-s3-event-notification.png)

---

**Lab 02 · 032-v1 — s3 notification json filter**

Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json. Filtra a chave, não o conteúdo do objeto.

![Lab 02 — 032-v1: Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json](./assets/screenshots/lab-02/lab-02-032-v1-s3-notification-json-filter.png)

---

**Lab 02 · 032-v2 — s3 notification json filter**

Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart.

![Lab 02 — 032-v2: Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart.](./assets/screenshots/lab-02/lab-02-032-v2-s3-notification-json-filter.png)

---

**Lab 02 · 032-v3 — s3 notification json filter**

Terceira parte: destino Fila do SQS, ARN da Standard específica. A política baseada em recurso permite que o S3 publique ali.

Arquivo organizado: `lab-02-032-v3-s3-notification-json-filter.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 033 — iam s3 dynamo sns fifo policy**

Política S3ReadSQSProcessDynamoSNSSQSFiFOPermissions: s3:GetObject no bucket/*, dynamodb:PutItem na tabela, sns:Publish no tópico e sqs:SendMessage na FIFO compartilhada.

Arquivo organizado: `lab-02-033-iam-s3-dynamo-sns-fifo-policy.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

</details>


### Ato VIII — Teste 01: arquivo de schema válido

O primeiro teste utilizou [arquivo_com_pedidos.json](./tests/lab-02/arquivo_com_pedidos.json), contendo os pedidos S3P001-gabrielfalcao e S3P002-gabrielfalcao com os campos esperados e um terceiro propositalmente incompleto. A intenção foi verificar a separação entre schema do arquivo e validação individual dos pedidos.

O log mostra que a Lambda recebeu o evento de teste do S3 às 19:52:44 UTC e o ignorou corretamente. Às 19:57:40 UTC do dia 03/12, recebeu a notificação do arquivo real. A tabela registrou ARQUIVO_VALIDADO às 19:57:40.771389Z, conforme histórico do teste e captura retrospectiva. Os dois primeiros pedidos deveriam seguir o fluxo FIFO/validação; o incompleto deveria ser descartado. Entretanto as capturas 036 e 037 terminam antes das linhas de envio, e os logs individuais 039 e 040 ficaram indisponíveis. Não há confirmação visual individual de publicação dos dois eventos, nem seus IDs. Um arquivo válido não prova por si só que cada pedido chegou ao destino.

<details>
<summary>8. Teste do arquivo válido — 5 captura(s)</summary>

**Lab 02 · 034 — test valid json**

Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto. O schema do arquivo e a validade de cada pedido são verificações diferentes.

![Lab 02 — 034: Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto](./assets/screenshots/lab-02/lab-02-034-test-valid-json.png)

---

**Lab 02 · 035 — s3 uploaded test files**

Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12. O arquivo do Lab 03 foi enviado em 04/12. Classe Standard.

![Lab 02 — 035: Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12](./assets/screenshots/lab-02/lab-02-035-s3-uploaded-test-files.png)

---

**Lab 02 · 036 — cloudwatch s3 valid schema**

Log de 03/12: s3:TestEvent recebido e ignorado às 19:52:44 UTC; nova execução às 19:57:40 UTC inicia processamento de arquivo_com_pedidos.json. A captura não chega à linha de sucesso do schema.

Arquivo organizado: `lab-02-036-cloudwatch-s3-valid-schema.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 037 — cloudwatch s3 fifo orders**

Outro recorte do mesmo stream, mostrando o evento de teste e o início do processamento do arquivo. Não mostra as linhas de envio dos pedidos nem descarte do inválido; nome planejado não é prova do resultado.

Arquivo organizado: `lab-02-037-cloudwatch-s3-fifo-orders.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 038 — dynamodb valid file**

Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO. Também há registro inválido e arquivo posterior do Lab 03.

![Lab 02 — 038: Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO](./assets/screenshots/lab-02/lab-02-038-dynamodb-valid-file.png)

</details>


### Ato IX — Teste 02: arquivo de schema inválido

O segundo arquivo [arquivo_schema_invalido.json](./tests/lab-02/arquivo_schema_invalido.json) continha:

```json
{
  "alguma_outra_chave": "sem_lista_pedidos"
}
```

Ele é um JSON válido, mas não atende ao contrato da aplicação. Às 19:59:55 UTC, o histórico registrou ERRO_VALIDACAO_ARQUIVO, com detalhe: “Schema do arquivo inválido. Esperada chave 'lista_pedidos' contendo uma lista.” Às 16:59 BRT, chegou o e-mail correspondente do SNS. Essa foi a comprovação do caminho de erro de negócio; não é prova de falha técnica com retentativas e DLQ.

A foto 046, coletada em 05/12, contém três registros, incluindo o arquivo adicional do Lab 03. O terceiro registro mostra que o histórico permaneceu sendo reutilizado, não um terceiro teste do Lab 02. As fotos 042 e 043 dos logs não foram recuperadas; a tabela e o e-mail sustentam o resultado. A foto 047 de estado final das filas não foi obtida porque as filas já não apareciam no console na coleta; não é possível determinar a causa da indisponibilidade.

<details>
<summary>9. Teste do arquivo inválido — 4 captura(s)</summary>

**Lab 02 · 041 — test invalid json**

JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos. Falha de schema, não de sintaxe JSON.

![Lab 02 — 041: JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos](./assets/screenshots/lab-02/lab-02-041-test-invalid-json.png)

---

**Lab 02 · 044 — dynamodb invalid file**

Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe. O histórico textual do teste e e-mail complementam.

![Lab 02 — 044: Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe](./assets/screenshots/lab-02/lab-02-044-dynamodb-invalid-file.png)

---

**Lab 02 · 045 — sns email received**

Notificação recebida às 16:59 de 03/12: erro de validação para arquivo_schema_invalido.json, ERRO_VALIDACAO_ARQUIVO e mensagem de ausência da lista esperada. O original contém endereço e link de cancelamento, por isso não é exibido.

Arquivo organizado: `lab-02-045-sns-email-received.png`. Imagem original preservada; exibição direta omitida para revisão de identificadores, dados de terceiros ou metadados.

---

**Lab 02 · 046 — dynamodb final results**

Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03. É retrospectiva, não uma captura de apenas dois itens.

![Lab 02 — 046: Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03](./assets/screenshots/lab-02/lab-02-046-dynamodb-final-results.png)

</details>


**Resultado do Lab 02:** ingestão S3, registro de arquivo válido e tratamento de schema inválido com e-mail confirmados. A publicação individual dos pedidos do arquivo não foi recuperada como evidência independente; DLQ associada, sem teste de redirecionamento comprovado. [Registro dos testes](./tests/lab-02/resultados.md).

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

<a id="laboratorios-03-e-04"></a>

## 🔜 Laboratórios 03 e 04 — documentação incremental

As duas seções abaixo são reservadas para as próximas capturas. Os testes de processamento, alteração e cancelamento foram registrados na execução de 04/12/2026; a documentação detalhada, os códigos e as capturas correspondentes serão incorporados após coleta. Não use esta seção como roteiro de deploy completo.

### Laboratório 03 — Processamento central de pedidos

- Regra de evento NovoPedidoValidado → SQS Standard de pedidos pendentes → Lambda 04 → DynamoDB pedidos.
- Integração reutiliza os canais API e S3. Históricos de testes indicam registros de ambas as origens com PEDIDO_PROCESSADO.
- Diretórios reservados: `assets/screenshots/lab-03/`, `assets/architectures/lab-03/`, `src/lab-03/`, `policies/lab-03/` e `tests/lab-03/`.

### Laboratório 04 — Alteração, cancelamento e resiliência

- Eventos CancelarPedido e AlterarPedido no barramento compartilhado, regras e filas separadas, Lambdas 05/06 e UpdateItem na tabela de pedidos.
- Histórico de execução registra CANCELADO e ALTERADO em pedidos diferentes e recuperação da Lambda 04.
- O pedido da falha intencional também foi processado após restaurar o código; não há comprovação de chegada à DLQ. Não esconderemos esse detalhe.
- Diretórios equivalentes lab-04 já reservados.

<a id="resultados-e-limites"></a>

## 📊 Resultados, limites e melhorias

| Resultado | Evidência disponível | Limite |
|---|---|---|
| API → SQS FIFO | Capturas 020/029 | JSON de resposta e ID, não imagem original do terminal |
| FIFO → Lambda 02 → EventBridge | Captura 030 | Primeiro pedido confirmado; segundo registrado em texto |
| Isolamento de falhas | Configurações 010 (Lab 01) e 006 (Lab 02) | DLQ configurada, não teste comprovado |
| S3 → Lambda 03 | Capturas 031/032/036/037 | Início do processamento; linhas de envio não visíveis |
| Arquivo válido → DynamoDB | Capturas 038/046 | Status do arquivo não garante sucesso de cada pedido |
| Arquivo inválido → DynamoDB/SNS | Capturas 044/045 e histórico | Logs específicos 042/043 indisponíveis |
| Estado final das filas de arquivos | Não recuperado | Não afirmar contagem final |

### Próximas melhorias — ideias, não entregas realizadas

- **Idempotência:** usar chave de negócio estável e escrita condicional/registro de processamento para controlar reentregas; UUID aleatório e Request ID não deduplicam novas tentativas de negócio.
- **Falhas parciais:** analisar retorno de cada envio FIFO e distinguir sucesso de schema, sucesso de transformação e entrega; relançar ou persistir falhas por pedido, usar partial batch response quando apropriado (considerando ordenação FIFO).
- **Validação de contrato:** rejeitar corpo HTTP que não seja objeto, tipos inesperados, IDs vazios e itens malformados; definir destino para mensagens inválidas sem confundir erro de negócio com falha técnica.
- **Observabilidade:** logs estruturados com correlation ID sem gravar corpo/headers/receipt handles completos, métricas de erros, idade da mensagem, DLQ e alarmes; tracing a avaliar.
- **Segurança:** não retornar detalhes internos de exceção em HTTP 500; revisar autorização da API, escopos de IAM, retenção de logs e dados expostos.
- **Confiabilidade:** dimensionar visibility timeout e retenção da DLQ, avaliar redrive de forma controlada; usar timestamps UTC conscientes de fuso, versionamento e PITR conforme requisitos.
- **Entrega de software:** IaC (SAM/CloudFormation/CDK a avaliar), testes automatizados com mocks/stubs e integração, CI/CD. O repositório atual registra implementação manual; não promete provisionamento reproduzível nem deploy automático.

### Conexão com a preparação AWS Developer Associate

Este exercício ajuda a entender desenvolvimento com SDK, invocação Lambda, integração proxy, processamento de eventos, SQS, deduplicação, políticas IAM, DynamoDB, SNS, monitoramento e investigação de falhas. Não é uma cobertura integral do exame nem uma alegação de aprovação. A melhor parte de aprender é conseguir explicar por que a arquitetura funciona — e reconhecer o que ainda não se sabe.

<a id="organizacao-e-creditos"></a>

## 📁 Organização e créditos

```text
assets/
  architectures/overview/       # referência da arquitetura geral
  architectures/lab-01..04/    # diagramas específicos por etapa
  screenshots/lab-01..04/      # evidências com identificador estável
src/lab-01..04/                # funções Python
policies/lab-01..04/           # políticas de referência sanitizadas
tests/lab-01..04/              # payloads e resultados registrados
docs/                          # roteiros, inventário e arquitetura
```

- [Inventário de evidências e lacunas](./docs/inventario-evidencias-labs-01-02.md)
- [Roteiro atualizado Lab 01](./docs/roteiro-capturas-lab-01.md) · [Roteiro atualizado Lab 02](./docs/roteiro-capturas-lab-02.md)
- [Políticas e instruções de sanitização](./policies/README.md)
- [Plano mestre de documentação](./Oque_Iremos_Fazer_Para_Documentar.md)
- [Documentação complementar](./docs/README.md)

Projeto desenvolvido por Gabriel Falcão durante a Semana do Desenvolvedor da Escola da Nuvem. Agradeço à equipe e professores da escola pelo ambiente de aprendizado e pelos exercícios. Códigos são as versões registradas pelo aluno; não são apresentados como software de produção. O material didático e os diagramas fornecidos pela escola não são de autoria do aluno; a publicação e a reutilização de materiais de terceiros dependem das permissões aplicáveis. Esta documentação é um relato técnico próprio, com analogias e explicações elaboradas a partir do trabalho realizado.

Se você chegou até aqui, obrigado por acompanhar o diário de bordo! Se encontrar um erro técnico ou uma melhoria possível, a sugestão é bem-vinda. A nuvem tem bastante espaço — inclusive para aprender com os erros. ☁️

**Versão documental 0.3 · 05/12/2026 — Labs 01 e 02.** A próxima atualização completará os Labs 03 e 04, as evidências restantes e a revisão de privacidade.
