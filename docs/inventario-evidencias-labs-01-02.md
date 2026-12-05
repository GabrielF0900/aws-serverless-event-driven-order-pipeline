# Inventário de evidências — Labs 01 e 02

Data da revisão: 05/12/2026. O push do aluno continha 67 imagens: 30 PNG do Lab 01, 35 PNG do Lab 02 e 2 WEBP de arquitetura. Todos os blobs foram movidos, preservando os nomes e os bytes. As 65 capturas foram abertas e avaliadas visualmente. Revisão v0.3.1: 59 imagens são exibidas diretamente nos READMEs individuais; seis ficam descritas por privacidade. Os diagramas de referência foram vistos durante a coleta. Uma captura pode conter mais de uma tela ou ter sido coletada retrospectivamente.

| Laboratório | Etapas originais | Cobertura direta de etapas | Arquivos de captura | Substituições | Ausentes |
|---|---:|---:|---:|---:|---:|
| 01 | 32 | 29 capturadas (incluindo 020, registro JSON) | 30 (inclui extra 033) | 2 códigos | 1 (031) |
| 02 | 47 | 33 etapas com captura | 35 (032 em três partes) | 9 (8 código + 1 política) | 5 |

Não confundir quantidade de arquivos com quantidade de testes comprovados. Em particular, 036/037 não exibem o sucesso final prometido pelos nomes. A 046 registra três itens, não dois. A 032 do Lab 01 e a 007 do Lab 02 contêm nomes de terceiros; as imagens 010, 011, 012 e 045 do Lab 02 contêm dados pessoais e/ou link de cancelamento. Os READMEs dos laboratórios evitam a exposição direta dessas seis capturas; os arquivos permanecem públicos no Git por terem sido enviados no push do aluno. É necessária uma revisão de privacidade (inclusive histórico Git, se necessário); não foram alterados os bytes das capturas, a visibilidade do repositório ou o ambiente AWS.

## Lab 01

