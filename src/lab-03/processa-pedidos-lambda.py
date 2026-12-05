import json
import os
import boto3

from datetime import datetime, timezone


DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print(f"Evento SQS (pedidos pendentes) recebido: {event}")

    for record in event['Records']:

        pedido_data = {}

        try:

            # Interpretar o evento EventBridge recebido pela SQS
            eventbridge_event = json.loads(record['body'])

            print(
                f"Evento EventBridge recebido via SQS: "
                f"{eventbridge_event}"
            )

            # Extrair os detalhes reais do pedido
            if 'detail' not in eventbridge_event:

                print(
                    f"Erro: Campo 'detail' não encontrado "
                    f"no evento: {eventbridge_event}"
                )

                continue

            pedido_data = eventbridge_event['detail']

            print(f"Processando detalhes do pedido: {pedido_data}")

            pedido_id = pedido_data.get('pedidoId')

            if not pedido_id:

                print(
                    f"Erro: pedidoId não encontrado nos "
                    f"detalhes do evento: {pedido_data}"
                )

                continue

            # Simular a lógica de processamento do pedido
            status_processamento = "PEDIDO_PROCESSADO"

            print(
                f"Lógica de processamento para pedido "
                f"{pedido_id} concluída (simulada)."
            )

            timestamp_atual = datetime.now(
                timezone.utc
            ).isoformat().replace("+00:00", "Z")

            # Preparar os dados para persistência
            item_to_put = {

                'pedidoId': str(pedido_id),

                'clienteId': str(
                    pedido_data.get('clienteId')
                ),

                'itens': pedido_data.get('itens', []),

                'statusPedido': status_processamento,

                'origem': pedido_data.get('origem', 'API'),

                'nomeArquivoOriginal': pedido_data.get(
                    'nomeArquivoOriginal'
                ),

                'timestampCriacaoEvento': eventbridge_event.get(
                    'time',
                    pedido_data.get(
                        'timestamp',
                        timestamp_atual
                    )
                ),

                'timestampProcessamento': timestamp_atual
            }

            # Remover atributos com valor None
            item_final = {
                k: v
                for k, v in item_to_put.items()
                if v is not None
            }

            # Persistir o pedido no DynamoDB
            table.put_item(Item=item_final)

            print(
                f"Pedido {pedido_id} salvo/atualizado "
                f"no DynamoDB com status "
                f"{status_processamento}."
            )

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            pedido_id_para_log = 'N/A'

            if isinstance(pedido_data, dict):

                pedido_id_para_log = pedido_data.get(
                    'pedidoId',
                    'N/A'
                )

            print(
                f"Erro geral ao processar registro "
                f"{record['messageId']} "
                f"(pedidoId: {pedido_id_para_log}): {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de pedidos pendentes concluído'
    }
