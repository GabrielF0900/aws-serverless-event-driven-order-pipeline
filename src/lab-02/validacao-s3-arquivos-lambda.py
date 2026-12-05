import json
import os
import boto3
from datetime import datetime
import urllib.parse
import uuid


# Variáveis de ambiente

DYNAMODB_TABLE_NAME = os.environ['DYNAMODB_TABLE_NAME']
SNS_TOPIC_ARN = os.environ['SNS_TOPIC_ARN']
SQS_FIFO_PEDIDOS_URL = os.environ['SQS_FIFO_PEDIDOS_URL']


# Clientes AWS

s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
sns = boto3.client('sns')
sqs = boto3.client('sqs')

table = dynamodb.Table(DYNAMODB_TABLE_NAME)


def lambda_handler(event, context):

    print(f"Evento SQS (arquivos) recebido: {event}")

    for record in event['Records']:

        s3_event_message_body = record['body']

        object_key = None
        bucket_name = None

        try:

            s3_event_message = json.loads(
                s3_event_message_body
            )

            if (
                'Message' in s3_event_message
                and isinstance(s3_event_message['Message'], str)
            ):
                s3_notification = json.loads(
                    s3_event_message['Message']
                )
            else:
                s3_notification = s3_event_message

            # Ignorar evento de teste enviado pelo S3

            if s3_notification.get('Event') == 's3:TestEvent':
                print("Evento de teste do S3 recebido.")
                continue

            for s3_record in s3_notification['Records']:

                bucket_name = s3_record['s3']['bucket']['name']

                object_key_encoded = (
                    s3_record['s3']['object']['key']
                )

                object_key = urllib.parse.unquote_plus(
                    object_key_encoded
                )

                print(
                    f"Processando arquivo: "
                    f"s3://{bucket_name}/{object_key}"
                )

                # Download do arquivo S3

                s3_object = s3.get_object(
                    Bucket=bucket_name,
                    Key=object_key
                )

                file_content = (
                    s3_object['Body'].read().decode('utf-8')
                )

                status_validacao_arquivo = (
                    "ERRO_VALIDACAO_ARQUIVO"
                )

                detalhes_erro_arquivo = (
                    "Conteúdo do arquivo não é JSON válido."
                )

                arquivo_data = None

                try:

                    arquivo_data = json.loads(file_content)

                    # Validar schema do arquivo

                    if (
                        isinstance(arquivo_data, dict)
                        and 'lista_pedidos' in arquivo_data
                        and isinstance(
                            arquivo_data['lista_pedidos'], list
                        )
                    ):

                        status_validacao_arquivo = (
                            "ARQUIVO_VALIDADO"
                        )

                        detalhes_erro_arquivo = None

                        print(
                            f"Schema do arquivo "
                            f"{object_key} validado."
                        )

                        # Extrair pedidos

                        for pedido_item in (
                            arquivo_data['lista_pedidos']
                        ):

                            if (
                                not isinstance(pedido_item, dict)
                                or 'id_pedido_arquivo'
                                not in pedido_item
                                or 'id_cliente_arquivo'
                                not in pedido_item
                            ):

                                print(
                                    f"Pedido inválido no arquivo "
                                    f"{object_key}: {pedido_item}. "
                                    "Campos obrigatórios ausentes."
                                )

                                continue

                            # Transformar pedido para o
                            # padrão do Laboratório 01

                            pedido_formatado = {

                                'pedidoId': str(
                                    pedido_item.get(
                                        'id_pedido_arquivo'
                                    )
                                ),

                                'clienteId': str(
                                    pedido_item.get(
                                        'id_cliente_arquivo'
                                    )
                                ),

                                'itens': pedido_item.get(
                                    'itens_pedido_arquivo', []
                                ),

                                'origem': 'S3_FILE',

                                'nomeArquivoOriginal': object_key,

                                'timestamp_extracao_arquivo':
                                    datetime.utcnow().isoformat()
                                    + "Z"
                            }

                            try:

                                deduplication_id = (
                                    f"{object_key}-"
                                    f"{pedido_formatado['pedidoId']}-"
                                    f"{uuid.uuid4()}"
                                )

                                # Enviar para a FIFO do Lab 01

                                sqs.send_message(

                                    QueueUrl=SQS_FIFO_PEDIDOS_URL,

                                    MessageBody=json.dumps(
                                        pedido_formatado
                                    ),

                                    MessageGroupId=str(
                                        pedido_formatado['pedidoId']
                                    ),

                                    MessageDeduplicationId=(
                                        deduplication_id
                                    )
                                )

                                print(
                                    f"Pedido "
                                    f"{pedido_formatado['pedidoId']} "
                                    f"do arquivo {object_key} "
                                    "enviado para SQS FIFO Pedidos."
                                )

                            except Exception as sqs_e:

                                print(
                                    f"Erro ao enviar pedido do "
                                    f"arquivo {object_key} "
                                    f"para SQS FIFO: {str(sqs_e)}"
                                )

                    else:

                        detalhes_erro_arquivo = (
                            "Schema do arquivo inválido. "
                            "Esperada chave 'lista_pedidos' "
                            "contendo uma lista."
                        )

                        print(detalhes_erro_arquivo)

                except json.JSONDecodeError as je:

                    print(
                        f"Arquivo {object_key} não é "
                        f"um JSON válido: {str(je)}"
                    )

                # Registrar resultado no DynamoDB

                item_to_put = {

                    'nomeArquivo': object_key,

                    'timestamp':
                        datetime.utcnow().isoformat() + "Z",

                    'statusValidacao':
                        status_validacao_arquivo,

                    'bucket': bucket_name
                }

                if detalhes_erro_arquivo:

                    item_to_put['detalhesErro'] = (
                        detalhes_erro_arquivo
                    )

                table.put_item(Item=item_to_put)

                # Notificar via SNS em caso de arquivo inválido

                if (
                    status_validacao_arquivo
                    != "ARQUIVO_VALIDADO"
                ):

                    message_sns = (
                        f"Erro de validação no ARQUIVO: "
                        f"{object_key} do bucket "
                        f"{bucket_name}.\n"
                    )

                    message_sns += (
                        f"Status: "
                        f"{status_validacao_arquivo}\n"
                    )

                    if detalhes_erro_arquivo:

                        message_sns += (
                            f"Detalhes: "
                            f"{detalhes_erro_arquivo}"
                        )

                    sns.publish(

                        TopicArn=SNS_TOPIC_ARN,

                        Message=message_sns,

                        Subject=(
                            "Erro de Validação de ARQUIVO S3 - "
                            f"{object_key}"
                        )
                    )

                    print(
                        "Notificação de erro de ARQUIVO "
                        f"enviada para SNS para {object_key}"
                    )

        except Exception as e:

            err_msg = (
                "Erro crítico ao processar SQS record "
                f"(body: {s3_event_message_body}): {str(e)}"
            )

            if object_key:

                err_msg = (
                    "Erro crítico ao processar SQS record "
                    f"para arquivo {object_key} "
                    f"(body: {s3_event_message_body}): {str(e)}"
                )

            print(err_msg)

            try:

                sns.publish(

                    TopicArn=SNS_TOPIC_ARN,

                    Message=err_msg,

                    Subject=(
                        "Erro Crítico no Processamento "
                        "de Arquivo S3"
                    )
                )

            except Exception as sns_e:

                print(
                    "Falha ao enviar notificação SNS "
                    f"sobre erro crítico: {str(sns_e)}"
                )

            raise e

    return {

        'statusCode': 200,

        'body': (
            'Processamento de arquivos S3 '
            'e envio de pedidos concluído'
        )
    }