| ID | Arquivo | Estado | Interpretação |
|---|---|---|---|
| 001 | `lab-01-001-iam-role-prevalidacao.png` | Revisada; exibida diretamente | Role de pré-validação criada em 03/12 às 11:53 BRT; duas políticas, a gerenciada de logs e a inline de envio. Separa a identidade do produtor da identidade do consumidor. |
| 002 | `lab-01-002-iam-policy-sqs-send-message.png` | Revisada; exibida diretamente | Política SQSSendMessageToPedidosFIFO: permite exclusivamente sqs:SendMessage na FIFO principal. O produtor não precisa receber ou excluir mensagens. |
| 003 | `lab-01-003-iam-trust-lambda-prevalidacao.png` | Revisada; exibida diretamente | Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole. Identifica quem assume a role; não concede acesso a filas por si só. |
| 004 | `lab-01-004-iam-role-validacao-pedidos.png` | Revisada; exibida diretamente | Role da validação criada às 11:54 BRT; política de logs e política inline de consumo/publicação. A função tem uma responsabilidade diferente da pré-validação. |
| 005 | `lab-01-005-iam-policy-sqs-eventbridge.png` | Revisada; exibida diretamente | SQSReadEventBridgePutPolicy: ReceiveMessage, DeleteMessage e GetQueueAttributes na FIFO, mais events:PutEvents no barramento. Corrige a falta de permissão do gatilho. |
| 006 | `lab-01-006-iam-trust-lambda-validacao.png` | Revisada; exibida diretamente | Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS. |
| 007 | `lab-01-007-sqs-fifo-dlq.png` | Revisada; exibida diretamente | DLQ FIFO de pedidos com SSE-SQS, sem DLQ própria e sem modo de alto throughput. É a fila de isolamento de falhas do consumo. |
| 008 | `lab-01-008-sqs-fifo-main-queue.png` | Revisada; exibida diretamente | FIFO principal com SSE-SQS, alto throughput desativado e DLQ habilitada. É a fronteira assíncrona entre entrada e validação. |
| 009 | `lab-01-009-sqs-fifo-configuration.png` | Revisada; exibida diretamente | Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila. |
| 010 | `lab-01-010-sqs-fifo-redrive-policy.png` | Revisada; exibida diretamente | Política de redirecionamento: associa pedidos-fifo-dlq-gabrielfalcao.fifo e define máximo de 3 recebimentos. Configuração, não prova de redrive executado. |
| 011 | `lab-01-011-lambda-prevalidacao-overview.png` | Revisada; exibida diretamente | Visão geral de pre-validacao-lambda-gabrielfalcao com API Gateway como gatilho e zero Layers. É a função síncrona de entrada. |
| 012 | — | Substituída por texto | Substituída pelo código integral da Lambda 01. |
| 013 | `lab-01-013-lambda-prevalidacao-configuration.png` | Revisada; exibida diretamente | Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado. |
| 014 | `lab-01-014-lambda-prevalidacao-environment.png` | Revisada; exibida diretamente | SQS_QUEUE_URL aponta para a FIFO principal. A URL é configuração de ambiente; o SDK usa as credenciais temporárias da role. |
| 015 | `lab-01-015-lambda-prevalidacao-permissions.png` | Revisada; exibida diretamente | Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch. |
| 016 | `lab-01-016-apigateway-rest-api.png` | Revisada; exibida diretamente | Árvore de recursos da API REST: /pedidos com método POST. A raiz selecionada não tem método; o POST está no recurso filho. |
| 017 | `lab-01-017-apigateway-post-pedidos.png` | Revisada; exibida diretamente | Diagrama de execução POST /pedidos: cliente, solicitação de método, integração Lambda e resposta proxy. O API Gateway encaminha o corpo e recebe status/headers/body. |
| 018 | `lab-01-018-apigateway-lambda-integration.png` | Revisada; exibida diretamente | Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao. |
| 019 | `lab-01-019-apigateway-stage-dev.png` | Revisada; exibida diretamente | Estágio dev com implantação ativa de 03/12 às 12:11 BRT, cache inativo, taxa 10000 e pico 5000 na tela. Não são resultados de teste de carga. |
| 020 | `lab-01-020-apigateway-test-response.png` | Revisada; exibida diretamente | Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333. É captura do retorno registrado, não do terminal nem dos headers HTTP. |
| 021 | `lab-01-021-eventbridge-classic-bus.png` | Revisada; exibida diretamente | Listagem filtrada do barramento pedidos-event-bus-gabrielfalcao-classic, tipo Classic; descoberta de schemas não iniciada. |
| 022 | `lab-01-022-eventbridge-bus-details.png` | Revisada; exibida diretamente | Detalhes do barramento Classic, criado em 03/12 às 12:27 BRT. A captura retrospectiva já apresenta três regras, adicionadas nos Labs 03/04; não atribuí-las ao Lab 01. |
| 023 | `lab-01-023-lambda-validacao-overview.png` | Revisada; exibida diretamente | Visão geral da Lambda 02 com SQS como gatilho e zero Layers. O consumidor não é acionado diretamente pelo cliente HTTP. |
| 024 | — | Substituída por texto | Substituída pelo código integral da Lambda 02. |
| 025 | `lab-01-025-lambda-validacao-configuration.png` | Revisada; exibida diretamente | Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado. |
| 026 | `lab-01-026-lambda-validacao-environment.png` | Revisada; exibida diretamente | EVENT_BUS_NAME contém o nome do barramento Classic. A escolha do destino não fica hardcoded no handler. |
| 027 | `lab-01-027-lambda-validacao-permissions.png` | Revisada; exibida diretamente | Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas. |
| 028 | `lab-01-028-lambda-validacao-sqs-trigger.png` | Revisada; exibida diretamente | Event source mapping habilitado, FIFO principal, batch size 1, sem janela, sem relatório parcial de falhas; polling gerenciado pela Lambda. |
| 029 | `lab-01-029-cloudwatch-prevalidacao-success.png` | Revisada; exibida diretamente | Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB. |
| 030 | `lab-01-030-cloudwatch-validacao-pedido-001.png` | Revisada; exibida diretamente | Log de 03/12 às 15:41:49 UTC: mesmo messageId, lab001-gabrielfalcao validado, FailedEntryCount 0, EventId b820b87b-f887-c7b4-c62e-07671932a334; Duration 327,12 ms e Billed 821 ms. |
| 031 | — | Ausente | Ausente no push; segundo pedido registrado no histórico textual. |
| 032 | `lab-01-032-sqs-fifo-final-state.png` | Revisada; reservada por privacidade | Na listagem retrospectiva ambas as filas próprias aparecem com zero mensagens disponíveis e em trânsito, deduplicação por conteúdo desabilitada e SSE-SQS. Não prova entrega exatamente uma vez nem redrive. A tela contém recursos de outros alunos. |
| 033 | `lab-01-033-troubleshooting-eventbridge-unknown-service-error.png` | Revisada; exibida diretamente | Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2. A correção foi usar o cliente events e o barramento Classic. |

## Lab 02

