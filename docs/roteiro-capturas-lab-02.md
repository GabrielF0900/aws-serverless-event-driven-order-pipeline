# Roteiro de capturas — Laboratório 02

Destino: `assets/screenshots/lab-02/`.

Capturas retrospectivas, sem alterar recursos. Antes de versionar, ocultar identificadores da conta, endpoints ativos, e-mails, links de cancelamento, credenciais e dados de terceiros. Publicar código e imagens de terceiros somente com autorização. Se uma evidência não estiver disponível, registrar a limitação. Não renomear as capturas; usar sufixo -a, -b se precisar dividir uma tela.

## IAM — validação S3

- [ ] `001-iam-role-s3-validation.png` — Permissões atuais, três políticas
- [ ] `002-iam-trust-s3-validation.png` — Relações de confiança

## SQS Standard

- [ ] `003-sqs-standard-dlq.png` — Detalhes da DLQ
- [ ] `004-sqs-standard-main.png` — Detalhes da fila principal
- [ ] `005-sqs-standard-configuration.png` — Configuração e visibility timeout
- [ ] `006-sqs-standard-redrive-policy.png` — Associação da DLQ

## DynamoDB

- [ ] `007-dynamodb-table-overview.png` — Visão geral
- [ ] `008-dynamodb-partition-key.png` — Chave nomeArquivo, String
- [ ] `009-dynamodb-capacity.png` — Modo de capacidade

## SNS

- [ ] `010-sns-standard-topic.png` — Detalhes do tópico
- [ ] `011-sns-topic-subscription.png` — Assinaturas
- [ ] `012-sns-subscription-confirmed.png` — Detalhes da assinatura confirmada, ocultar e-mail

## Lambda 03

- [ ] `013-lambda-s3-validation-overview.png` — Visão geral
- [ ] `014-lambda-s3-code-environment.png` — Código, inicialização SDK
- [ ] `015-lambda-s3-code-file-download.png` — Código, leitura do evento e S3
- [ ] `016-lambda-s3-code-schema-validation.png` — Código, validação
- [ ] `017-lambda-s3-code-transformation.png` — Código, normalização
- [ ] `018-lambda-s3-code-fifo-send.png` — Código, envio FIFO
- [ ] `019-lambda-s3-code-dynamodb.png` — Código, PutItem
- [ ] `020-lambda-s3-code-sns.png` — Código, Publish
- [ ] `021-lambda-s3-code-exception.png` — Código, exceções
- [ ] `022-lambda-s3-environment-variables.png` — Variáveis de ambiente
- [ ] `023-lambda-s3-timeout.png` — Configuração geral, timeout

## IAM e gatilho

- [ ] `024-iam-sqs-consume-policy.png` — Role Lambda 03, política SQSRead
- [ ] `025-lambda-s3-sqs-trigger.png` — Lambda 03, gatilhos
- [ ] `026-lambda-s3-execution-role.png` — Lambda 03, permissões

## S3 e integrações

- [ ] `027-s3-bucket-properties.png` — Bucket, propriedades
- [ ] `028-s3-encryption.png` — Propriedades, criptografia
- [ ] `029-s3-public-access-block.png` — Permissões, bloqueio público
- [ ] `030-sqs-resource-based-policy.png` — Fila Standard, política de acesso
- [ ] `031-s3-event-notification.png` — Bucket, notificações
- [ ] `032-s3-notification-json-filter.png` — Notificação, filtro e destino (não salvar alterações)
- [ ] `033-iam-s3-dynamo-sns-fifo-policy.png` — IAM, política adicional

## Teste válido

- [ ] `034-test-valid-json.png` — Editor local, JSON válido
- [ ] `035-s3-uploaded-test-files.png` — Bucket, objetos
- [ ] `036-cloudwatch-s3-valid-schema.png` — Lambda 03, schema válido
- [ ] `037-cloudwatch-s3-fifo-orders.png` — Lambda 03, envio e descarte
- [ ] `038-dynamodb-valid-file.png` — Explorar itens, registro válido
- [ ] `039-cloudwatch-fifo-s3-order-001.png` — Lambda 02, pedido S3P001
- [ ] `040-cloudwatch-fifo-s3-order-002.png` — Lambda 02, pedido S3P002

## Teste inválido

- [ ] `041-test-invalid-json.png` — Editor local, JSON inválido
- [ ] `042-cloudwatch-invalid-schema.png` — Lambda 03, erro de schema
- [ ] `043-cloudwatch-sns-publish.png` — Lambda 03, publicação SNS
- [ ] `044-dynamodb-invalid-file.png` — Explorar itens, registro inválido
- [ ] `045-sns-email-received.png` — E-mail de erro, ocultar dados privados
- [ ] `046-dynamodb-final-results.png` — Explorar itens, dois registros
- [ ] `047-sqs-standard-final-state.png` — Estado da fila principal e DLQ próprias
