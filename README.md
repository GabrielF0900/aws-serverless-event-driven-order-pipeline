# AWS Serverless Event-Driven Order Pipeline

**Diário de bordo · Semana do Desenvolvedor · Escola da Nuvem**

> Quatro laboratórios, dois canais de entrada e uma boa dose de aprendizado. Uma jornada prática de preparação para AWS Certified Developer Associate.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900)
![Event driven](https://img.shields.io/badge/Arquitetura-Event--Driven-7C3AED)
![Documentação](https://img.shields.io/badge/Documentação-v0.5-blue)

[![Arquitetura geral integrada dos quatro laboratórios — AWS Serverless Event-Driven Order Pipeline](./assets/architectures/overview/banner-aws-order-pipeline-v2.png)](./assets/architectures/overview/banner-aws-order-pipeline-v2.png)

*Visão geral da implementação documentada: dois canais de ingestão, seis funções Lambda, cinco filas de trabalho, cinco DLQs e duas tabelas DynamoDB. Clique na imagem para ampliar. A configuração das DLQs não implica comprovação de redirecionamento nos testes.*

## Resumo executivo

| Aspecto | Descrição |
|---|---|
| **O que é** | Pipeline serverless de ingestão, validação e processamento de pedidos, com alteração e cancelamento por eventos. |
| **Problema** | Receber pedidos individuais via HTTP ou em lote via arquivos JSON, sem duplicar a lógica de validação e sem manter o cliente esperando pelo processamento inteiro. |
| **Stack** | Python 3.12 · Boto3 · API Gateway REST · Lambda · SQS FIFO/Standard · EventBridge Classic · S3 · DynamoDB · SNS · IAM · CloudWatch. |
| **Resultado registrado** | Entrada HTTP até publicação de evento, histórico de arquivos e alerta por e-mail, processamento e operações de pedidos registrados nos testes dos quatro laboratórios. |
| **Estado da documentação** | Quatro laboratórios detalhados, com lacunas de evidências registradas. Revisão final de publicação pendente. |

Ambiente educacional na região us-east-1; não é um sistema em produção nem um benchmark de escala. Se você está conhecendo AWS agora, comece pelo [guia de conceitos fundamentais](./docs/conceitos-fundamentais.md). Não precisa decorar todos os nomes de serviços antes de entender a ideia.

## Navegação

| Capítulo | O que construímos | Situação |
|---|---|---|
| [01 — Ingestão via API REST](./labs/lab-01/README.md) | Entrada HTTP, pré-validação, FIFO, validação e publicação de eventos | Documentado |
| [02 — Ingestão de arquivos S3](./labs/lab-02/README.md) | Segunda entrada, normalização, histórico e alerta | Documentado com lacunas registradas |
| [03 — Processamento central](./labs/lab-03/README.md) | Regra, fila de pendentes, Lambda 04 e tabela de pedidos | Documentado com lacunas registradas |
| [04 — Operações e resiliência](./labs/lab-04/README.md) | Cancelamento, alteração e recuperação após falha controlada | Documentado com lacunas registradas |

[Arquitetura](#contexto-e-arquitetura) · [Integração dos capítulos](#integracao) · [Resultados e limites](#resultados-e-limites) · [Organização](#organizacao-e-creditos)

Cada capítulo contém sua própria explicação progressiva, dependências, arquitetura, configurações, evidências, testes e código, com os registros recuperados. Os códigos e imagens são compartilhados por caminhos relativos, sem duplicação.

<a id="contexto-e-arquitetura"></a>

## Arquitetura geral

Imagine uma loja com dois balcões de entrada: um recebe pedidos pela API, outro recebe caixas de arquivos JSON. Em vez de contratar duas equipes para validar a mesma coisa, fazemos os dois canais convergirem para uma única fila. Os pedidos validados seguem para um barramento, que permite acrescentar novos consumidores sem reescrever os produtores.

![Arquitetura geral de referência apresentada pela Escola da Nuvem](./assets/architectures/overview/lab-01-04-arquitetura-completa-serverless.webp)

*Arquitetura de referência fornecida na Escola da Nuvem. A figura mostra o sistema completo; os capítulos destacam as respectivas etapas. Autorização de publicação ainda não verificada.*

A [visão geral integrada em alta resolução](./assets/architectures/overview/banner-aws-order-pipeline-v2.png) está em destaque no início deste README. O desenho abaixo complementa essa visão com o fluxo em Mermaid.

### Como os componentes se conectam

```mermaid
flowchart LR
    subgraph L1["Lab 01 — API e validação"]
        C[Cliente HTTP] --> API[API Gateway REST]
        API --> L01[Lambda 01]
        L01 --> QF[SQS FIFO pedidos]
        QF -. falhas .-> DF[DLQ FIFO]
        QF --> L02[Lambda 02]
        L02 --> EB[EventBridge Classic]
    end
    subgraph L2["Lab 02 — Ingestão S3"]
        S3[S3 JSON] --> QS[SQS Standard arquivos]
        QS -. falhas .-> DS[DLQ Standard]
        QS --> L03[Lambda 03]
        L03 --> H[DynamoDB histórico]
        L03 -->|erro de arquivo ou crítico| SNS[SNS]
        SNS --> E[Email]
    end
    L03 -->|pedidos normalizados| QF
    subgraph L34["Labs 03 e 04 — processamento e operações"]
        P[SQS pendentes] --> LP[Lambda 04]
        P -.-> DP[DLQ pendentes]
        CA[SQS cancelamento] --> LC[Lambda 05]
        CA -.-> DC[DLQ cancelamento]
        AL[SQS alteração] --> LA[Lambda 06]
        AL -.-> DA[DLQ alteração]
        LP --> DB[DynamoDB pedidos]
        LC --> DB
        LA --> DB
    end
    EB -->|NovoPedidoValidado| P
    OP[Operações enviadas pelo console] --> EB
    EB -->|CancelarPedido| CA
    EB -->|AlterarPedido| AL
```

*Diagrama autoral elaborado a partir do fluxo implementado e dos registros dos laboratórios. As setas pontilhadas representam a configuração de isolamento de falhas, não testes concluídos. IAM e CloudWatch são transversais e foram omitidos para facilitar a leitura.*

No desenho original, a função após a FIFO está rotulada como validação de arquivos. No código implementado, ela valida pedidos; a Lambda 03 é quem valida os arquivos. Os diagramas próprios complementam as referências didáticas.

<a id="integracao"></a>

## Uma arquitetura, quatro capítulos

<a id="laboratorio-01"></a>

### 01 · A fundação: entrada pela API

O cliente envia POST /pedidos. A primeira Lambda verifica os campos obrigatórios, envia o pedido à FIFO e responde. A segunda Lambda lê a mensagem, valida os itens e publica NovoPedidoValidado no EventBridge. **O que entregamos ao próximo capítulo:** fila, contrato e barramento reutilizáveis.

[Leia o passo a passo do Lab 01 →](./labs/lab-01/README.md)

<a id="laboratorio-02"></a>

### 02 · Outra entrada, a mesma validação

O S3 guarda o arquivo e avisa a fila Standard. A Lambda 03 baixa o JSON, adapta os pedidos ao formato do Lab 01 e envia à FIFO compartilhada. O DynamoDB registra o resultado do arquivo, e o SNS avisa sobre erros. **O que entregamos:** dois canais convergentes, sem duplicar o consumidor central.

[Leia o passo a passo do Lab 02 →](./labs/lab-02/README.md)

<a id="laboratorios-03-e-04"></a>

### 03 · Do evento ao pedido processado

Uma regra seleciona NovoPedidoValidado, encaminha à fila de pendentes e aciona a Lambda 04 para gravar na tabela de pedidos. **O que entregamos:** registros que podem ser atualizados no capítulo seguinte.

[Leia o passo a passo do Lab 03 →](./labs/lab-03/README.md)

### 04 · O ciclo de vida do pedido

Eventos distintos de cancelamento e alteração são roteados a filas separadas, e as Lambdas atualizam a mesma tabela do Lab 03. Testamos também a recuperação após uma falha controlada. A DLQ está configurada, mas a chegada da mensagem de teste não foi comprovada.

[Leia o passo a passo do Lab 04 →](./labs/lab-04/README.md)

### O que os dois canais de entrada têm em comum?

| Elemento | Entrada API | Entrada por arquivo |
|---|---|---|
| Unidade de entrada | Pedido HTTP | Objeto JSON, possivelmente vários pedidos |
| Primeira função | Lambda 01 | Lambda 03 |
| Buffer inicial | FIFO de pedidos | Standard de notificações |
| Contrato central | pedidoId, clienteId, itens | Mesmo contrato, após normalização |
| Validação central | Lambda 02 | Lambda 02 |
| Evento de saída | NovoPedidoValidado | NovoPedidoValidado |
| Evidência de erro de arquivo | Não se aplica | Histórico DynamoDB + SNS |

A reutilização do pipeline foi o principal aprendizado. A entrada pode mudar sem que o consumidor central tenha de conhecer todos os formatos externos. Isso é desacoplamento por contrato; não é sinônimo de ausência de dependências.

<a id="resultados-e-limites"></a>

## Resultados, limites e melhorias

| Resultado | Evidência disponível | Limite |
|---|---|---|
| API → SQS FIFO | Capturas 020/029 | JSON de resposta e ID, não imagem original do terminal |
| FIFO → Lambda 02 → EventBridge | Captura 030 | Primeiro pedido confirmado; segundo registrado em texto |
| Isolamento de falhas | Configurações 010 (Lab 01) e 006 (Lab 02) | DLQ configurada, não teste comprovado |
| S3 → Lambda 03 | Capturas 031/032/036/037 | Início do processamento; linhas de envio não visíveis |
| Arquivo válido → DynamoDB | Capturas 038/046 | Status do arquivo não garante sucesso de cada pedido |
| Arquivo inválido → DynamoDB/SNS | Capturas 044/045 e histórico | Logs específicos 042/043 indisponíveis |
| Estado final das filas de arquivos | Não recuperado | Não afirmar contagem final |
| Lab 03: roteamento e consumo | Capturas 017/018/020/021 e registros históricos | Lote 10 observado; métricas da regra não recuperadas |
| Lab 03: pedidos API e S3 persistidos | Registros de 04/12; foto 030 posterior | Status original comprovado em texto, não no recorte posterior |
| Lab 04: cancelamento e alteração | Logs e consulta textual de 04/12; capturas de configuração | CANCELADO e ALTERADO confirmados em pedidos distintos |
| Lab 04: recuperação | Resposta API e consulta textual de 04/12 | Dois pedidos processados após restauração; chegada à DLQ não comprovada |
| Lab 04: estado final | Foto 040 de 06/12 | Quatro itens visíveis, status fora do recorte |

### Próximas melhorias — ideias, não entregas realizadas

- **Idempotência:** usar chave de negócio estável e escrita condicional/registro de processamento para controlar reentregas; UUID aleatório e Request ID não deduplicam novas tentativas de negócio.
- **Falhas parciais:** analisar retorno de cada envio FIFO e distinguir sucesso de schema, sucesso de transformação e entrega; relançar ou persistir falhas por pedido, usar partial batch response quando apropriado (considerando ordenação FIFO).
- **Validação de contrato:** rejeitar corpo HTTP que não seja objeto, tipos inesperados, IDs vazios e itens malformados; definir destino para mensagens inválidas sem confundir erro de negócio com falha técnica.
- **Observabilidade:** logs estruturados com correlation ID sem gravar corpo/headers/receipt handles completos, métricas de erros, idade da mensagem, DLQ e alarmes; tracing a avaliar.
- **Segurança:** não retornar detalhes internos de exceção em HTTP 500; revisar autorização da API, escopos de IAM, retenção de logs e dados expostos.
- **Confiabilidade:** dimensionar visibility timeout e retenção da DLQ, avaliar redrive de forma controlada; usar timestamps UTC conscientes de fuso, versionamento e PITR conforme requisitos.
- **Entrega de software:** IaC (SAM/CloudFormation/CDK a avaliar), testes automatizados com mocks/stubs e integração, CI/CD. O repositório atual registra implementação manual; não promete provisionamento reproduzível nem deploy automático.

### Conexão com a preparação AWS Developer Associate

Este exercício ajuda a entender desenvolvimento com SDK, invocação Lambda, integração proxy, processamento de eventos, SQS, deduplicação, políticas IAM, DynamoDB, SNS, monitoramento e investigação de falhas. Não é uma cobertura integral do exame nem uma alegação de aprovação. A melhor parte de aprender é conseguir explicar por que a arquitetura funciona — e reconhecer o que ainda não se sabe.

### Resultados registrados dos Labs 03 e 04

No histórico de 04/12/2026, os testes dos Labs 03 e 04 registraram processamento de pedidos vindos da API e do S3, cancelamento e alteração de pedidos distintos e recuperação da Lambda 04. O Lab 03 tem 23 capturas revisadas e o Lab 04 tem 32, além das arquiteturas, códigos, políticas e testes documentados. Consulte a [revisão integrada](./docs/arquitetura-integrada.md) e os respectivos capítulos. Não confundimos relato de execução com evidência visual já coletada.

<a id="organizacao-e-creditos"></a>

## Organização do repositório

```text
README.md                     # apresentação e navegação
labs/
  lab-01/README.md             # guia detalhado de API REST
  lab-02/README.md             # guia detalhado de S3
  lab-03/README.md             # guia detalhado de processamento central
  lab-04/README.md             # guia detalhado de operações
assets/
  architectures/              # diagramas de referência
  screenshots/lab-01..04/     # capturas numeradas
src/lab-01..04/               # funções Python
policies/lab-01..04/          # políticas documentais
tests/lab-01..04/             # payloads e resultados
docs/                         # conceitos, inventário e roteiros
Oque_Iremos_Fazer_Para_Documentar.md
```

- [Guia para iniciantes](./docs/conceitos-fundamentais.md)
- [Inventário de evidências — Labs 01 e 02](./docs/inventario-evidencias-labs-01-02.md)
- [Inventário de evidências — Lab 03](./docs/inventario-evidencias-lab-03.md)
- [Inventário de evidências — Lab 04](./docs/inventario-evidencias-lab-04.md)
- [Revisão integrada — contratos, recursos e evidências](./docs/arquitetura-integrada.md)
- [Roteiros e documentação complementar](./docs/README.md)
- [Políticas e instruções de sanitização](./policies/README.md)
- [Plano mestre](./Oque_Iremos_Fazer_Para_Documentar.md)

<a id="apendice-codigos"></a>

### Códigos completos

Os códigos integrais estão nos respectivos capítulos, com explicação de cada bloco antes de expandir:

- <a id="codigo-lambda-01"></a> [Lambda 01 — pré-validação](./labs/lab-01/README.md#codigo-lambda-01)
- <a id="codigo-lambda-02"></a> [Lambda 02 — validação](./labs/lab-01/README.md#codigo-lambda-02)
- <a id="codigo-lambda-03"></a> [Lambda 03 — arquivos](./labs/lab-02/README.md#codigo-lambda-03)
- [Lambda 04 — processamento central](./labs/lab-03/README.md#codigo-lambda-04)
- [Lambda 05 — cancelamento](./labs/lab-04/README.md#codigo-lambda-05)
- [Lambda 06 — alteração](./labs/lab-04/README.md#codigo-lambda-06)
- <a id="codigo-politica-sqs"></a> [Política de acesso SQS](./labs/lab-02/README.md#codigo-politica-sqs)

> [!IMPORTANT]
> As capturas são retrospectivas e algumas contêm identificadores, dados pessoais ou recursos de terceiros. Sete originais não são exibidos nos capítulos; permanecem no Git desde o push inicial. A revisão de privacidade dos arquivos e do histórico, bem como a autorização de publicação dos diagramas da escola, ainda estão pendentes. Não utilize os endpoints do sandbox como ambiente de testes público.

Projeto desenvolvido por Gabriel Falcão durante a Semana do Desenvolvedor da Escola da Nuvem. Agradeço à equipe e professores da escola pelo ambiente de aprendizado e pelos exercícios. Códigos são as versões registradas pelo aluno; não são apresentados como software de produção. O material didático e os diagramas fornecidos pela escola não são de autoria do aluno; a publicação e a reutilização de materiais de terceiros dependem das permissões aplicáveis. Esta documentação é um relato técnico próprio, com analogias e explicações elaboradas a partir do trabalho realizado.

Se você chegou até aqui, obrigado por acompanhar o diário de bordo! Se encontrar um erro técnico ou uma melhoria possível, a sugestão é bem-vinda. A nuvem tem bastante espaço — inclusive para aprender com os erros. ☁️

**Versão documental 0.5 · 06/12/2026 — quatro laboratórios documentados.** 120 capturas numeradas, quatro diagramas de referência e seis funções Python preservadas. A revisão final de publicação (v1.0) permanece pendente; nenhuma lacuna foi preenchida com evidência inventada.
