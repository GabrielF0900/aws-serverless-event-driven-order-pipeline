# Experimento de falha controlada — Lambda 04

Este é o registro do teste educacional realizado em 04/12/2026, não uma versão alternativa da função para deploy. O código funcional está em [Lab 03](../../src/lab-03/processa-pedidos-lambda.py) e não contém esta falha.

## Inserção temporária

Após extrair e validar pedido_id, antes de preparar e gravar o item no DynamoDB, adicionamos dentro do try:

```python
if pedido_id == "apiP0043-TESTE-FLUXO-AULA-4":

    print(
        f"Falha controlada para o pedido: {pedido_id}"
    )

    print(
        "Numero de recebimentos da mensagem: "
        f"{record.get('attributes', {}).get('ApproximateReceiveCount', 'N/A')}"
    )

    raise ValueError("Teste Forçado para DLQ!")
```

A condição limita a falha ao pedido de teste. O atributo ApproximateReceiveCount serviria para acompanhar quantas vezes a mensagem foi recebida. A exceção ValueError é relançada pelo tratamento existente e sinaliza falha de invocação ao mapeamento SQS.

## Roteiro utilizado

1. Publicar o código temporário na Lambda 04.
2. Enviar [pedido-falha.json](pedido-falha.json) pelo endpoint de pedidos do Lab 01.
3. Consultar CloudWatch e a DLQ pedidos-pendentes-dlq-gabrielfalcao; o limite de recebimentos era três e a visibilidade 70 s na configuração observada do Lab 03.
4. Retirar o bloco e publicar novamente a implementação funcional.
5. Enviar [pedido-recuperacao.json](pedido-recuperacao.json) e verificar a persistência.

O passo 3 descreve a verificação planejada, não um resultado confirmado. O registro não contém a contagem dos recebimentos nem a mensagem na DLQ. A recuperação está comprovada pelo estado final de ambos os pedidos. Não afirmamos que houve redrive ou que a mensagem chegou à DLQ.

**Cuidado:** não executar esse experimento em produção. Não é necessário reproduzir o erro para documentar a aula.
