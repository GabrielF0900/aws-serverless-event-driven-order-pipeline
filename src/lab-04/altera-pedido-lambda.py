import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print("Evento SQS de alteração recebido.")

    for record in event['Records']:

        pedido_id = None

        try:

            eventbridge_event = json.loads(record['body'])

            print(
                f"Evento EventBridge recebido via SQS: "
                f"{eventbridge_event}"
            )

            if 'detail' not in eventbridge_event:

                print("Erro: campo detail não encontrado.")

                continue

            pedido_data = eventbridge_event['detail']

            pedido_id = pedido_data.get('pedidoId')

            novos_itens = pedido_data.get('novosItens')

            if not pedido_id or novos_itens is None:

                print(
                    "Erro: pedidoId ou novosItens "
                    "não encontrados."
                )

                continue

            print(
                f"Processando alteração para pedido: "
                f"{pedido_id} com novos itens: {novos_itens}"
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            response = table.update_item(

                Key={
                    'pedidoId': str(pedido_id)
                },

                UpdateExpression=(
                    "SET itens = :i, "
                    "statusPedido = :s, "
                    "timestampAtualizacao = :ts"
                ),

                ConditionExpression=(
                    "attribute_exists(pedidoId)"
                ),

                ExpressionAttributeValues={
                    ':i': novos_itens,
                    ':s': 'ALTERADO',
                    ':ts': timestamp_atual
                },

                ReturnValues="UPDATED_NEW"
            )

            print(
                f"Pedido {pedido_id} atualizado "
                f"para ALTERADO. "
                f"Resposta DynamoDB: {response}"
            )

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            print(
                f"Erro geral ao processar alteração "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de alterações concluído'
    }
