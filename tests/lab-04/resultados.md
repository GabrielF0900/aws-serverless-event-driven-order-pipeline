# Testes manuais e resultados — Laboratório 04

Execução em 04/12/2026, us-east-1. Os registros abaixo são transcrições selecionadas e tabelas derivadas dos textos originais do console compartilhados pelo aluno, não exportações brutas nem novos testes. Horários UTC; para Brasília, subtraia 3 horas.

## 1. Cancelamento

No barramento Classic, usamos Enviar eventos, source lab.aula4.operacoes, detail-type CancelarPedido e [cancelar-pedido.json](cancelar-pedido.json) como Detail. O log de 18:13:13 registrou:

```text
Evento SQS de cancelamento recebido.
Processando cancelamento para pedido: apiP001-gabrielfalcao
Pedido apiP001-gabrielfalcao atualizado para CANCELADO.
```

Resposta UpdateItem: Attributes statusPedido=CANCELADO, timestampAtualizacao=2026-12-04T18:13:13.248583Z. HTTPStatusCode 200. A consulta da tabela às 15h14 BRT confirmou o estado e preservação dos itens.

## 2. Alteração

Mesmo barramento e source, detail-type AlterarPedido, [alterar-pedido.json](alterar-pedido.json) como Detail. O log de 18:15:39 registrou:

```text
Evento SQS de alteração recebido.
Processando alteração para pedido: s3P003-gabrielfalcao com novos itens: [{'sku': 'PROD-ALTERADO-1', 'qtd': 1}, {'sku': 'PROD-ALTERADO-2', 'qtd': 99}]
Pedido s3P003-gabrielfalcao atualizado para ALTERADO.
```

Resposta UpdateItem: Attributes itens com as duas quantidades, timestampAtualizacao=2026-12-04T18:15:39.277971Z, statusPedido=ALTERADO, HTTPStatusCode 200. A consulta às 15h16 BRT confirmou os dois estados. Decimal no retorno Boto3 é a representação Python de números DynamoDB, não um erro.

| Campo | Cancelamento | Alteração |
|---|---|---|
| EventId | a1e73196-bac0-54c5-28c6-7bb32bc31968 | 817a482b-28c9-f693-b22f-f820b2c8089d |
| RequestId Lambda | 5835d936-6282-5dc1-b974-babb666eb8fc | 7e2311d9-6988-5990-b6da-72546c0e1dda |
| Horário do evento UTC | 2026-12-04T18:13:11Z | 2026-12-04T18:15:38Z |
| HTTPStatusCode DynamoDB | 200 | 200 |
| RetryAttempts SDK | 0 | 0 |
| Duration | 284,29 ms | 334,70 ms |
| Billed Duration | 811 ms | 891 ms |
| Init Duration | 525,74 ms | 556,20 ms |
| Memória configurada / máxima | 128 / 90 MB | 128 / 90 MB |

As durações são medições individuais, não latência integral; RetryAttempts é o contador da chamada do SDK, não o número de recebimentos da SQS.

## 3. Falha controlada e recuperação

Inserimos temporariamente o bloco documentado em [falha-controlada.md](falha-controlada.md) na Lambda 04, restrito ao ID de teste. Enviamos [pedido-falha.json](pedido-falha.json) via POST /dev/pedidos; a resposta de enfileiramento registrada trouxe sqsMessageId 5b9a03d9-58bc-4103-8820-b463800fd989. Isso não comprova execução nem redirecionamento.

Após retirar o bloco temporário e fazer Deploy, enviamos [pedido-recuperacao.json](pedido-recuperacao.json). Resposta de enfileiramento: sqsMessageId abd67870-118d-4871-8578-adfebd4a6c75. A consulta da tabela às 15h21min37s BRT mostrou tanto o novo pedido quanto o de falha como PEDIDO_PROCESSADO. O pedido de falha teve evento criado às 18:19:11 UTC e processamento às 18:21:31.813230 UTC. Esse intervalo é compatível com reprocessamento, mas não prova o número de recebimentos nem chegada à DLQ. Nenhum redrive manual foi confirmado.

## 4. Estado integrado registrado em 04/12

| pedidoId | Origem | Estado registrado em 04/12 | Itens ao final | timestampAtualizacao (UTC) | timestampCriacaoEvento (UTC) | timestampProcessamento (UTC) |
|---|---|---|---|---|---|---|
| apiP001-gabrielfalcao | API | CANCELADO | Produto X API × 1 | 2026-12-04T18:13:13.248583Z | 2026-12-04T16:01:50Z | 2026-12-04T16:01:50.762293Z |
| s3P003-gabrielfalcao | S3_FILE | ALTERADO | PROD-ALTERADO-1 × 1; PROD-ALTERADO-2 × 99 | 2026-12-04T18:15:39.277971Z | 2026-12-04T16:02:56Z | 2026-12-04T16:02:57.018193Z |
| apiP0043-TESTE-FLUXO-AULA-4 | API | PEDIDO_PROCESSADO | Produto X API × 1 | ausente | 2026-12-04T18:19:11Z | 2026-12-04T18:21:31.813230Z |
| apiP005-RECUPERACAO-gabrielfalcao | API | PEDIDO_PROCESSADO | Produto teste de recuperacao × 1 | ausente | 2026-12-04T18:21:16Z | 2026-12-04T18:21:16.957247Z |

A captura 040, de 06/12, mostra quatro itens e origens, mas não a coluna de status. Os valores acima vêm dos registros completos de 04/12. Os IDs originais de cliente, itens e nomeArquivoOriginal foram preservados nos testes; não alteramos os registros durante a documentação.

## 5. Limitações

As fotografias 036–039 dos logs não vieram no push. Não há comprovação de redirecionamento efetivo para DLQ, quantidade de tentativas ou teste de carga. Os dois testes funcionais de atualização e a recuperação do processamento têm evidência textual. Consulte o [inventário](../../docs/inventario-evidencias-lab-04.md).
