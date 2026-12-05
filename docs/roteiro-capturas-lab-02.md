# Roteiro de capturas — Laboratório 02

Atualizado em 05/12/2026 após o push. Pasta definitiva: `assets/screenshots/lab-02/`. Os nomes incluem lab-02. Capturas retrospectivas, sem modificar recursos.

## 1. IAM — a identidade da Lambda de arquivos

- [x] `lab-02-001-iam-role-s3-validation.png` — Role da Lambda 03 criada em 03/12 às 16:32 BRT, três políticas: logs, consumo da Standard e integração S3/DynamoDB/SNS/FIFO.
- [x] `lab-02-002-iam-trust-s3-validation.png` — Trust policy para lambda.amazonaws.com com sts:AssumeRole. Assim o runtime assume a identidade que autoriza o SDK.

## 2. SQS Standard — fila de ingestão e DLQ

- [x] `lab-02-003-sqs-standard-dlq.png` — DLQ Standard s3-arquivos-json-dlq-gabrielfalcao com SSE-SQS. Isola mensagens com falhas técnicas do processamento de arquivos.
- [x] `lab-02-004-sqs-standard-main.png` — Fila principal Standard s3-arquivos-json-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. Recebe notificações de objetos, não o conteúdo inteiro do arquivo.
- [x] `lab-02-005-sqs-standard-configuration.png` — Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB.
- [x] `lab-02-006-sqs-standard-redrive-policy.png` — Redrive policy: fila DLQ de arquivos e máximo de 3 recebimentos. Não foi demonstrada mensagem efetivamente redirecionada.

## 3. DynamoDB — o diário do arquivo

- [x] `lab-02-007-dynamodb-table-overview.png` — Tabela de histórico ativa, sob demanda, chave nomeArquivo String, sem sort key, PITR desativado; contagem retrospectiva de 3 itens. A listagem lateral contém recursos de terceiros.
- [x] `lab-02-008-dynamodb-partition-key.png` — Recorte da chave de partição nomeArquivo (String), sem sort key, estado ativo e 3 itens. PutItem usa o nome do arquivo como identidade, logo pode sobrescrever uma versão anterior.
- [x] `lab-02-009-dynamodb-capacity.png` — DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados. Não é uma estratégia completa de backup.

## 4. SNS — o mensageiro dos erros

- [x] `lab-02-010-sns-standard-topic.png` — Tópico Standard notificacao-erro-arquivos-gabrielfalcao, máximo de 256 KiB mostrado, uma assinatura de e-mail confirmada; a tela contém e-mail pessoal.
- [x] `lab-02-011-sns-topic-subscription.png` — Listagem da assinatura EMAIL com estado Confirmado. A inscrição precisa ser confirmada antes da entrega; endereço omitido da narrativa.
- [x] `lab-02-012-sns-subscription-confirmed.png` — Detalhes da mesma assinatura confirmada; vincula o endpoint ao tópico, não prova envio de uma mensagem específica.

## 5. Lambda 03 — a ponte entre os dois laboratórios

- [x] `lab-02-013-lambda-s3-validation-overview.png` — Visão geral da validacao-s3-arquivos-lambda-gabrielfalcao: gatilho SQS, zero Layers. A Lambda recebe o envelope de notificação.
- [x] `lab-02-022-lambda-s3-environment-variables.png` — Variáveis DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL apontam para os recursos reais; não é necessário embutir credenciais no código.
- [x] `lab-02-023-lambda-s3-timeout.png` — 128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado. O tempo maior contempla download e chamadas a outros serviços.

## 6. IAM e event source mapping

- [x] `lab-02-024-iam-sqs-consume-policy.png` — Política SQSReadFromArquivosJsonQueueTrigger permite ReceiveMessage, DeleteMessage e GetQueueAttributes apenas na Standard de arquivos.
- [x] `lab-02-025-lambda-s3-sqs-trigger.png` — Mapeamento de eventos habilitado na Standard: batch size 1, sem janela de lote, sem relatório parcial de falhas, sem destino de falha próprio da Lambda.
- [x] `lab-02-026-lambda-s3-execution-role.png` — Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada.

