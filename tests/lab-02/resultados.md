# Testes manuais — 03/12/2026

Os arquivos JSON desta pasta foram transcritos das capturas 034 e 041. O primeiro tem dois pedidos com os campos esperados e um terceiro intencionalmente incompleto. O segundo é JSON sintaticamente válido, mas sem a chave `lista_pedidos`.

| Arquivo | Resultado registrado | Timestamp UTC (histórico do teste) |
|---|---|---|
| arquivo_com_pedidos.json | ARQUIVO_VALIDADO | 2026-12-03T19:57:40.771389Z |
| arquivo_schema_invalido.json | ERRO_VALIDACAO_ARQUIVO | 2026-12-03T19:59:55.396577Z |

Erro registrado: `Schema do arquivo inválido. Esperada chave 'lista_pedidos' contendo uma lista.` A notificação por e-mail foi confirmada na captura 045, sem reproduzir endereço ou link privado. A captura 046, de 05/12, mostra ainda `arquivo_pedidos_lab03.json` como válido. As imagens 036 e 037 mostram o evento de teste ignorado e o início do processamento, mas não exibem a conclusão do envio FIFO. Os logs individuais 039/040, 042/043 e estado final 047 não foram recuperados. Não afirmar publicação individual de S3P001 e S3P002 sem evidência específica; histórico de arquivo válido não prova entrega de cada pedido.