| ID | Arquivo | Estado | Interpretação |
|---|---|---|---|
| 001 | `lab-02-001-iam-role-s3-validation.png` | Revisada; exibida diretamente | Role da Lambda 03 criada em 03/12 às 16:32 BRT, três políticas: logs, consumo da Standard e integração S3/DynamoDB/SNS/FIFO. |
| 002 | `lab-02-002-iam-trust-s3-validation.png` | Revisada; exibida diretamente | Trust policy para lambda.amazonaws.com com sts:AssumeRole. Assim o runtime assume a identidade que autoriza o SDK. |
| 003 | `lab-02-003-sqs-standard-dlq.png` | Revisada; exibida diretamente | DLQ Standard s3-arquivos-json-dlq-gabrielfalcao com SSE-SQS. Isola mensagens com falhas técnicas do processamento de arquivos. |
| 004 | `lab-02-004-sqs-standard-main.png` | Revisada; exibida diretamente | Fila principal Standard s3-arquivos-json-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. Recebe notificações de objetos, não o conteúdo inteiro do arquivo. |
| 005 | `lab-02-005-sqs-standard-configuration.png` | Revisada; exibida diretamente | Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB. |
| 006 | `lab-02-006-sqs-standard-redrive-policy.png` | Revisada; exibida diretamente | Redrive policy: fila DLQ de arquivos e máximo de 3 recebimentos. Não foi demonstrada mensagem efetivamente redirecionada. |
| 007 | `lab-02-007-dynamodb-table-overview.png` | Revisada; reservada por privacidade | Tabela de histórico ativa, sob demanda, chave nomeArquivo String, sem sort key, PITR desativado; contagem retrospectiva de 3 itens. A listagem lateral contém recursos de terceiros. |
| 008 | `lab-02-008-dynamodb-partition-key.png` | Revisada; exibida diretamente | Recorte da chave de partição nomeArquivo (String), sem sort key, estado ativo e 3 itens. PutItem usa o nome do arquivo como identidade, logo pode sobrescrever uma versão anterior. |
| 009 | `lab-02-009-dynamodb-capacity.png` | Revisada; exibida diretamente | DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados. Não é uma estratégia completa de backup. |
| 010 | `lab-02-010-sns-standard-topic.png` | Revisada; reservada por privacidade | Tópico Standard notificacao-erro-arquivos-gabrielfalcao, máximo de 256 KiB mostrado, uma assinatura de e-mail confirmada; a tela contém e-mail pessoal. |
| 011 | `lab-02-011-sns-topic-subscription.png` | Revisada; reservada por privacidade | Listagem da assinatura EMAIL com estado Confirmado. A inscrição precisa ser confirmada antes da entrega; endereço omitido da narrativa. |
| 012 | `lab-02-012-sns-subscription-confirmed.png` | Revisada; reservada por privacidade | Detalhes da mesma assinatura confirmada; vincula o endpoint ao tópico, não prova envio de uma mensagem específica. |
| 013 | `lab-02-013-lambda-s3-validation-overview.png` | Revisada; exibida diretamente | Visão geral da validacao-s3-arquivos-lambda-gabrielfalcao: gatilho SQS, zero Layers. A Lambda recebe o envelope de notificação. |
| 014 | — | Substituída por texto | Código integral Lambda 03 |
| 015 | — | Substituída por texto | Código integral Lambda 03 |
| 016 | — | Substituída por texto | Código integral Lambda 03 |
| 017 | — | Substituída por texto | Código integral Lambda 03 |
| 018 | — | Substituída por texto | Código integral Lambda 03 |
| 019 | — | Substituída por texto | Código integral Lambda 03 |
| 020 | — | Substituída por texto | Código integral Lambda 03 |
| 021 | — | Substituída por texto | Código integral Lambda 03 |
| 022 | `lab-02-022-lambda-s3-environment-variables.png` | Revisada; exibida diretamente | Variáveis DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL apontam para os recursos reais; não é necessário embutir credenciais no código. |
| 023 | `lab-02-023-lambda-s3-timeout.png` | Revisada; exibida diretamente | 128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado. O tempo maior contempla download e chamadas a outros serviços. |
| 024 | `lab-02-024-iam-sqs-consume-policy.png` | Revisada; exibida diretamente | Política SQSReadFromArquivosJsonQueueTrigger permite ReceiveMessage, DeleteMessage e GetQueueAttributes apenas na Standard de arquivos. |
| 025 | `lab-02-025-lambda-s3-sqs-trigger.png` | Revisada; exibida diretamente | Mapeamento de eventos habilitado na Standard: batch size 1, sem janela de lote, sem relatório parcial de falhas, sem destino de falha próprio da Lambda. |
| 026 | `lab-02-026-lambda-s3-execution-role.png` | Revisada; exibida diretamente | Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada. |
| 027 | `lab-02-027-s3-bucket-properties.png` | Revisada; exibida diretamente | Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados. |
| 028 | `lab-02-028-s3-encryption.png` | Revisada; exibida diretamente | Criptografia padrão SSE-S3. A tela também mostra bucket key habilitada (relevante para SSE-KMS), mas não se deve confundir com uso de KMS; SSE-C aparece bloqueado. |
| 029 | `lab-02-029-s3-public-access-block.png` | Revisada; exibida diretamente | Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas. O acesso da função continua condicionado às permissões IAM. |
| 030 | — | Substituída por texto | JSON da resource-based policy fornecido em texto e sanitizado |
| 031 | `lab-02-031-s3-event-notification.png` | Revisada; exibida diretamente | Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos. |
| 032-v1 | `lab-02-032-v1-s3-notification-json-filter.png` | Revisada; exibida diretamente | Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json. Filtra a chave, não o conteúdo do objeto. |
| 032-v2 | `lab-02-032-v2-s3-notification-json-filter.png` | Revisada; exibida diretamente | Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart. |
| 032-v3 | `lab-02-032-v3-s3-notification-json-filter.png` | Revisada; exibida diretamente | Terceira parte: destino Fila do SQS, ARN da Standard específica. A política baseada em recurso permite que o S3 publique ali. |
| 033 | `lab-02-033-iam-s3-dynamo-sns-fifo-policy.png` | Revisada; exibida diretamente | Política S3ReadSQSProcessDynamoSNSSQSFiFOPermissions: s3:GetObject no bucket/*, dynamodb:PutItem na tabela, sns:Publish no tópico e sqs:SendMessage na FIFO compartilhada. |
| 034 | `lab-02-034-test-valid-json.png` | Revisada; exibida diretamente | Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto. O schema do arquivo e a validade de cada pedido são verificações diferentes. |
| 035 | `lab-02-035-s3-uploaded-test-files.png` | Revisada; exibida diretamente | Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12. O arquivo do Lab 03 foi enviado em 04/12. Classe Standard. |
| 036 | `lab-02-036-cloudwatch-s3-valid-schema.png` | Revisada; exibida diretamente | Log de 03/12: s3:TestEvent recebido e ignorado às 19:52:44 UTC; nova execução às 19:57:40 UTC inicia processamento de arquivo_com_pedidos.json. A captura não chega à linha de sucesso do schema. |
| 037 | `lab-02-037-cloudwatch-s3-fifo-orders.png` | Revisada; exibida diretamente | Outro recorte do mesmo stream, mostrando o evento de teste e o início do processamento do arquivo. Não mostra as linhas de envio dos pedidos nem descarte do inválido; nome planejado não é prova do resultado. |
| 038 | `lab-02-038-dynamodb-valid-file.png` | Revisada; exibida diretamente | Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO. Também há registro inválido e arquivo posterior do Lab 03. |
| 039 | — | Ausente | Log individual S3P001 indisponível |
| 040 | — | Ausente | Log individual S3P002 indisponível |
| 041 | `lab-02-041-test-invalid-json.png` | Revisada; exibida diretamente | JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos. Falha de schema, não de sintaxe JSON. |
| 042 | — | Ausente | Log de schema inválido indisponível; tabela e e-mail disponíveis |
| 043 | — | Ausente | Log Publish indisponível; e-mail entregue disponível |
| 044 | `lab-02-044-dynamodb-invalid-file.png` | Revisada; exibida diretamente | Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe. O histórico textual do teste e e-mail complementam. |
| 045 | `lab-02-045-sns-email-received.png` | Revisada; reservada por privacidade | Notificação recebida às 16:59 de 03/12: erro de validação para arquivo_schema_invalido.json, ERRO_VALIDACAO_ARQUIVO e mensagem de ausência da lista esperada. O original contém endereço e link de cancelamento, por isso não é exibido. |
| 046 | `lab-02-046-dynamodb-final-results.png` | Revisada; exibida diretamente | Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03. É retrospectiva, não uma captura de apenas dois itens. |
| 047 | — | Ausente | Estado final das filas indisponível na coleta |

## Arquiteturas

- `assets/architectures/overview/lab-01-04-arquitetura-completa-serverless.webp`: referência geral fornecida no primeiro dia.
- `assets/architectures/lab-02/lab-02-arquitetura-ingestao-arquivos-s3.webp`: segunda referência, também mostrando o sistema completo.
- Diagramas autorais Mermaid no README principal e nos capítulos. As referências didáticas foram incorporadas aos respectivos capítulos na v0.3.2 e a referência geral também aparece no README principal na v0.3.3, com atribuição à Escola da Nuvem. A autorização de publicação não foi verificada. Os arquivos originais foram preservados.

## Próximos passos

Coletar o que ainda estiver disponível dos Labs 03/04; não recriar evidências ausentes. Atualizar o inventário com os respectivos indicadores. Revisar exposição de dados e permissões de publicação antes de ampliar a divulgação do portfólio.
