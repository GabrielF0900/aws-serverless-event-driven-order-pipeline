# Laboratório 03 — Processamento central de pedidos

> Capítulo 3 de 4 · execução em 04/12/2026 · documentação detalhada pendente

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 02](../lab-02/README.md) · [Lab 04 →](../lab-04/README.md)

## O que muda na arquitetura?

Os Labs 01 e 02 recebem pedidos de duas formas diferentes e publicam o fato NovoPedidoValidado. Agora precisamos transformar esse evento em um registro de pedido processado. Uma regra do EventBridge encaminha o evento correspondente à fila de pedidos pendentes; a Lambda 04 consome a fila e grava o pedido no DynamoDB.

```mermaid
flowchart LR
    A[Lab 01 API] --> EB[EventBridge Classic]
    B[Lab 02 S3] --> EB
    EB -->|NovoPedidoValidado| R[Regra]
    R --> Q[SQS Standard pendentes]
    Q --> L[Lambda 04]
    Q -. falhas .-> D[DLQ Standard]
    L --> T[DynamoDB pedidos]
```

*Diagrama resumido do fluxo registrado; as duas entradas utilizam a FIFO e a Lambda 02 compartilhadas, omitidas neste desenho.*

## Dependências e entregas

| Recurso | Origem | Função |
|---|---|---|
| FIFO, Lambda 02, barramento Classic | Lab 01 | Validação e publicação |
| Canal S3 | Lab 02 | Segunda origem dos pedidos |
| Regra NovoPedidoValidado | Lab 03 | Filtrar e encaminhar o evento |
| SQS de pendentes e DLQ | Lab 03 | Armazenar trabalho e isolar falhas persistentes |
| Lambda 04 | Lab 03 | Processamento simulado e gravação |
| DynamoDB de pedidos | Lab 03 | Armazenar pedidos processados, base do Lab 04 |

## Resultados já registrados

O histórico da execução registra dois pedidos de origens diferentes (API e S3) com status PEDIDO_PROCESSADO. A documentação detalhada, os logs individuais, as configurações, as políticas e o código serão incorporados neste capítulo na próxima etapa. Não há capturas do Lab 03 no repositório nesta versão; não confundir o resumo do histórico com uma fotografia já disponível.

## Estrutura pronta para completar

- [Arquitetura](../../assets/architectures/lab-03/)
- [Capturas](../../assets/screenshots/lab-03/)
- [Código](../../src/lab-03/)
- [Políticas](../../policies/lab-03/)
- [Testes](../../tests/lab-03/)

Quando coletarmos as evidências disponíveis, acrescentaremos explicação dos serviços, passos no console, interpretação das imagens, código comentado no texto e apêndice recolhível, testes e aprendizados. O que estiver indisponível será identificado, não recriado.

## Próximo capítulo

A tabela criada aqui será reutilizada pelo Lab 04 para atualizar o estado e os itens dos pedidos. Não é necessário criar outra tabela para cada operação.



---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 02](../lab-02/README.md) · [Lab 04 →](../lab-04/README.md)
