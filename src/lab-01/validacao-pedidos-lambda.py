import json
import os
import boto3

from datetime import datetime

EVENT_BUS_NAME = os.environ['EVENT_BUS_NAME']

event_bridge = boto3.client('events')


def lambda_handler(event, context):

    print(f"Evento SQS recebido: {event}")

    for record in event['Records']:

        try:

            pedido_data_str = record['body']
            pedido_data = json.loads(pedido_data_str)

            print(f"Processando pedido do SQS: {pedido_data}")

            if (
                not pedido_data.get('itens')
                or not isinstance(pedido_data.get('itens'), list)
                or len(pedido_data.get('itens')) == 0
            ):

                print(
                    f"Erro de validacao: Pedido "
                    f"{pedido_data.get('pedidoId')} "
                    "nao possui itens validos."
                )

                continue

            print(
                f"Pedido {pedido_data.get('pedidoId')} "
                "validado com sucesso."
            )

            if 'timestamp' not in pedido_data:
                pedido_data['timestamp'] = (
                    datetime.utcnow().isoformat() + "Z"
                )

            response = event_bridge.put_events(
                Entries=[
                    {
                        'Source': 'lab.aula1.pedidos.validacao',
                        'DetailType': 'NovoPedidoValidado',
                        'Detail': json.dumps(pedido_data),
                        'EventBusName': EVENT_BUS_NAME
                    }
                ]
            )

            if response.get('FailedEntryCount', 0) > 0:
                raise RuntimeError(
                    f"Falha ao publicar evento: {response}"
                )

            print(f"Evento publicado no EventBridge: {response}")

        except json.JSONDecodeError as je:

            print(
                f"Erro de JSON ao processar registro "
                f"{record['messageId']}: {str(je)}"
            )

            raise

        except Exception as e:

            print(
                f"Erro geral ao processar registro "
                f"{record['messageId']}: {str(e)}"
            )

            raise

    return {
        'statusCode': 200,
        'body': 'Processamento de mensagens SQS concluído'
    }
