# Revisão integrada — quatro laboratórios, uma arquitetura

[← Página inicial](../README.md) · [Lab 01](../labs/lab-01/README.md) · [Lab 02](../labs/lab-02/README.md) · [Lab 03](../labs/lab-03/README.md) · [Lab 04](../labs/lab-04/README.md)

Versão documental 0.5 — 06/12/2026. Esta revisão organiza os contratos e dependências efetivamente registrados; não é um novo deploy nem uma avaliação de produção.

## Visão geral da arquitetura implementada

[![Arquitetura integrada dos quatro laboratórios](../assets/architectures/overview/banner-aws-order-pipeline-v2.png)](../assets/architectures/overview/banner-aws-order-pipeline-v2.png)

*Representação consolidada dos fluxos documentados. Clique para ampliar; as conexões secundárias estão simplificadas.*

## Contratos entre os capítulos

| De | Para | Contrato |
|---|---|---|
| API Gateway | Lambda 01 | Evento proxy HTTP, body JSON |
| Lambda 01 | FIFO compartilhada | pedidoId, clienteId, itens |
| S3 | SQS Standard de arquivos | Notificação ObjectCreated com bucket e key |
| Lambda 03 | FIFO compartilhada | Mesmo contrato, com origem S3_FILE e nomeArquivoOriginal |
| Lambda 02 | EventBridge | source lab.aula1.pedidos.validacao, detail-type NovoPedidoValidado, detail com pedido |
| EventBridge | SQS pendentes | Envelope do evento correspondente |
| Lambda 04 | DynamoDB pedidos | PutItem, pedidoId String, status PEDIDO_PROCESSADO |
| Console EventBridge | Regras de operações | source lab.aula4.operacoes, CancelarPedido ou AlterarPedido |
| Regras de operações | SQS respectivas | Evento correspondente completo |
| Lambdas 05/06 | DynamoDB pedidos | UpdateItem condicional, status CANCELADO/ALTERADO |

## Inventário funcional

| Componente | Quantidade registrada | Observação |
|---|---:|---|
| API REST | 1 | POST /pedidos; estágio dev |
| Lambdas | 6 | Python 3.12 |
| SQS | 10 | 5 filas de trabalho e 5 DLQs; FIFO de pedidos e quatro Standard |
| Barramento em uso | 1 | Classic; o recurso V2 inicial não integrou o fluxo final |
| Regras | 3 | Criação/processamento, alteração, cancelamento |
| S3 | 1 | Bucket de arquivos |
| DynamoDB | 2 | Histórico de arquivos e pedidos |
| SNS | 1 | Tópico Standard, assinatura de e-mail confirmada |
| Roles de execução Lambda | 5 | Duas Lab 01, uma Lab 02, uma Lab 03 e uma compartilhada Lab 04 |
| Roles de destino EventBridge | 3 | Existência registrada, políticas internas não recuperadas |

## Evidências e cobertura

| Lab | Capturas recebidas | Exibidas | Arquiteturas de referência | Código Python |
|---|---:|---:|---:|---:|
| 01 | 30 | 29 | 1 (geral) | 2 |
| 02 | 35 | 30 | 1 | 1 |
| 03 | 23 | 22 | 1 | 1 |
| 04 | 32 | 32 | 1 | 2 |
| Total | 120 | 113 | 4 | 6 |

As capturas incluem extras e versões de uma mesma etapa. Sete originais não são exibidos por privacidade. As lacunas estão nos inventários: [01/02](inventario-evidencias-labs-01-02.md), [03](inventario-evidencias-lab-03.md), [04](inventario-evidencias-lab-04.md).

## Resultados e limites

O Lab 01 comprova publicação do primeiro pedido; o Lab 02 comprova processamento do arquivo e alerta de schema inválido, sem comprovação visual dos envios individuais dos dois pedidos iniciais. O Lab 03 tem resultados históricos de pedidos API/S3 persistidos. O Lab 04 registra alteração, cancelamento e recuperação da Lambda 04. As DLQs estão configuradas, mas a chegada de mensagem de teste não foi comprovada. Não houve benchmark, teste automatizado ou deploy nesta revisão documental.

## Estado documental

Os quatro capítulos estão detalhados. A versão 1.0 permanece reservada para revisão final de publicação, privacidade dos originais e histórico Git, autorização dos diagramas didáticos e eventuais correções. Não é necessário recriar recursos ou inventar capturas ausentes.