## 7. S3 — armazenamento, segurança e integração

- [x] `lab-02-027-s3-bucket-properties.png` — Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados.
- [x] `lab-02-028-s3-encryption.png` — Criptografia padrão SSE-S3. A tela também mostra bucket key habilitada (relevante para SSE-KMS), mas não se deve confundir com uso de KMS; SSE-C aparece bloqueado.
- [x] `lab-02-029-s3-public-access-block.png` — Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas. O acesso da função continua condicionado às permissões IAM.
- [x] `lab-02-031-s3-event-notification.png` — Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos.
- [x] `lab-02-032-v1-s3-notification-json-filter.png` — Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json. Filtra a chave, não o conteúdo do objeto.
- [x] `lab-02-032-v2-s3-notification-json-filter.png` — Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart.
- [x] `lab-02-032-v3-s3-notification-json-filter.png` — Terceira parte: destino Fila do SQS, ARN da Standard específica. A política baseada em recurso permite que o S3 publique ali.
- [x] `lab-02-033-iam-s3-dynamo-sns-fifo-policy.png` — Política S3ReadSQSProcessDynamoSNSSQSFiFOPermissions: s3:GetObject no bucket/*, dynamodb:PutItem na tabela, sns:Publish no tópico e sqs:SendMessage na FIFO compartilhada.

## 8. Teste do arquivo válido

- [x] `lab-02-034-test-valid-json.png` — Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto. O schema do arquivo e a validade de cada pedido são verificações diferentes.
- [x] `lab-02-035-s3-uploaded-test-files.png` — Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12. O arquivo do Lab 03 foi enviado em 04/12. Classe Standard.
- [x] `lab-02-036-cloudwatch-s3-valid-schema.png` — Log de 03/12: s3:TestEvent recebido e ignorado às 19:52:44 UTC; nova execução às 19:57:40 UTC inicia processamento de arquivo_com_pedidos.json. A captura não chega à linha de sucesso do schema.
- [x] `lab-02-037-cloudwatch-s3-fifo-orders.png` — Outro recorte do mesmo stream, mostrando o evento de teste e o início do processamento do arquivo. Não mostra as linhas de envio dos pedidos nem descarte do inválido; nome planejado não é prova do resultado.
- [x] `lab-02-038-dynamodb-valid-file.png` — Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO. Também há registro inválido e arquivo posterior do Lab 03.

## 9. Teste do arquivo inválido

- [x] `lab-02-041-test-invalid-json.png` — JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos. Falha de schema, não de sintaxe JSON.
- [x] `lab-02-044-dynamodb-invalid-file.png` — Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe. O histórico textual do teste e e-mail complementam.
- [x] `lab-02-045-sns-email-received.png` — Notificação recebida às 16:59 de 03/12: erro de validação para arquivo_schema_invalido.json, ERRO_VALIDACAO_ARQUIVO e mensagem de ausência da lista esperada. O original contém endereço e link de cancelamento, por isso não é exibido.
- [x] `lab-02-046-dynamodb-final-results.png` — Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03. É retrospectiva, não uma captura de apenas dois itens.

## Substituições e lacunas

- [x] 014: Código integral Lambda 03
- [x] 015: Código integral Lambda 03
- [x] 016: Código integral Lambda 03
- [x] 017: Código integral Lambda 03
- [x] 018: Código integral Lambda 03
- [x] 019: Código integral Lambda 03
- [x] 020: Código integral Lambda 03
- [x] 021: Código integral Lambda 03
- [x] 030: JSON da resource-based policy fornecido em texto e sanitizado
- [ ] 039: Log individual S3P001 indisponível
- [ ] 040: Log individual S3P002 indisponível
- [ ] 042: Log de schema inválido indisponível; tabela e e-mail disponíveis
- [ ] 043: Log Publish indisponível; e-mail entregue disponível
- [ ] 047: Estado final das filas indisponível na coleta

Revisão de privacidade dos originais pendente. Consulte [inventário](./inventario-evidencias-labs-01-02.md).
