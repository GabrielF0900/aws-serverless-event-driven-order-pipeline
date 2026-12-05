# Inventário de evidências — Laboratório 03

Coleta de 05/12/2026; implementação de 04/12/2026. Foram planejadas 30 fotografias. O push contém 23 capturas numeradas e um diagrama de referência. Todas foram abertas e revisadas visualmente. A figura 009 fica sem exibição direta por conter nomes de outros alunos; os originais permanecem no Git. A ausência de 019 é compensada pela 018.

| Nº | Arquivo recebido | Estado | O que comprova / limite |
|---|---|---|---|
| 001 | `lab-03-001-iam-role-processa-pedidos.png` | Revisada; exibida | Criada em 04/12 às 12h44 (UTC-3); duas políticas associadas: AWSLambdaBasicExecutionRole e SQSReadDynamoWritePedidosDB-gabrielfalcao. |
| 002 | `lab-03-002-iam-trust-processa-pedidos.png` | Revisada; exibida | O principal lambda.amazonaws.com pode executar sts:AssumeRole. Isso autoriza a adoção da identidade, não as operações SQS ou DynamoDB. |
| 003 | `lab-03-003-iam-policy-sqs-dynamodb.png` | Revisada; exibida | Dois statements permitem consumir a fila de pendentes e operar na tabela de pedidos específica. A captura mostra as seis ações do JSON. |
| 004 | `lab-03-004-sqs-pendentes-dlq.png` | Revisada; exibida | Nome pedidos-pendentes-dlq-gabrielfalcao, tipo Padrão e criptografia SSE-SQS. A captura não expõe o timeout da DLQ. |
| 005 | `lab-03-005-sqs-pendentes-main.png` | Revisada; exibida | Fila pedidos-pendentes-queue-gabrielfalcao, SSE-SQS e indicação de DLQ habilitada. |
| 006 | `lab-03-006-sqs-pendentes-configuration.png` | Revisada; exibida | Visibilidade de 70 s, retenção de 4 dias, atraso de 0 s, espera de recebimento de 0 s e limite de 1024 KiB. |
| 007 | `lab-03-007-sqs-pendentes-redrive-policy.png` | Revisada; exibida | DLQ de pendentes selecionada, com número máximo de recebimentos igual a 3. Configuração não equivale a teste de redirecionamento. |
| 008 | `lab-03-008-sqs-pendentes-access-policy.png` | Revisada; exibida | Statement padrão do proprietário da conta. Não aparece autorização direta para o principal events.amazonaws.com; a integração observada usa a role do destino. |
| 009 | `lab-03-009-dynamodb-pedidos-overview.png` | Revisada; reservada por privacidade | Tabela ativa, pedidoId String, sem sort key, modo sob demanda, PITR desativado e quatro itens na captura retrospectiva. Original reservado por nomes de outros alunos na lista lateral. |
| 010 | `lab-03-010-dynamodb-pedidos-partition-key.png` | Revisada; exibida | Recorte mostra pedidoId (String), o identificador de cada pedido. |
| 011 | `lab-03-011-dynamodb-pedidos-capacity.png` | Revisada; exibida | Sob demanda, classe Standard, chave de propriedade da AWS, zero índices, Streams/TTL/proteção contra exclusão desativados. Criação em 04/12 às 12:47:46 BRT. |
| 012 | `lab-03-012-lambda-processamento-overview.png` | Revisada; exibida | Função processa-pedidos-lambda-gabrielfalcao com SQS conectada; zero layers. |
| 013 | `lab-03-013-lambda-processamento-configuration.png` | Revisada; exibida | 128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 minuto, SnapStart None. |
| 014 | `lab-03-014-lambda-processamento-runtime.png` | Revisada; exibida | Python 3.12, x86_64, lambda_function.lambda_handler, gerenciamento de runtime automático. |
| 015 | `lab-03-015-lambda-processamento-environment.png` | Revisada; exibida | DYNAMODB_TABLE_NAME aponta para pedidos-db-gabrielfalcao. Consulta em 05/12 às 18:32 BRT. |
| 016 | `lab-03-016-lambda-processamento-execution-role.png` | Revisada; exibida | Role lambda-processa-pedidos-role-gabrielfalcao e ações de CloudWatch Logs para criar grupo/stream e gravar registros. |
| 017 | `lab-03-017-lambda-processamento-sqs-trigger.png` | Revisada; exibida | Gatilho habilitado, lote de 10, nenhuma janela configurada, sem relatório parcial de falhas e sem destino de falha na integração. Diverge do lote 1 planejado. |
| 018 | `lab-03-018-eventbridge-rule-overview.png` | Revisada; exibida | Regra novo-pedido-validado-rule-gabrielfalcao habilitada no barramento Classic; o JSON source/detail-type também está visível nesta mesma tela. |
| 019 | — | Coberta pela 018 | Padrão de eventos: não há arquivo separado; está legível na foto 018. |
| 020 | `lab-03-020-eventbridge-rule-target.png` | Revisada; exibida | Fila principal de pendentes, entrada Evento correspondente, role Amazon_EventBridge_Invoke_Sqs_89973571; nenhuma DLQ de destino do EventBridge. |
| 021 | `lab-03-021-iam-eventbridge-sqs-invoke-role.png` | Revisada; exibida | Role no caminho service-role, criada em 04/12 às 12h59, com política gerenciada pelo cliente do mesmo nome. A captura não mostra o JSON dessa política. |
| 022 | — | Indisponível | Métricas da regra: captura indisponível; não afirmar contagens de invocação. |
| 023 | — | Indisponível | Terminal do POST original: indisponível; resposta textual registrada em 04/12. |
| 024 | — | Indisponível | Log da Lambda 02 para pedido API: imagem indisponível; a execução da Lambda 04 foi registrada em texto. |
| 025 | — | Indisponível | Log da Lambda 04 para pedido API: imagem indisponível; resultado textual preservado. |
| 026 | `lab-03-026-test-s3-json-file.png` | Revisada; exibida | JSON com data 2026-12-04, s3P003-gabrielfalcao, clienteS3-ABC, SKU PROD-S3-001 e quantidade 10. |
| 027 | `lab-03-027-s3-lab03-uploaded-file.png` | Revisada; exibida | arquivo_pedidos_lab03.json presente no bucket do Lab 02, 406 bytes, última modificação em 04/12 às 13:02:55 BRT. |
| 028 | — | Indisponível | Log da Lambda 02 para pedido S3: imagem indisponível; a execução da Lambda 04 foi registrada em texto. |
| 029 | — | Indisponível | Log da Lambda 04 para pedido S3: imagem indisponível; resultado textual preservado. |
| 030 | `lab-03-030-dynamodb-pedidos-final-results.png` | Revisada; exibida | Em 05/12 às 18h44, quatro itens retornados; origens API e S3_FILE visíveis. Status/timestamps não estão na área visível. Os dois pedidos adicionais são do Lab 04. |

Arquitetura: [referência apresentada no Lab 03](../assets/architectures/lab-03/lab-03-arquitetura-processamento-central-pedidos.png). Mostra o fluxo completo, inclusive os componentes do Lab 04. Atribuição à Escola da Nuvem; autorização de publicação não verificada.

**Atenção:** lote 10 constatado na foto 017, em vez de 1 planejado. As fotos 009 e 030 são posteriores ao Lab 04 e mostram quatro itens; não são prova visual do status original dos dois pedidos. Os registros históricos estão em [resultados](../tests/lab-03/resultados.md). Não recriamos capturas ausentes nem modificamos os recursos na AWS.
