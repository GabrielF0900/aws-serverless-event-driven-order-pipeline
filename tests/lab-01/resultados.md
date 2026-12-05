# Testes manuais — 03/12/2026

POST `/pedidos` via API REST, estágio `dev`. O primeiro retorno registrado foi `Pedido recebido e enfileirado`, com `sqsMessageId` `4eb14e69-8193-4c1f-a0fc-cb1cbf36a333`. A foto 020 é uma captura do JSON registrado, não do terminal original. A foto 029 mostra o mesmo ID no envio para SQS às 15:13:39 UTC. A foto 030 mostra esse ID consumido pela Lambda 02 às 15:41:49 UTC, pedido `lab001-gabrielfalcao` validado, `FailedEntryCount: 0` e EventId `b820b87b-f887-c7b4-c62e-07671932a334`. O intervalo inclui o troubleshooting, portanto não é benchmark de latência.

Segundo pedido `lab002-gabrielfalcao`: resultado registrado no histórico do laboratório, publicação com `FailedEntryCount: 0`, EventId `74d93604-e64a-5408-2cd7-fd496497e81f`; foto 031 não enviada. Não foi recuperado o comando original completo para cada teste. Não há teste automatizado nesta etapa nem comprovação de redrive para DLQ.
