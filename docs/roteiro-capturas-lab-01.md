# Roteiro de capturas — Laboratório 01

Destino: `assets/screenshots/lab-01/`.

Capturas retrospectivas, sem alterar recursos. Antes de versionar, ocultar identificadores da conta, endpoints ativos, e-mails, links de cancelamento, credenciais e dados de terceiros. Publicar código e imagens de terceiros somente com autorização. Se uma evidência não estiver disponível, registrar a limitação. Não renomear as capturas; usar sufixo -a, -b se precisar dividir uma tela.

## IAM — pré-validação

- [ ] `001-iam-role-prevalidacao.png` — Permissões da role de pré-validação
- [ ] `002-iam-policy-sqs-send-message.png` — Política em linha, JSON
- [ ] `003-iam-trust-lambda-prevalidacao.png` — Relações de confiança

## IAM — validação de pedidos

- [ ] `004-iam-role-validacao-pedidos.png` — Permissões da role de validação
- [ ] `005-iam-policy-sqs-eventbridge.png` — Política em linha, JSON
- [ ] `006-iam-trust-lambda-validacao.png` — Relações de confiança

## SQS FIFO

- [ ] `007-sqs-fifo-dlq.png` — Detalhes da DLQ
- [ ] `008-sqs-fifo-main-queue.png` — Detalhes da fila principal
- [ ] `009-sqs-fifo-configuration.png` — Configuração da fila principal
- [ ] `010-sqs-fifo-redrive-policy.png` — Dead-letter queue e máximo de recebimentos

## Lambda 01

- [ ] `011-lambda-prevalidacao-overview.png` — Visão geral
- [ ] `012-lambda-prevalidacao-code.png` — Código
- [ ] `013-lambda-prevalidacao-configuration.png` — Configuração geral e runtime
- [ ] `014-lambda-prevalidacao-environment.png` — Variáveis de ambiente
- [ ] `015-lambda-prevalidacao-permissions.png` — Permissões e role

## API Gateway

- [ ] `016-apigateway-rest-api.png` — Recursos da API REST
- [ ] `017-apigateway-post-pedidos.png` — Método POST /pedidos
- [ ] `018-apigateway-lambda-integration.png` — Solicitação de integração
- [ ] `019-apigateway-stage-dev.png` — Estágio dev, ocultar endpoint
- [ ] `020-apigateway-test-response.png` — Resposta HTTP existente

## EventBridge Classic

- [ ] `021-eventbridge-classic-bus.png` — Barramento Classic, somente recurso próprio
- [ ] `022-eventbridge-bus-details.png` — Detalhes do barramento

## Lambda 02

- [ ] `023-lambda-validacao-overview.png` — Visão geral
- [ ] `024-lambda-validacao-code.png` — Código e PutEvents
- [ ] `025-lambda-validacao-configuration.png` — Configuração geral
- [ ] `026-lambda-validacao-environment.png` — Variáveis de ambiente
- [ ] `027-lambda-validacao-permissions.png` — Permissões
- [ ] `028-lambda-validacao-sqs-trigger.png` — Gatilho SQS

## CloudWatch e SQS

- [ ] `029-cloudwatch-prevalidacao-success.png` — Logs da Lambda 01
- [ ] `030-cloudwatch-validacao-pedido-001.png` — Logs do pedido lab001
- [ ] `031-cloudwatch-validacao-pedido-002.png` — Logs do pedido lab002
- [ ] `032-sqs-fifo-final-state.png` — Estado da fila principal e DLQ próprias
