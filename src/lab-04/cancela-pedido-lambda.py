import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print("Evento SQS de cancelamento recebido.")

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

            if not pedido_id:

                print("Erro: pedidoId não encontrado.")

                continue

            print(
                f"Processando cancelamento "
                f"para pedido: {pedido_id}"
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            response = table.update_item(

                Key={
                    'pedidoId': str(pedido_id)
                },

                UpdateExpression=(
                    "SET statusPedido = :status, "
                    "timestampAtualizacao = :ts"
                ),

                ConditionExpression=(
                    "attribute_exists(pedidoId)"
                ),

                ExpressionAttributeValues={
                    ':status': 'CANCELADO',
                    ':ts': timestamp_atual
                },

                ReturnValues="UPDATED_NEW"
            )

            print(
                f"Pedido {pedido_id} atualizado "
                f"para CANCELADO. "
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
                f"Erro geral ao processar cancelamento "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de cancelamentos concluído'
    }
