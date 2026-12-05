# Roteiro de capturas — Laboratório 01

Atualizado em 05/12/2026 após o push. Pasta definitiva: `assets/screenshots/lab-01/`. Os nomes incluem lab-01. Capturas retrospectivas, sem modificar recursos.

## 1. IAM — cada Lambda com seu crachá

- [x] `lab-01-001-iam-role-prevalidacao.png` — Role de pré-validação criada em 03/12 às 11:53 BRT; duas políticas, a gerenciada de logs e a inline de envio. Separa a identidade do produtor da identidade do consumidor.
- [x] `lab-01-002-iam-policy-sqs-send-message.png` — Política SQSSendMessageToPedidosFIFO: permite exclusivamente sqs:SendMessage na FIFO principal. O produtor não precisa receber ou excluir mensagens.
- [x] `lab-01-003-iam-trust-lambda-prevalidacao.png` — Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole. Identifica quem assume a role; não concede acesso a filas por si só.
- [x] `lab-01-004-iam-role-validacao-pedidos.png` — Role da validação criada às 11:54 BRT; política de logs e política inline de consumo/publicação. A função tem uma responsabilidade diferente da pré-validação.
- [x] `lab-01-005-iam-policy-sqs-eventbridge.png` — SQSReadEventBridgePutPolicy: ReceiveMessage, DeleteMessage e GetQueueAttributes na FIFO, mais events:PutEvents no barramento. Corrige a falta de permissão do gatilho.
- [x] `lab-01-006-iam-trust-lambda-validacao.png` — Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS.

## 2. SQS FIFO — o amortecedor entre produtor e consumidor

- [x] `lab-01-007-sqs-fifo-dlq.png` — DLQ FIFO de pedidos com SSE-SQS, sem DLQ própria e sem modo de alto throughput. É a fila de isolamento de falhas do consumo.
- [x] `lab-01-008-sqs-fifo-main-queue.png` — FIFO principal com SSE-SQS, alto throughput desativado e DLQ habilitada. É a fronteira assíncrona entre entrada e validação.
- [x] `lab-01-009-sqs-fifo-configuration.png` — Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila.
- [x] `lab-01-010-sqs-fifo-redrive-policy.png` — Política de redirecionamento: associa pedidos-fifo-dlq-gabrielfalcao.fifo e define máximo de 3 recebimentos. Configuração, não prova de redrive executado.

## 3. Lambda 01 — pré-validação

- [x] `lab-01-011-lambda-prevalidacao-overview.png` — Visão geral de pre-validacao-lambda-gabrielfalcao com API Gateway como gatilho e zero Layers. É a função síncrona de entrada.
- [x] `lab-01-013-lambda-prevalidacao-configuration.png` — Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado.
- [x] `lab-01-014-lambda-prevalidacao-environment.png` — SQS_QUEUE_URL aponta para a FIFO principal. A URL é configuração de ambiente; o SDK usa as credenciais temporárias da role.
- [x] `lab-01-015-lambda-prevalidacao-permissions.png` — Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch.

## 4. API Gateway — a porta de entrada

- [x] `lab-01-016-apigateway-rest-api.png` — Árvore de recursos da API REST: /pedidos com método POST. A raiz selecionada não tem método; o POST está no recurso filho.
- [x] `lab-01-017-apigateway-post-pedidos.png` — Diagrama de execução POST /pedidos: cliente, solicitação de método, integração Lambda e resposta proxy. O API Gateway encaminha o corpo e recebe status/headers/body.
- [x] `lab-01-018-apigateway-lambda-integration.png` — Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao.
- [x] `lab-01-019-apigateway-stage-dev.png` — Estágio dev com implantação ativa de 03/12 às 12:11 BRT, cache inativo, taxa 10000 e pico 5000 na tela. Não são resultados de teste de carga.
- [x] `lab-01-020-apigateway-test-response.png` — Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333. É captura do retorno registrado, não do terminal nem dos headers HTTP.

## 5. EventBridge Classic — o ponto de encontro

- [x] `lab-01-021-eventbridge-classic-bus.png` — Listagem filtrada do barramento pedidos-event-bus-gabrielfalcao-classic, tipo Classic; descoberta de schemas não iniciada.
- [x] `lab-01-022-eventbridge-bus-details.png` — Detalhes do barramento Classic, criado em 03/12 às 12:27 BRT. A captura retrospectiva já apresenta três regras, adicionadas nos Labs 03/04; não atribuí-las ao Lab 01.

## 6. Lambda 02 — validação e publicação

- [x] `lab-01-023-lambda-validacao-overview.png` — Visão geral da Lambda 02 com SQS como gatilho e zero Layers. O consumidor não é acionado diretamente pelo cliente HTTP.
- [x] `lab-01-025-lambda-validacao-configuration.png` — Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado.
- [x] `lab-01-026-lambda-validacao-environment.png` — EVENT_BUS_NAME contém o nome do barramento Classic. A escolha do destino não fica hardcoded no handler.
- [x] `lab-01-027-lambda-validacao-permissions.png` — Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas.
- [x] `lab-01-028-lambda-validacao-sqs-trigger.png` — Event source mapping habilitado, FIFO principal, batch size 1, sem janela, sem relatório parcial de falhas; polling gerenciado pela Lambda.

## 7. CloudWatch e testes — o que realmente aconteceu

- [x] `lab-01-029-cloudwatch-prevalidacao-success.png` — Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB.
- [x] `lab-01-030-cloudwatch-validacao-pedido-001.png` — Log de 03/12 às 15:41:49 UTC: mesmo messageId, lab001-gabrielfalcao validado, FailedEntryCount 0, EventId b820b87b-f887-c7b4-c62e-07671932a334; Duration 327,12 ms e Billed 821 ms.
- [x] `lab-01-032-sqs-fifo-final-state.png` — Na listagem retrospectiva ambas as filas próprias aparecem com zero mensagens disponíveis e em trânsito, deduplicação por conteúdo desabilitada e SSE-SQS. Não prova entrega exatamente uma vez nem redrive. A tela contém recursos de outros alunos.
- [x] `lab-01-033-troubleshooting-eventbridge-unknown-service-error.png` — Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2. A correção foi usar o cliente events e o barramento Classic.

## Substituições e lacunas

- [x] 012: Substituída pelo código integral da Lambda 01.
- [x] 024: Substituída pelo código integral da Lambda 02.
- [ ] 031: Ausente no push; segundo pedido registrado no histórico textual.

Revisão de privacidade dos originais pendente. Consulte [inventário](./inventario-evidencias-labs-01-02.md).
