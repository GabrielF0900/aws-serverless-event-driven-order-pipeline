# Testes e resultados — Laboratório 03

**Execução:** 04/12/2026, us-east-1. **Proveniência:** registros textuais do console compartilhados durante a execução, complementados pelas capturas retrospectivas de 05/12. Não são novas execuções nem arquivos brutos exportados do CloudWatch.

## Teste API

Payload: [pedido-api.json](pedido-api.json). Envio POST para /dev/pedidos no endpoint da API REST do Lab 01. A URL ativa da conta educacional não é publicada neste comando.

```bash
curl -X POST "$API_BASE_URL/pedidos" \
  -H "Content-Type: application/json" \
  -d @pedido-api.json
```

API_BASE_URL deve conter a URL de invocação com o estágio dev de uma conta autorizada.

Resposta textual registrada:

```json
{
  "message": "Pedido recebido e enfileirado",
  "sqsMessageId": "c7b65358-5620-4476-a5f4-ddd4494d40db"
}
```

## Teste S3

Payload: [arquivo_pedidos_lab03.json](arquivo_pedidos_lab03.json). Enviado ao bucket datalake-arquivos-gabrielfalcao em 04/12 às 13:02:55 BRT (foto 027). O fluxo do Lab 02 transformou os campos de entrada para o contrato comum.

## Registros históricos dos dois testes

| Campo | API | S3 |
|---|---|---|
| pedidoId | apiP001-gabrielfalcao | s3P003-gabrielfalcao |
| clienteId | clienteAPI-XYZ-gabrielfalcao | clienteS3-ABC |
| origem | API | S3_FILE |
| status original | PEDIDO_PROCESSADO | PEDIDO_PROCESSADO |
| itens originais | Produto X API × 1 | PROD-S3-001 × 10 |
| nomeArquivoOriginal | ausente | arquivo_pedidos_lab03.json |
| timestampCriacaoEvento | 2026-12-04T16:01:50Z | 2026-12-04T16:02:56Z |
| timestampProcessamento | 2026-12-04T16:01:50.762293Z | 2026-12-04T16:02:57.018193Z |
| EventId | 53de39da-e138-3428-7ede-638e6da208c3 | cd352bfc-129d-33b1-0704-a5dac0778b45 |
| SQS MessageId (pendentes) | 6b6500c4-0f84-40b9-935d-3bdd7f981801 | 3f7cb67a-5a0a-41db-a103-1bdf712f7dbe |
| RequestId Lambda 04 | 4aeef7bd-a85c-5423-ac0b-94314e707b38 | 5fe41230-c5ce-5d18-b8ce-71bc23a64be7 |
| ApproximateReceiveCount | 1 | 1 |
| Duration | 376,94 ms | 92 ms |
| Billed Duration | 797 ms | 93 ms |
| Init Duration | 419,86 ms | não registrada |
| Memória configurada / máxima usada | 128 / 90 MB | 128 / 90 MB |

O registro de persistência indica o status PEDIDO_PROCESSADO para cada pedido. Essas duas observações não são um benchmark, e não medem latência de ponta a ponta.

## Evolução posterior

No Lab 04, apiP001 foi cancelado e s3P003 foi alterado; outros dois pedidos foram usados na falha controlada e recuperação. A figura 030 mostra quatro registros e origens, não os estados originais nem os status atuais (colunas fora do recorte). A tabela não guarda versões anteriores de cada pedido. Não modificamos itens para fabricar uma captura histórica.

## Lacunas

Não foram recuperadas imagens dos logs específicos das Lambdas 02 e 04, do terminal original ou das métricas EventBridge. Os registros textuais acima preservam o que foi observado. Não há comprovação de chegada de mensagem à DLQ neste capítulo nem teste de carga. Consulte o [inventário](../../docs/inventario-evidencias-lab-03.md).
