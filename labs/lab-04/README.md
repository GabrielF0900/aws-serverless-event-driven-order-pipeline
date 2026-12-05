# Laboratório 04 — Alteração, cancelamento e resiliência

> Capítulo 4 de 4 · execução em 04/12/2026 · documentação detalhada pendente

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 03](../lab-03/README.md)

## O que muda na arquitetura?

Um pedido não termina necessariamente quando é registrado: pode precisar de alteração ou cancelamento. Neste capítulo, duas regras do barramento compartilhado roteiam eventos diferentes a filas independentes. As Lambdas 05 e 06 atualizam os registros na tabela do Lab 03.

```mermaid
flowchart LR
    EB[EventBridge Classic] -->|CancelarPedido| RC[Regra cancelamento]
    EB -->|AlterarPedido| RA[Regra alteração]
    RC --> QC[SQS cancelamento]
    RA --> QA[SQS alteração]
    QC --> LC[Lambda 05]
    QA --> LA[Lambda 06]
    QC -. falhas .-> DC[DLQ cancelamento]
    QA -. falhas .-> DA[DLQ alteração]
    LC --> DB[DynamoDB pedidos Lab 03]
    LA --> DB
```

## Dependências e entregas

| Recurso | Origem | Função |
|---|---|---|
| EventBridge Classic | Lab 01 | Entrada de eventos de operações |
| DynamoDB de pedidos | Lab 03 | Registros existentes para atualização |
| Duas regras de roteamento | Lab 04 | Selecionar CancelarPedido ou AlterarPedido |
| Duas filas Standard e duas DLQs | Lab 04 | Separar os fluxos e falhas |
| Lambdas 05 e 06 | Lab 04 | Atualizar pedidos e seus status |

## Resultados já registrados

O histórico registra um pedido CANCELADO, outro ALTERADO e um novo pedido PEDIDO_PROCESSADO depois da restauração do código da Lambda 04. O pedido utilizado na falha intencional também foi processado após a restauração. Isso demonstra recuperação do fluxo, mas **não comprova que a mensagem chegou à DLQ**. Não atribuímos esse resultado ao teste de redirecionamento.

O passo a passo, configurações, códigos, evidências e troubleshooting completos ainda serão incorporados. Não há capturas do Lab 04 no repositório nesta versão.

## Estrutura pronta para completar

- [Arquitetura](../../assets/architectures/lab-04/)
- [Capturas](../../assets/screenshots/lab-04/)
- [Código](../../src/lab-04/)
- [Políticas](../../policies/lab-04/)
- [Testes](../../tests/lab-04/)

## Fechamento da jornada

Os quatro capítulos formam um único sistema. Depois de documentar este laboratório, faremos a revisão integrada dos fluxos, dos resultados, das limitações e das melhorias propostas.



---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [← Lab 03](../lab-03/README.md)
