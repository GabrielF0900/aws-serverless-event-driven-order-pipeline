# Inventário de evidências — Laboratório 04

Implementação: 04/12/2026. Coleta retrospectiva: 06/12/2026. Foram planejadas 40 capturas; 32 chegaram, além de uma arquitetura. Todas as 33 imagens foram abertas e revisadas. Os arquivos numerados foram mantidos em screenshots/lab-04; a arquitetura foi movida, preservando bytes e nome, para architectures/lab-04.

| Nº | Arquivo recebido | Estado | Interpretação |
|---|---|---|---|
| 001 | `lab-04-001-iam-role-altera-cancela.png` | Revisada; exibida | Role lambda-altera-cancela-role-gabrielfalcao criada em 04/12 às 14h51 BRT. Quatro políticas associadas: logs, consumo das duas filas e atualização da tabela. |
| 002 | `lab-04-002-iam-trust-policy.png` | Revisada; exibida | A entidade lambda.amazonaws.com pode assumir a role por sts:AssumeRole. Isso não substitui as políticas de permissões. |
| 003 | `lab-04-003-iam-policy-sqs-cancela.png` | Revisada; exibida | ReceiveMessage, DeleteMessage e GetQueueAttributes limitados à fila principal de cancelamento. |
| 004 | `lab-04-004-iam-policy-sqs-altera.png` | Revisada; exibida | As mesmas três ações, limitadas à fila principal de alteração. |
| 005 | `lab-04-005-iam-policy-dynamodb-update.png` | Revisada; exibida | UpdateItem e GetItem limitados à tabela pedidos-db-gabrielfalcao; a foto mostra o JSON da política inline. |
| 006 | `lab-04-006-sqs-cancela-dlq.png` | Revisada; exibida | Fila Standard cancela-pedido-dlq-gabrielfalcao, SSE-SQS; sem DLQ própria. |
| 007 | `lab-04-007-sqs-cancela-main.png` | Revisada; exibida | Standard cancela-pedido-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. |
| 008 | `lab-04-008-sqs-cancela-configuration.png` | Revisada; exibida | Visibilidade 70 s, retenção 4 dias, atraso e espera de recebimento 0 s, limite de mensagem 1024 KiB. |
| 009 | `lab-04-009-sqs-cancela-redrive-policy.png` | Revisada; exibida | DLQ de cancelamento selecionada, máximo de três recebimentos. |
| 010 | — | Sem foto; registro textual quando disponível | Política de acesso da fila de cancelamento: sem fotografia; JSON padrão preservado no texto original de criação. |
| 011 | `lab-04-011-lambda-cancela-overview.png` | Revisada; exibida | Função de cancelamento, gatilho SQS, zero Layers. |
| 012 | `lab-04-012-lambda-cancela-configuration.png` | Revisada; exibida | 128 MB, 512 MB de armazenamento efêmero, timeout 1 min, SnapStart None. |
| 013 | `lab-04-013-lambda-cancela-runtime.png` | Revisada; exibida | Python 3.12, x86_64, handler lambda_function.lambda_handler, gerenciamento automático do runtime. |
| 014 | `lab-04-014-lambda-cancela-environment.png` | Revisada; exibida | DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao; consulta em 06/12 às 16h35 BRT. |
| 015 | `lab-04-015-lambda-cancela-execution-role.png` | Revisada; exibida | Role compartilhada associada; resumo mostra permissões de CloudWatch Logs. |
| 016 | `lab-04-016-lambda-cancela-sqs-trigger.png` | Revisada; exibida | Enabled, fila de cancelamento, lote 1, sem janela, sem relatório parcial ou destino de falha no mapeamento. |
| 017 | `lab-04-017-eventbridge-cancela-rule-overview.png` | Revisada; exibida | Regra cancela-pedido-rule-gabrielfalcao habilitada no barramento Classic; padrão source/detail-type visível. |
| 018 | `lab-04-018-eventbridge-cancela-event-pattern.png` | Revisada; exibida | source lab.aula4.operacoes e detail-type CancelarPedido, ambos precisam corresponder. |
| 019 | `lab-04-019-eventbridge-cancela-target.png` | Revisada; exibida | SQS principal de cancelamento, entrada Evento correspondente, role Amazon_EventBridge_Invoke_Sqs_1565582233; sem DLQ do destino. |
| 020 | `lab-04-020-iam-eventbridge-cancela-invoke-role.png` | Revisada; exibida | Role de serviço criada em 04/12 às 15h01 BRT e uma política gerenciada pelo cliente. O conteúdo da política e a trust policy não estão abertos. |
| 021 | `lab-04-021-sqs-altera-dlq.png` | Revisada; exibida | Standard altera-pedido-dlq-gabrielfalcao, SSE-SQS, sem DLQ própria. |
| 022 | `lab-04-022-sqs-altera-main.png` | Revisada; exibida | Standard altera-pedido-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. |
| 023 | `lab-04-023-sqs-altera-configuration.png` | Revisada; exibida | Visibilidade 70 s, retenção 4 dias, atraso e espera de recebimento 0 s, limite de mensagem 1024 KiB. |
| 024 | `lab-04-024-sqs-altera-redrive-policy.png` | Revisada; exibida | DLQ de alteração selecionada, máximo de três recebimentos. |
| 025 | `lab-04-025-sqs-altera-access-policy.png` | Revisada; exibida | Statement padrão do proprietário da conta, SQS:* restrito ao ARN da fila. Não mostra um statement direto de events.amazonaws.com. |
| 026 | `lab-04-026-lambda-altera-overview.png` | Revisada; exibida | Função de alteração com gatilho SQS e zero Layers. |
| 027 | `lab-04-027-lambda-altera-configuration.png` | Revisada; exibida | 128 MB, 512 MB de armazenamento efêmero, timeout 1 min, SnapStart None. |
| 028 | `lab-04-028-lambda-altera-runtime.png` | Revisada; exibida | Python 3.12, x86_64, handler lambda_function.lambda_handler, gerenciamento automático. |
| 029 | `lab-04-029-lambda-altera-environment.png` | Revisada; exibida | DYNAMODB_TABLE_NAME=pedidos-db-gabrielfalcao; consulta em 06/12 às 16h43 BRT. |
| 030 | `lab-04-030-lambda-altera-execution-role.png` | Revisada; exibida | Role compartilhada e permissões de logs exibidas. |
| 031 | `lab-04-031-lambda-altera-sqs-trigger.png` | Revisada; exibida | Enabled, fila de alteração, lote 1, sem janela, sem relatório parcial ou destino de falha no mapeamento. |
| 032 | — | Sem foto; registro textual quando disponível | Visão geral da regra de alteração: sem fotografia; criação e estado habilitado registrados em texto no console em 04/12. |
| 033 | — | Sem foto; registro textual quando disponível | Padrão da regra de alteração: sem fotografia; JSON registrado na revisão e criação da regra em 04/12. |
| 034 | — | Sem foto; registro textual quando disponível | Destino da regra de alteração: sem fotografia; fila, entrada, role e ausência de DLQ de destino registrados na revisão em 04/12. |
| 035 | `lab-04-035-iam-eventbridge-altera-invoke-role.png` | Revisada; exibida | Amazon_EventBridge_Invoke_Sqs_1570291270, criada em 04/12 às 15h10 BRT, política gerenciada pelo cliente associada; JSON interno não exibido. |
| 036 | — | Sem foto; registro textual quando disponível | CloudWatch cancelamento: sem fotografia; log original compartilhado em texto, preservado no registro de testes. |
| 037 | — | Sem foto; registro textual quando disponível | CloudWatch alteração: sem fotografia; log original compartilhado em texto, preservado no registro de testes. |
| 038 | — | Sem comprovação do resultado DLQ | CloudWatch falha controlada: sem fotografia; código e requisição registrados, sem contagem de tentativas nem chegada à DLQ verificáveis. |
| 039 | — | Sem foto; registro textual quando disponível | CloudWatch recuperação: sem fotografia; resposta da API e persistência registradas no histórico. |
| 040 | `lab-04-040-dynamodb-final-order-states.png` | Revisada; exibida | Em 06/12 às 16h50 BRT, quatro itens retornados e quatro verificados, 2 RCUs, eficiência do scan exibida como 100%. Os IDs aparecem parcialmente truncados; origens API/S3_FILE visíveis. Status e timestamps estão fora do recorte. |

[Arquitetura de referência](../assets/architectures/lab-04/lab-04-arquitetura-alteracao-cancelamento-resiliencia.png) — Escola da Nuvem; autorização de publicação não verificada.

Os originais contêm identificadores de sandbox. Nenhum arquivo foi sanitizado visualmente; os JSONs de políticas publicados têm ID de conta substituído. A revisão de privacidade dos arquivos e histórico Git permanece pendente. Os resultados originais podem ser consultados em [testes](../tests/lab-04/resultados.md). Não confundir as imagens retrospectivas com os logs originais. Nenhum recurso AWS foi modificado.
