# AWS Serverless Event-Driven Order Pipeline

**Diário de bordo · Semana do Desenvolvedor · Escola da Nuvem**

> Quatro laboratórios, dois canais de entrada e uma boa dose de aprendizado. Uma jornada prática na Semana do Desenvolvedor da Escola da Nuvem, na preparação para AWS Certified Developer Associate.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-Serverless-FF9900)
![Event driven](https://img.shields.io/badge/Arquitetura-Event--Driven-7C3AED)
![Documentação](https://img.shields.io/badge/Documentação-v0.3.2-blue)

## Resumo executivo

| Aspecto | Descrição |
|---|---|
| **O que é** | Pipeline serverless de ingestão, validação e processamento assíncrono de pedidos, construído em quatro laboratórios complementares. |
| **Problema** | Receber pedidos tanto por API REST quanto por arquivos JSON, sem exigir que o cliente espere todas as etapas de processamento e sem duplicar a lógica central de validação. |
| **Stack dos Labs 01 e 02** | Python 3.12 · Boto3 · API Gateway REST · AWS Lambda · Amazon SQS FIFO/Standard · EventBridge Classic · S3 · DynamoDB · SNS · IAM · CloudWatch. |
| **Resultado comprovado** | POST recebido e enfileirado; primeiro pedido rastreado até a publicação bem-sucedida no EventBridge; arquivo válido registrado no DynamoDB; arquivo de schema inválido registrado e notificado por e-mail. |
| **Estado** | Labs 01 e 02 documentados nesta versão; Labs 03 e 04 implementados e com evidências de testes registradas no histórico, documentação detalhada pendente de coleta. Redirecionamento efetivo para DLQ não comprovado. |

Não é um sistema em produção, nem um benchmark de escala. É um laboratório educacional em sandbox, na região us-east-1. O objetivo é aprender a construir, investigar e explicar integrações reais — inclusive quando elas resolvem não colaborar. 😄

## Navegação

| Laboratório | Escopo | Situação documental |
|---|---|---|
| [01](#laboratorio-01) | API REST e publicação de eventos | Documentado |
| [02](#laboratorio-02) | Arquivos S3, histórico e alertas | Documentado com lacunas registradas |
| [03 e 04](#laboratorios-03-e-04) | Processamento, alterações e cancelamento | Documentação detalhada pendente |

- [Contexto e arquitetura](#contexto-e-arquitetura)
- [Laboratório 01 — Ingestão via API REST](#laboratorio-01)
- [Laboratório 02 — Ingestão via S3](#laboratorio-02)
- [Laboratórios 03 e 04 — Próximas seções](#laboratorios-03-e-04)
- [Resultados, limites e melhorias](#resultados-e-limites)
- [Organização e créditos](#organizacao-e-creditos)
- [Apêndice — Códigos completos](#apendice-codigos)

<a id="contexto-e-arquitetura"></a>

## Contexto e arquitetura

A ideia é parecida com uma central de pedidos: alguns chegam individualmente pelo balcão (API); outros chegam em lotes, numa caixa de arquivos (S3). Em vez de criar dois departamentos completos para fazer a mesma validação, construímos dois pontos de entrada que convergem para a mesma fila de pedidos.

No primeiro laboratório, montamos a entrada HTTP e a validação assíncrona. No segundo, adicionamos a ingestão de objetos, o histórico de arquivos e alertas. Os dois canais convergem na FIFO. A partir do EventBridge, os laboratórios seguintes estendem o sistema com processamento central e operações de alteração/cancelamento.

### Se você está chegando agora na AWS, comece por aqui

Não precisa conhecer todos os serviços para acompanhar este projeto. Pense primeiro em uma loja: recebemos pedidos, conferimos os dados, guardamos o trabalho até alguém poder executá-lo e avisamos outros setores quando algo acontece. Cada serviço tem uma responsabilidade nessa história.

| Serviço ou termo | Explicação simples | Onde aparece |
|---|---|---|
| Região (us-east-1) | Localidade da infraestrutura AWS utilizada. | Recursos regionais dos laboratórios. |
| Sandbox | Conta de aprendizado com permissões e recursos limitados. | Ambiente usado nas aulas. |
| API Gateway | Porta HTTP para receber pedidos. | Lab 01. |
| Lambda | Executa uma função quando é chamada. | Labs 01 e 02. |
| SQS | Guarda mensagens até o consumidor poder trabalhar. | Ambos. |
| EventBridge | Recebe e roteia fatos da aplicação por regras. | Lab 01 e etapas seguintes. |
| S3 | Armazena arquivos como objetos. | Lab 02. |
| DynamoDB | Banco de dados gerenciado para consultar registros. | Lab 02. |
| SNS | Distribui notificações aos assinantes. | Lab 02. |
| IAM | Controla quem pode realizar quais operações. | Ambos. |
| CloudWatch Logs | Guarda registros que ajudam a acompanhar execuções. | Ambos. |
| Boto3 | SDK para chamar APIs da AWS a partir de Python. | As três funções. |

Um **evento** é uma informação sobre algo que aconteceu; uma **mensagem** carrega dados para processamento. **Síncrono** significa que o chamador aguarda a resposta da operação; **assíncrono** significa que o processamento pode acontecer depois, sem manter o cliente esperando por todo o fluxo. Nesta arquitetura, o POST recebe uma confirmação de enfileiramento e os passos seguintes acontecem de forma assíncrona.

A proposta de leitura é: entenda o desenho, conheça o serviço, acompanhe a configuração, observe as capturas e só depois leia o código completo. Não é um tutorial de implantação automatizada: é uma reconstrução didática dos passos registrados no ambiente educacional, com os nomes e parâmetros que efetivamente utilizamos. Para reproduzir em outra conta, será necessário adaptar recursos, permissões, custos e endpoints.

### Visão geral — evolução dos quatro laboratórios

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
    subgraph L34["Labs 03 e 04 — documentação pendente"]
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
    EB -->|CancelarPedido| CA
    EB -->|AlterarPedido| AL
```

*Diagrama autoral elaborado a partir do fluxo implementado e dos registros dos laboratórios. As setas pontilhadas representam a configuração de isolamento de falhas, não testes concluídos. IAM e CloudWatch são transversais e foram omitidos para facilitar a leitura.*

As duas imagens de referência da arquitetura geral apresentadas na Escola da Nuvem estão incorporadas no início dos respectivos laboratórios, por solicitação do autor do repositório, com atribuição à escola. Ambas mostram o projeto completo. Os diagramas Mermaid complementam as referências e isolam os componentes de cada etapa. No diagrama original, a Lambda após a FIFO aparece rotulada como validação de arquivos; no código implementado, ela valida **pedidos**. A validação de arquivos é a Lambda 03. As referências didáticas não são de autoria do aluno; a autorização de publicação deve ser verificada.

### Como ler as evidências

Cada figura tem um identificador estável, por exemplo **01.029**, correspondente ao arquivo `lab-01-029-...`. As evidências aparecem diretamente abaixo da explicação técnica de cada etapa, em uma coluna, com legenda. As 65 capturas estão organizadas por laboratório; 59 são incorporadas diretamente neste README. Seis originais contendo e-mail, link de cancelamento ou nomes de outros alunos ficam descritos, mas não são exibidos até revisão de privacidade.

> [!NOTE]
> Algumas telas foram capturadas retrospectivamente em 05/12/2026 e já mostram recursos dos laboratórios posteriores. Uma configuração de DLQ não demonstra um teste de redirecionamento bem-sucedido. As lacunas estão registradas no [inventário de evidências](./docs/inventario-evidencias-labs-01-02.md).

> [!IMPORTANT]
> Os originais enviados ao repositório não foram alterados. Identificadores de sandbox, endpoints e metadados podem aparecer nas capturas; a revisão de exposição dos arquivos e do histórico Git ainda está pendente. Não use os endpoints do laboratório como ambiente de testes público.

<a id="laboratorio-01"></a>

## 01 · Laboratório 01 — Ingestão via API REST

### Arquitetura apresentada no Laboratório 01

![Arquitetura de referência apresentada no primeiro laboratório](./assets/architectures/overview/lab-01-04-arquitetura-completa-serverless.webp)

*Figura A.01 — Diagrama de referência da Escola da Nuvem apresentado no Lab 01. Ele mostra o projeto completo; nesta etapa, acompanhe a parte que vai do cliente HTTP até o barramento EventBridge.*

**Como ler esse desenho:** comece no computador à esquerda. A seta leva ao API Gateway, depois à Lambda de pré-validação, à SQS FIFO e à Lambda de validação de pedidos. A publicação termina no barramento neste laboratório. A DLQ é a saída de isolamento de falhas da FIFO. Os componentes inferiores (S3) e à direita (processamento e operações) pertencem aos laboratórios seguintes. Vamos construindo o mapa por partes, sem precisar entender toda a cidade no primeiro dia.

**03/12/2026 · primeira etapa.**

O cliente envia uma solicitação POST. Uma Lambda valida o mínimo necessário e entrega o trabalho à SQS FIFO. Outra Lambda consome, valida os itens e publica um evento de negócio. O cliente recebe a confirmação de enfileiramento, não uma promessa de que o pedido já foi processado. É a diferença entre pegar uma senha no atendimento e sair de lá com o problema resolvido.

```mermaid
flowchart LR
    A[Cliente HTTP] -->|POST /pedidos| B[API Gateway REST]
    B --> C[Lambda pré-validação]
    C -->|SendMessage| D[SQS FIFO pedidos]
    D -->|polling| E[Lambda validação]
    E -->|PutEvents| F[EventBridge Classic]
    D -. limite de recebimentos .-> G[DLQ FIFO]
    C -. logs .-> H[CloudWatch Logs]
    E -. logs .-> H
```

### 1.1 A base de segurança: IAM

Antes de pedir à Lambda para sair trabalhando, é necessário dar a ela as permissões apropriadas. Uma role é o crachá; a trust policy diz quem pode usá-lo e as permission policies dizem quais portas ele abre. Não confundir os dois é uma pequena vitória para a paz de espírito de quem depura `AccessDenied`.

| Role | Permissões associadas |
|---|---|
| `lambda-prevalidacao-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSSendMessageToPedidosFIFO-gabrielfalcao |
| `lambda-validacao-pedidos-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSReadEventBridgePutPolicy-gabrielfalcao |

A primeira só envia mensagens à fila de pedidos. A segunda consome mensagens (ReceiveMessage, DeleteMessage e GetQueueAttributes) e publica eventos no barramento específico (events:PutEvents). Ambas possuem a política gerenciada para logs. Não configuramos chaves de acesso estáticas no handler: Boto3 usa as credenciais temporárias da role.

Políticas de referência com ID de conta substituído: [envio FIFO](./policies/lab-01/sqs-send-message.json) · [consumo e publicação](./policies/lab-01/sqs-read-eventbridge-put.json). Os originais foram consultados nas fotos 002 e 005; estes JSONs são referências documentais e exigem adaptação antes do uso.

#### Antes de começar: o que é IAM?

Imagine que a Lambda é uma pessoa que acaba de ser contratada para trabalhar em um depósito. Ela precisa de autorização para entrar, deixar uma caixa ou retirar uma caixa. Não faz sentido entregar a chave de todas as salas a alguém que só precisa depositar pedidos.

IAM (Identity and Access Management) é o serviço que controla identidades e permissões na AWS. Uma **role** é uma identidade que pode ser assumida temporariamente por um serviço. Uma **policy** é um documento JSON que define o que essa identidade pode fazer. A **trust policy** identifica quem pode assumir a role. O STS (Security Token Service) fornece as credenciais temporárias usadas durante essa execução.

#### Como configurei, passo a passo

1. No console, entrei em IAM → Funções → Criar função. IAM é global, embora as Lambdas e filas estejam em us-east-1.
2. Escolhi o serviço Lambda como entidade confiável. Isso permite que a AWS execute a função com a identidade criada, sem colocar uma chave de acesso no código.
3. Criei duas roles separadas: uma para a Lambda que recebe o pedido da API e outra para a Lambda que o lê da fila.
4. Associei AWSLambdaBasicExecutionRole às duas. Essa política gerenciada concede as ações de CloudWatch Logs usadas para criar grupos/fluxos e gravar mensagens de log.
5. Acrescentei as políticas específicas em linha (inline), isto é, vinculadas diretamente à respectiva role. Seus recursos são as filas e o barramento reais do projeto.
6. Conferi Relações de confiança e, posteriormente, associei cada role à sua Lambda.

**Como ler as permissões das fotos 002 e 005:**

| Campo ou ação | O que significa e por que está aqui |
|---|---|
| Version | Versão da linguagem da política IAM, não a data de criação do recurso. |
| Effect: Allow | Permite as ações declaradas, respeitando outras políticas e restrições da conta. |
| Action | Operação que a identidade pode solicitar. |
| Resource | ARN (Amazon Resource Name), identificador do recurso ao qual a ação se aplica. |
| sqs:SendMessage | A primeira Lambda deposita o pedido na fila; não precisa ler pedidos. |
| sqs:ReceiveMessage | O mapeamento da segunda Lambda precisa receber mensagens. |
| sqs:DeleteMessage | Permite remover a mensagem após processamento bem-sucedido. |
| sqs:GetQueueAttributes | Permite consultar propriedades necessárias à integração. |
| events:PutEvents | A segunda Lambda publica o resultado no barramento personalizado. |

**Por que começar por IAM?** Porque criar a função primeiro não resolve o acesso aos outros serviços. Ela pode existir e até executar, mas falhar com AccessDenied assim que tentar falar com a fila. Foi justamente uma falta de permissão de consumo que apareceu durante o laboratório. A ideia do menor privilégio é conceder apenas as ações necessárias nos recursos necessários, em vez de entregar acesso administrativo e torcer para dar certo.

As capturas seguintes mostram a identidade, as políticas e a relação de confiança. Compare os dois conjuntos: o produtor e o consumidor não têm o mesmo trabalho.

#### Evidências — IAM — cada Lambda com seu crachá

**Figura 01.001 — Role de pré-validação**

![Figura 01.001 — Role de pré-validação](./assets/screenshots/lab-01/lab-01-001-iam-role-prevalidacao.png)

*Role de pré-validação criada em 03/12 às 11:53 BRT; duas políticas, a gerenciada de logs e a inline de envio. Separa a identidade do produtor da identidade do consumidor.*

**Figura 01.002 — Política de envio à FIFO**

![Figura 01.002 — Política de envio à FIFO](./assets/screenshots/lab-01/lab-01-002-iam-policy-sqs-send-message.png)

*Política SQSSendMessageToPedidosFIFO: permite exclusivamente sqs:SendMessage na FIFO principal. O produtor não precisa receber ou excluir mensagens.*

**Figura 01.003 — Relação de confiança da pré-validação**

![Figura 01.003 — Relação de confiança da pré-validação](./assets/screenshots/lab-01/lab-01-003-iam-trust-lambda-prevalidacao.png)

*Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole. Identifica quem assume a role; não concede acesso a filas por si só.*

**Figura 01.004 — Role de validação**

![Figura 01.004 — Role de validação](./assets/screenshots/lab-01/lab-01-004-iam-role-validacao-pedidos.png)

*Role da validação criada às 11:54 BRT; política de logs e política inline de consumo/publicação. A função tem uma responsabilidade diferente da pré-validação.*

**Figura 01.005 — Política de consumo SQS e publicação EventBridge**

![Figura 01.005 — Política de consumo SQS e publicação EventBridge](./assets/screenshots/lab-01/lab-01-005-iam-policy-sqs-eventbridge.png)

*SQSReadEventBridgePutPolicy: ReceiveMessage, DeleteMessage e GetQueueAttributes na FIFO, mais events:PutEvents no barramento. Corrige a falta de permissão do gatilho.*

**Figura 01.006 — Relação de confiança da validação**

![Figura 01.006 — Relação de confiança da validação](./assets/screenshots/lab-01/lab-01-006-iam-trust-lambda-validacao.png)

*Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS.*



### 1.2 As filas FIFO e a DLQ

Criei `pedidos-fifo-queue-gabrielfalcao.fifo` e `pedidos-fifo-dlq-gabrielfalcao.fifo`, ambas FIFO com SSE-SQS. A primeira é a fila de pedidos e a segunda recebe mensagens que não puderam ser processadas dentro da política de recebimentos.

| Configuração observada na fila principal | Valor |
|---|---|
| Visibility Timeout | 30 s |
| Retenção | 4 dias |
| Atraso de entrega | 0 s |
| Tempo de espera de recebimento da fila | 0 s |
| Tamanho máximo | 1024 KiB |
| Deduplicação baseada em conteúdo | Desabilitada |
| Alto throughput | Desabilitado |
| Escopo de deduplicação / throughput | Por fila |
| DLQ | FIFO de pedidos |
| Máximo de recebimentos | 3 |

O Visibility Timeout não é o tempo de retenção: ele deixa uma mensagem temporariamente invisível para outros consumidores após o recebimento. Se a função falha e a mensagem não é removida, ela pode voltar a ficar disponível. O limite de recebimentos permite isolar falhas persistentes; isso não substitui uma estratégia de investigação e redrive.

A ordenação FIFO ocorre por grupo de mensagens, não globalmente entre todos os pedidos. Usamos o ID do pedido como MessageGroupId. O ID de deduplicação precisa ser enviado porque a deduplicação por conteúdo foi desativada. Ainda assim, uma FIFO não torna toda a aplicação magicamente idempotente.

#### O que é uma fila de mensagens, afinal?

Imagine uma lanchonete: quem recebe o pedido entrega uma comanda para a cozinha. O cliente não precisa entrar na cozinha para acompanhar cada passo. A fila funciona como essa pilha de comandas. SQS (Simple Queue Service) armazena mensagens enquanto o consumidor não está pronto para processá-las. O produtor e o consumidor podem trabalhar em ritmos diferentes.

Sem a fila, a Lambda de entrada teria que esperar a validação seguinte e lidar diretamente com suas falhas. Com a fila, ela consegue confirmar que recebeu o trabalho, enquanto a segunda Lambda processa depois. Isso é **desacoplamento**. Não significa que nunca haverá falha: significa que o produtor não precisa invocar diretamente o consumidor.

FIFO significa First In, First Out. No nosso caso, a ordem é preservada dentro de cada grupo identificado pelo pedido. Diferentes grupos podem ser processados independentemente. A Standard, que veremos no Lab 02, tem outra proposta: entrega pelo menos uma vez e ordenação de melhor esforço.

#### Como configurei

1. Entrei em Amazon SQS → Filas → Criar fila. Selecionei FIFO para a DLQ primeiro, pois a fila principal precisaria referenciá-la. O sufixo .fifo faz parte dos nomes de filas FIFO.
2. Criei pedidos-fifo-dlq-gabrielfalcao.fifo. A sigla DLQ (Dead-letter Queue) designa a fila que recebe mensagens que ultrapassaram o limite de recebimentos da fila de origem.
3. Criei a FIFO principal pedidos-fifo-queue-gabrielfalcao.fifo, com criptografia SSE-SQS.
4. Ajustei as propriedades da fila principal conforme a tabela observada acima. A deduplicação por conteúdo ficou desabilitada: nosso código fornece o ID de deduplicação.
5. Na seção de fila de mensagens mortas, associei a DLQ FIFO e configurei três recebimentos máximos.
6. Conferi as filas, suas propriedades e os identificadores que seriam usados nas políticas e variáveis de ambiente.

| Configuração | Tradução para a prática |
|---|---|
| SSE-SQS | Criptografia dos dados armazenados na fila, gerenciada pelo próprio SQS. |
| Visibility Timeout: 30 s | Depois de receber a mensagem, o consumidor tem uma janela de invisibilidade. Se não a excluir, ela pode voltar a aparecer. |
| Retenção: 4 dias | Tempo máximo que uma mensagem pode permanecer na fila; não é o tempo de execução da Lambda. |
| Atraso: 0 s | Não configurei atraso adicional antes da primeira disponibilidade. |
| Espera de recebimento: 0 s | Valor padrão da fila para ReceiveMessage. A integração Lambda gerencia o próprio polling. |
| 1024 KiB | Limite de tamanho de mensagem mostrado na configuração; não é limite de tamanho total da fila. |
| Deduplicação por conteúdo: desabilitada | O produtor precisa fornecer MessageDeduplicationId. |
| Máximo de recebimentos: 3 | Se a mensagem continuar falhando e atingir o limite, o SQS pode encaminhá-la à DLQ. |

**Exemplo didático de falha:** a Lambda recebe uma mensagem, mas lança uma exceção ao publicar no EventBridge. A mensagem não é excluída pela integração. Após a janela de visibilidade, pode ser recebida novamente. Se atingir o limite configurado, pode ir à DLQ. Esse é o comportamento esperado da configuração — não um teste de DLQ comprovado neste laboratório.

A DLQ não corrige o código nem reprocessa automaticamente os pedidos: ela permite separar o problema para que possamos investigar e decidir como tratar a mensagem. É a sala de espera dos pedidos problemáticos, não a oficina que conserta tudo sozinha.

#### Evidências — SQS FIFO — o amortecedor entre produtor e consumidor

**Figura 01.007 — DLQ FIFO**

![Figura 01.007 — DLQ FIFO](./assets/screenshots/lab-01/lab-01-007-sqs-fifo-dlq.png)

*DLQ FIFO de pedidos com SSE-SQS, sem DLQ própria e sem modo de alto throughput. É a fila de isolamento de falhas do consumo.*

**Figura 01.008 — Fila principal FIFO**

![Figura 01.008 — Fila principal FIFO](./assets/screenshots/lab-01/lab-01-008-sqs-fifo-main-queue.png)

*FIFO principal com SSE-SQS, alto throughput desativado e DLQ habilitada. É a fronteira assíncrona entre entrada e validação.*

**Figura 01.009 — Configurações da FIFO**

![Figura 01.009 — Configurações da FIFO](./assets/screenshots/lab-01/lab-01-009-sqs-fifo-configuration.png)

*Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila.*

**Figura 01.010 — Política de redirecionamento**

![Figura 01.010 — Política de redirecionamento](./assets/screenshots/lab-01/lab-01-010-sqs-fifo-redrive-policy.png)

*Política de redirecionamento: associa pedidos-fifo-dlq-gabrielfalcao.fifo e define máximo de 3 recebimentos. Configuração, não prova de redrive executado.*



### 1.3 Lambda 01: o porteiro dos pedidos

Função `pre-validacao-lambda-gabrielfalcao`, Python 3.12, memória 128 MB, armazenamento efêmero 512 MB e timeout de 3 s. A variável `SQS_QUEUE_URL` define o destino, e a role de pré-validação permite enviar à fila. A função é invocada de forma síncrona pela integração REST.

O código interpreta o body, extrai pedidoId e clienteId, rejeita valores ausentes, envia o corpo original à SQS e devolve um JSON. Se o JSON não puder ser interpretado, retorna 400; em falhas inesperadas retorna 500. A resposta 200 significa que o envio para a fila foi concluído, não que todas as etapas posteriores terminaram.

```python
response = sqs.send_message(
    QueueUrl=SQS_QUEUE_URL,
    MessageBody=json.dumps(body),
    MessageGroupId=str(pedido_id),
    MessageDeduplicationId=str(context.aws_request_id)
)
```

O Request ID é único por invocação. Uma nova requisição do cliente para o mesmo pedido pode gerar outro ID de deduplicação; por isso a implementação não assegura deduplicação de negócio entre tentativas independentes. A escolha foi mantida como no laboratório, não refatorada silenciosamente.

[Abrir arquivo-fonte: src/lab-01/pre-validacao-lambda.py](./src/lab-01/pre-validacao-lambda.py)

[Consultar código completo original — pré-validação no apêndice](#codigo-lambda-01).

#### O que é AWS Lambda e por que usamos duas?

Lambda é um serviço de execução de código sob demanda. Em vez de administrar um servidor continuamente, fornecemos uma função e definimos como ela será chamada. A AWS administra o ambiente de execução. Serverless não quer dizer que servidores deixaram de existir, e sim que não precisamos administrá-los diretamente neste fluxo.

Dividi o trabalho em duas funções: a primeira faz uma verificação rápida e envia o pedido à fila; a segunda faz a validação dos itens e publica o evento. Assim, a resposta HTTP não precisa esperar o trabalho assíncrono terminar.

#### Como configurei a Lambda de entrada

1. AWS Lambda → Funções → Criar função. Escolhi criar a partir do zero.
2. Nomeei a função pre-validacao-lambda-gabrielfalcao e usei Python 3.12 como runtime (ambiente que executa Python).
3. Em Permissões, escolhi a role existente de pré-validação. Criar outra role genérica não era necessário.
4. Em Código, coloquei a implementação Python e fiz o deploy. Deploy aqui significa publicar a alteração para que a função execute o código atualizado.
5. Em Configuração → Variáveis de ambiente, defini SQS_QUEUE_URL com a URL da FIFO principal. O código lê essa variável, em vez de fixar o endereço dentro da função.
6. Em Configuração geral, mantive os valores observados de memória, armazenamento temporário e timeout. O API Gateway seria integrado na etapa seguinte.

| Campo | O que faz |
|---|---|
| 128 MB de memória | Memória disponível para a execução; a capacidade de CPU também se relaciona à memória configurada. |
| 512 MB de armazenamento efêmero | Espaço temporário em /tmp; não é o banco de dados nem armazenamento permanente. |
| Timeout de 3 s | Tempo máximo permitido para uma invocação dessa função. |
| Execution role | Identidade de execução que autoriza logs e envio à fila. |
| Runtime Python 3.12 | Interpretador usado para executar o handler. |

#### Vamos ler o código juntos

Primeiro, importamos json para converter texto JSON em objetos Python, os para acessar as variáveis de ambiente e boto3 para chamar serviços AWS. O handler é a função chamada pelo runtime. event contém os dados da invocação; context contém informações sobre a execução, como aws_request_id.

O campo body chega como texto por meio da integração proxy. json.loads transforma esse texto em um objeto Python. O método get procura pedidoId e clienteId; se faltar um deles, devolvemos 400 e nem tentamos enviar a mensagem. Se estiver tudo certo, json.dumps transforma o objeto de volta em texto para a SQS.

| Parâmetro de send_message | Por que existe |
|---|---|
| QueueUrl | Endereço da fila que receberá a mensagem. |
| MessageBody | Conteúdo do pedido serializado como JSON. |
| MessageGroupId | Identifica o grupo de ordenação; usamos pedidoId. |
| MessageDeduplicationId | Identifica a mensagem para deduplicação dentro da janela do SQS; usamos o Request ID da invocação. |

O bloco try/except trata JSON malformado e exceções inesperadas. O código devolve 200, 400 ou 500 com um corpo JSON. Essas são decisões da implementação original; em produção eu evitaria devolver detalhes de exceções ao cliente e validaria também o tipo do corpo e os campos.

Atenção ao detalhe: o sucesso aqui significa **pedido aceito pela fila**. Não significa pagamento aprovado, pedido gravado ou estoque atualizado. Essas responsabilidades pertencem às próximas etapas.

#### Evidências — Lambda 01 — pré-validação

**Figura 01.011 — Visão geral da Lambda 01**

![Figura 01.011 — Visão geral da Lambda 01](./assets/screenshots/lab-01/lab-01-011-lambda-prevalidacao-overview.png)

*Visão geral de pre-validacao-lambda-gabrielfalcao com API Gateway como gatilho e zero Layers. É a função síncrona de entrada.*

**Figura 01.013 — Configuração geral da Lambda 01**

![Figura 01.013 — Configuração geral da Lambda 01](./assets/screenshots/lab-01/lab-01-013-lambda-prevalidacao-configuration.png)

*Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado.*

**Figura 01.014 — Variável SQS_QUEUE_URL**

![Figura 01.014 — Variável SQS_QUEUE_URL](./assets/screenshots/lab-01/lab-01-014-lambda-prevalidacao-environment.png)

*SQS_QUEUE_URL aponta para a FIFO principal. A URL é configuração de ambiente; o SDK usa as credenciais temporárias da role.*

**Figura 01.015 — Permissões da Lambda 01**

![Figura 01.015 — Permissões da Lambda 01](./assets/screenshots/lab-01/lab-01-015-lambda-prevalidacao-permissions.png)

*Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch.*



### 1.4 API Gateway: a porta de entrada REST

Criei a API REST `pedidos-api-gabrielfalcao`, recurso `/pedidos`, método POST, integração Lambda proxy e estágio `dev`. A integração proxy entrega o evento HTTP ao handler, e o retorno com statusCode, headers e body permite construir a resposta HTTP. O timeout de integração na tela era de 29 s; o timeout da Lambda de entrada era 3 s. O estágio foi implantado antes dos testes.

Para reproduzir em uma conta própria, use o endpoint da sua API, não o endpoint do sandbox:

```bash
# Exemplo didático, não é a transcrição integral do comando histórico.
curl -X POST "https://<API_ID>.execute-api.us-east-1.amazonaws.com/dev/pedidos" \
  -H "Content-Type: application/json" \
  -d '{"pedidoId":"exemplo-001","clienteId":"cliente-exemplo","itens":[{"produto":"Caneta","qtd":1}]}'
```

O histórico registrou HTTP 200 e a mensagem “Pedido recebido e enfileirado”. A foto 020 é um registro do JSON, não uma imagem original do PowerShell. Não foi necessário disparar um novo pedido apenas para simular a prova.

#### Por que API Gateway, se a Lambda já executa código?

O cliente precisa de um endereço HTTP que aceite requisições. API Gateway é a porta que recebe a solicitação e encaminha para a integração configurada. Uma API é um contrato de comunicação; REST organiza recursos e operações. Aqui, o recurso /pedidos representa pedidos e POST é o método usado para enviar um novo pedido.

A Lambda contém a lógica; o API Gateway recebe a requisição e transforma a resposta em HTTP. São papéis diferentes, mesmo que trabalhem juntos.

#### Como configurei a API

1. API Gateway → APIs → Criar API REST. Criei uma API regional com o nome pedidos-api-gabrielfalcao.
2. Em Recursos, criei /pedidos.
3. Selecionei o recurso /pedidos e criei o método POST.
4. Escolhi a integração Lambda apontando para a função de pré-validação, com Lambda proxy habilitado. Com proxy, a função recebe o evento HTTP completo e devolve statusCode, headers e body no formato esperado.
5. Implantei a API no estágio dev. Um estágio é uma versão/ambiente acessível da configuração implantada. Configurar o método sem implantar as alterações não garante que o endpoint publicado esteja atualizado.
6. Enviei uma requisição POST com um corpo JSON para o endpoint /dev/pedidos e registrei a resposta.

| Parte da requisição | Explicação |
|---|---|
| POST | Método HTTP usado para enviar o pedido. |
| /dev/pedidos | Estágio dev seguido do recurso pedidos. |
| Content-Type: application/json | Indica que o corpo está em JSON. |
| pedidoId e clienteId | Campos mínimos exigidos pela Lambda 01. |
| itens | Lista que a Lambda 02 verificará depois de consumir a fila. |

O timeout de integração de 29 s observado no console é diferente do limite de 3 s da Lambda. O primeiro pertence à integração do API Gateway; o segundo, ao tempo de execução da função.

**Como interpretar a resposta:** 400 significa que os dados não passaram pela validação de entrada; 500 sinaliza uma falha inesperada da função; 200 com sqsMessageId confirma o enfileiramento. O ID é a pista que depois procuraremos no CloudWatch.

#### Evidências — API Gateway — a porta de entrada

**Figura 01.016 — Recursos da API REST**

![Figura 01.016 — Recursos da API REST](./assets/screenshots/lab-01/lab-01-016-apigateway-rest-api.png)

*Árvore de recursos da API REST: /pedidos com método POST. A raiz selecionada não tem método; o POST está no recurso filho.*

**Figura 01.017 — Método POST /pedidos**

![Figura 01.017 — Método POST /pedidos](./assets/screenshots/lab-01/lab-01-017-apigateway-post-pedidos.png)

*Diagrama de execução POST /pedidos: cliente, solicitação de método, integração Lambda e resposta proxy. O API Gateway encaminha o corpo e recebe status/headers/body.*

**Figura 01.018 — Integração Lambda proxy**

![Figura 01.018 — Integração Lambda proxy](./assets/screenshots/lab-01/lab-01-018-apigateway-lambda-integration.png)

*Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao.*

**Figura 01.019 — Estágio dev**

![Figura 01.019 — Estágio dev](./assets/screenshots/lab-01/lab-01-019-apigateway-stage-dev.png)

*Estágio dev com implantação ativa de 03/12 às 12:11 BRT, cache inativo, taxa 10000 e pico 5000 na tela. Não são resultados de teste de carga.*

**Figura 01.020 — Registro da resposta da API**

![Figura 01.020 — Registro da resposta da API](./assets/screenshots/lab-01/lab-01-020-apigateway-test-response.png)

*Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333. É captura do retorno registrado, não do terminal nem dos headers HTTP.*



### 1.5 EventBridge e o primeiro plot twist

O plano era publicar o pedido validado em um barramento personalizado. No ambiente educacional, durante a tentativa com EventBridge V2 encontramos uma restrição de `schemas:ListDiscoverers`. A função também falhou ao tentar inicializar `boto3.client('eventbridgev2')`: o SDK do runtime utilizado retornou `UnknownServiceError`. Essas são ocorrências diferentes, uma de autorização e outra de identificação do serviço no SDK.

A solução adotada foi o barramento Classic `pedidos-event-bus-gabrielfalcao-classic`, com o cliente `boto3.client('events')`, o ARN correto na política IAM e a variável `EVENT_BUS_NAME`. Não afirmo que toda versão de EventBridge seja incompatível; relato o que ocorreu com o cliente naquele ambiente. O recurso V2 inicialmente criado não foi usado no fluxo final.

O EventBridge desacopla o publicador dos futuros consumidores: o evento descreve um fato, `NovoPedidoValidado`, e as regras adicionadas depois encaminham os eventos compatíveis. Não é a mesma função de uma fila SQS.

#### O que é EventBridge? Ele não é outra fila?

Imagine que a cozinha concluiu uma verificação e anuncia: “pedido validado!”. Não precisa saber quais setores vão ouvir. O EventBridge recebe eventos e pode encaminhá-los por regras a destinos que se interessam por aquele tipo de acontecimento. Um barramento (event bus) é o ponto de entrada para esses eventos; uma regra é o filtro que escolhe quais eventos encaminhar.

A SQS mantém mensagens aguardando consumo. O EventBridge roteia eventos de acordo com regras. No Lab 01, terminamos a etapa na publicação do fato NovoPedidoValidado. As regras de processamento, alteração e cancelamento pertencem aos Labs 03 e 04; as fotos posteriores do barramento já podem mostrar essas regras.

#### Como cheguei à configuração final

1. Acessei Amazon EventBridge → Barramentos de eventos. A primeira tentativa com a interface V2 enfrentou uma restrição relacionada à descoberta de schemas.
2. Também encontramos um erro ao inicializar o cliente do SDK com o nome eventbridgev2. Esse erro ocorria antes da lógica principal executar.
3. Adotei o barramento Classic personalizado pedidos-event-bus-gabrielfalcao-classic.
4. Atualizei o recurso permitido pela política events:PutEvents e o valor de EVENT_BUS_NAME.
5. Usei boto3.client('events') e publiquei pelo método put_events.
6. Conferi o resultado no CloudWatch, inclusive o campo FailedEntryCount.

**Por que um barramento personalizado?** Para manter os eventos da aplicação separados no fluxo criado para os pedidos. O publicador passa o nome do barramento e os dados do evento; regras adicionadas posteriormente podem selecionar Source e DetailType sem reescrever a Lambda que publica.

Não é preciso conhecer os futuros consumidores para publicar o evento. Essa separação de responsabilidades é uma das razões para estudar arquitetura orientada por eventos.

#### Evidências — EventBridge Classic — o ponto de encontro

**Figura 01.021 — Listagem do EventBridge Classic**

![Figura 01.021 — Listagem do EventBridge Classic](./assets/screenshots/lab-01/lab-01-021-eventbridge-classic-bus.png)

*Listagem filtrada do barramento pedidos-event-bus-gabrielfalcao-classic, tipo Classic; descoberta de schemas não iniciada.*

**Figura 01.022 — Detalhes do barramento**

![Figura 01.022 — Detalhes do barramento](./assets/screenshots/lab-01/lab-01-022-eventbridge-bus-details.png)

*Detalhes do barramento Classic, criado em 03/12 às 12:27 BRT. A captura retrospectiva já apresenta três regras, adicionadas nos Labs 03/04; não atribuí-las ao Lab 01.*



### 1.6 Lambda 02: consumindo e publicando eventos

Função `validacao-pedidos-lambda-gabrielfalcao` (Python 3.12; 128 MB; /tmp 512 MB; timeout 3 s). O event source mapping da FIFO está habilitado, com batch size 1 e sem janela de lote. A Lambda gerencia o polling e a remoção das mensagens em caso de processamento bem-sucedido; a função não precisa chamar DeleteMessage diretamente.

O código carrega o body da mensagem, verifica se itens é uma lista não vazia, adiciona timestamp se ausente e publica com PutEvents. A resposta da API pode conter falhas por entrada; por isso verificamos FailedEntryCount em vez de assumir que uma chamada sem exceção foi um sucesso completo.

```python
response = event_bridge.put_events(
    Entries=[{
        'Source': 'lab.aula1.pedidos.validacao',
        'DetailType': 'NovoPedidoValidado',
        'Detail': json.dumps(pedido_data),
        'EventBusName': EVENT_BUS_NAME
    }]
)
if response.get('FailedEntryCount', 0) > 0:
    raise RuntimeError(f"Falha ao publicar evento: {response}")
```

A ausência de itens é tratada com continue; esse pedido é descartado do fluxo de publicação e o handler não sinaliza falha para a SQS. Erros de JSON e exceções de publicação são relançados para que o processamento falhe. O retorno statusCode 200 ao fim do handler não é uma resposta HTTP ao cliente original, pois essa invocação vem da SQS.

[Abrir arquivo-fonte: src/lab-01/validacao-pedidos-lambda.py](./src/lab-01/validacao-pedidos-lambda.py)

[Consultar código completo original — validação de pedidos no apêndice](#codigo-lambda-02).

#### A segunda Lambda: quem tira as comandas da fila?

A Lambda de entrada não chama a Lambda de validação diretamente. Um **event source mapping** é a configuração que liga a fila à função. O serviço Lambda faz polling (consulta por mensagens), monta um lote e chama o handler. Depois de uma execução bem-sucedida, a integração remove as mensagens correspondentes.

#### Como configurei

1. Criei validacao-pedidos-lambda-gabrielfalcao com runtime Python 3.12 e a role específica de consumo/publicação.
2. Coloquei o código Python e fiz o deploy.
3. Em Variáveis de ambiente, defini EVENT_BUS_NAME com o nome do barramento Classic.
4. Conferi a configuração geral: 128 MB, /tmp de 512 MB e timeout de 3 s.
5. Em Configuração → Gatilhos → Adicionar gatilho, selecionei SQS e a FIFO principal. O mapeamento ficou habilitado, com lote de 1 e sem janela de lote.
6. A falta de ReceiveMessage exigiu ajustar a política IAM. Após a correção, a integração pôde consumir a fila.

Batch size 1 significa que a configuração entrega até uma mensagem por lote nessa integração. Não significa que a função só pode executar uma vez por segundo ou que todos os grupos de pedidos ficam em uma única fila de execução. A janela de lote controla a espera para agregar mensagens; não foi configurada. O relatório parcial de falhas também não foi habilitado.

#### Entendendo o evento e o código

A SQS entrega um objeto com Records. Cada record tem um body em texto. O handler percorre Records e interpreta o body com json.loads. Depois verifica se itens existe, é uma lista e não está vazia. Se a condição falhar, usa continue: pula aquele pedido, sem publicar evento.

Se o pedido for válido, adiciona um timestamp caso ainda não exista e chama put_events. O evento tem quatro campos importantes:

| Campo | Papel no projeto |
|---|---|
| Source | Identifica a origem lógica: lab.aula1.pedidos.validacao. |
| DetailType | Nome do acontecimento: NovoPedidoValidado. |
| Detail | Dados do pedido serializados em JSON. |
| EventBusName | Barramento personalizado onde o evento deve entrar. |

A resposta do EventBridge pode indicar falhas por entrada. FailedEntryCount maior que zero faz o código lançar RuntimeError. Os except registram a falha e relançam a exceção com raise; assim a integração SQS pode tratar a execução como falha. Se a lista de itens for inválida, porém, continue não lança erro, e aquela mensagem pode ser removida. Essa diferença entre erro de negócio e erro técnico faz parte do desenho atual.

**Uma pegadinha:** o statusCode 200 retornado por esta Lambda não é a resposta do POST original. A primeira Lambda já respondeu ao cliente; esta é uma invocação feita pelo mapeamento SQS.

#### Evidências — Lambda 02 — validação e publicação

**Figura 01.023 — Visão geral da Lambda 02**

![Figura 01.023 — Visão geral da Lambda 02](./assets/screenshots/lab-01/lab-01-023-lambda-validacao-overview.png)

*Visão geral da Lambda 02 com SQS como gatilho e zero Layers. O consumidor não é acionado diretamente pelo cliente HTTP.*

**Figura 01.025 — Configuração geral da Lambda 02**

![Figura 01.025 — Configuração geral da Lambda 02](./assets/screenshots/lab-01/lab-01-025-lambda-validacao-configuration.png)

*Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado.*

**Figura 01.026 — Variável EVENT_BUS_NAME**

![Figura 01.026 — Variável EVENT_BUS_NAME](./assets/screenshots/lab-01/lab-01-026-lambda-validacao-environment.png)

*EVENT_BUS_NAME contém o nome do barramento Classic. A escolha do destino não fica hardcoded no handler.*

**Figura 01.027 — Permissões da Lambda 02**

![Figura 01.027 — Permissões da Lambda 02](./assets/screenshots/lab-01/lab-01-027-lambda-validacao-permissions.png)

*Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas.*

**Figura 01.028 — Gatilho SQS FIFO**

![Figura 01.028 — Gatilho SQS FIFO](./assets/screenshots/lab-01/lab-01-028-lambda-validacao-sqs-trigger.png)

*Event source mapping habilitado, FIFO principal, batch size 1, sem janela, sem relatório parcial de falhas; polling gerenciado pela Lambda.*



### 1.7 Troubleshooting e evidências de ponta a ponta

| Problema real | Investigação e solução | Evidência |
|---|---|---|
| Gatilho SQS inicialmente sem ReceiveMessage | Revisar execution role; incluir ReceiveMessage, DeleteMessage e GetQueueAttributes na fila. | Política 005 e gatilho 028 habilitado. |
| Acesso negado a ListDiscoverers | Ambiente restrito; optar pelo fluxo Classic sem descoberta de schemas. | Registro da execução e barramento 021/022. |
| UnknownServiceError: eventbridgev2 | Erro de inicialização Boto3; corrigir nome do cliente para events, destino e política. | Log 033 e publicação 030 posterior. |

O mais interessante desse teste é a rastreabilidade: às 15:13:39 UTC, a Lambda 01 registrou o envio da mensagem com ID `4eb14e69-8193-4c1f-a0fc-cb1cbf36a333`. Às 15:41:49 UTC, após as correções, a Lambda 02 recebeu o mesmo ID e validou `lab001-gabrielfalcao`, publicando o evento `b820b87b-f887-c7b4-c62e-07671932a334`, com FailedEntryCount 0. O intervalo não é latência normal de processamento, pois inclui a sessão de troubleshooting.

| Métrica registrada | Lambda 01 | Lambda 02 (lab001) |
|---|---:|---:|
| Duration | 296,23 ms | 327,12 ms |
| Billed Duration | 784 ms | 821 ms |
| Memória alocada | 128 MB | 128 MB |

O segundo pedido lab002 foi registrado como validado no histórico original com publicação bem-sucedida e EventId `74d93604-e64a-5408-2cd7-fd496497e81f`. A foto 031 não foi enviada: esse resultado tem evidência textual, não a captura individual. A imagem 032 mostra ambas as filas sem mensagens disponíveis/em trânsito no momento da coleta posterior; não permite concluir que todas as mensagens foram processadas exatamente uma vez.

#### Como usei o CloudWatch para entender o que aconteceu

CloudWatch Logs é o serviço que recebe os registros produzidos pela função. Um grupo de logs reúne registros de uma função; os fluxos (log streams) organizam as execuções. Os comandos print do nosso código aparecem junto das linhas automáticas do runtime.

1. No CloudWatch, abri Gerenciamento de logs e o grupo /aws/lambda/pre-validacao-lambda-gabrielfalcao.
2. Localizei o POST e o log de envio à SQS em 03/12/2026. Copiei o messageId para identificar a mensagem.
3. Abri o grupo /aws/lambda/validacao-pedidos-lambda-gabrielfalcao e procurei o mesmo messageId e o pedido lab001.
4. Verifiquei as linhas de validação e publicação no EventBridge. O FailedEntryCount igual a zero comprova que a chamada aceitou aquela entrada.
5. Examinei os registros de erro anteriores para entender por que o fluxo inicialmente falhou.
6. Consultei a listagem das duas filas próprias; ambas mostravam zero mensagens disponíveis e em trânsito na captura posterior.

| Linha de log | Como interpretar |
|---|---|
| INIT_START / INIT_REPORT | Informações sobre a inicialização do ambiente; erros aqui podem impedir a execução do handler. |
| START / END | Delimitam a invocação com o respectivo Request ID. |
| print do código | Mostra as decisões e os dados que a aplicação registrou durante a execução. |
| REPORT | Métricas de execução, como duração e memória. |
| Duration | Tempo de execução medido para aquela invocação. |
| Billed Duration | Duração faturável reportada; não é o tempo de ponta a ponta do pedido. |

O UnknownServiceError apareceu na inicialização do cliente Boto3. A permissão ListDiscoverers dizia respeito a outra operação. A mensagem de erro não é apenas “não funcionou”: ela informa em qual camada procurar. Essa foi uma das partes mais úteis da prática.

O mesmo ID de mensagem entre as fotos 029 e 030 ajuda a correlacionar as duas execuções. O EventId é outro identificador, gerado pelo EventBridge. Não os confunda com pedidoId, que é o identificador de negócio do nosso JSON.

#### Evidências — CloudWatch e testes — o que realmente aconteceu

**Figura 01.029 — CloudWatch — envio do primeiro pedido**

![Figura 01.029 — CloudWatch — envio do primeiro pedido](./assets/screenshots/lab-01/lab-01-029-cloudwatch-prevalidacao-success.png)

*Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB.*

**Figura 01.030 — CloudWatch — publicação do primeiro pedido**

![Figura 01.030 — CloudWatch — publicação do primeiro pedido](./assets/screenshots/lab-01/lab-01-030-cloudwatch-validacao-pedido-001.png)

*Log de 03/12 às 15:41:49 UTC: mesmo messageId, lab001-gabrielfalcao validado, FailedEntryCount 0, EventId b820b87b-f887-c7b4-c62e-07671932a334; Duration 327,12 ms e Billed 821 ms.*

**Figura 01.032 — Estado final das filas FIFO**

Na listagem retrospectiva ambas as filas próprias aparecem com zero mensagens disponíveis e em trânsito, deduplicação por conteúdo desabilitada e SSE-SQS. Não prova entrega exatamente uma vez nem redrive. A tela contém recursos de outros alunos.

*Captura preservada: `lab-01-032-sqs-fifo-final-state.png`. Exibição direta reservada para revisão de privacidade: Nomes de outros alunos na listagem.*

**Figura 01.033 — Troubleshooting — UnknownServiceError**

![Figura 01.033 — Troubleshooting — UnknownServiceError](./assets/screenshots/lab-01/lab-01-033-troubleshooting-eventbridge-unknown-service-error.png)

*Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2. A correção foi usar o cliente events e o barramento Classic.*



**Resultado do Lab 01:** fluxo de API até EventBridge comprovado para o primeiro pedido e segundo resultado registrado no histórico. A criação e associação de DLQ foi comprovada; o redirecionamento efetivo não foi testado neste laboratório. [Registro dos testes](./tests/lab-01/resultados.md).

<a id="laboratorio-02"></a>

## 02 · Laboratório 02 — Ingestão via S3

### Arquitetura apresentada no Laboratório 02

![Arquitetura de referência apresentada no segundo laboratório](./assets/architectures/lab-02/lab-02-arquitetura-ingestao-arquivos-s3.webp)

*Figura A.02 — Diagrama de referência da Escola da Nuvem apresentado no Lab 02. A figura também mostra o projeto completo; o foco deste laboratório é a entrada inferior via S3 e sua convergência na FIFO.*

**Como ler esse desenho:** encontre o bucket verde no canto inferior esquerdo. O upload dispara uma notificação para a fila Standard, que aciona a Lambda de arquivos. Dessa função saem três caminhos: pedidos transformados para a FIFO do Lab 01, resultado da validação para o DynamoDB e alerta de erro para o SNS. A partir da FIFO, seguimos pelo caminho que já construímos. As três filas à direita e a tabela final de pedidos são das etapas seguintes. Reaproveitar o que já funciona é uma parte importante do exercício.

**03/12/2026 · segundo canal de entrada.**

Imagine agora que outro sistema não envia um pedido por vez: ele entrega um arquivo com vários pedidos. Não faz sentido reimplementar toda a validação e o roteamento. Vamos transformar essa segunda forma de entrada no mesmo formato que a primeira já conhece. O S3 guarda o arquivo; a SQS Standard transporta a notificação; a Lambda baixa, interpreta e normaliza; a FIFO compartilhada continua sendo o ponto de encontro.

```mermaid
flowchart TD
    S[S3 arquivo JSON] -->|ObjectCreated e sufixo .json| Q[SQS Standard arquivos]
    Q -. limite de recebimentos .-> DLQ[DLQ Standard]
    Q --> L[Lambda 03]
    L -->|GetObject| S
    L -->|PutItem| D[DynamoDB histórico]
    L -->|erro de arquivo ou crítico| N[SNS Standard]
    N --> M[Email confirmado]
    L -->|pedidos normalizados| F[SQS FIFO Lab 01]
    F --> V[Lambda 02]
    V --> EB[EventBridge Classic]
```

### 2.1 IAM: permissões antes das integrações

A role `lambda-s3-validation-role-gabrielfalcao` recebeu AWSLambdaBasicExecutionRole, SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao e S3ReadSQSProcessDynamoSNSSQSFiFOPermissions-gabrielfalcao. A segunda política dá acesso ao consumo da Standard de entrada, e a terceira aos recursos específicos de leitura, persistência, notificação e envio para a FIFO.

Separar as ações deixa claro quem envia o quê e de onde: o S3 publica a notificação por uma política da própria fila; a Lambda consome pela sua role; depois usa outras ações IAM. Uma autorização não substitui a outra. [Política de consumo](./policies/lab-02/sqs-consume.json) · [Política de integração](./policies/lab-02/s3-dynamo-sns-fifo.json).

#### Uma nova Lambda, novas responsabilidades

No Lab 01, cada role tinha um trabalho relativamente pequeno. Agora a Lambda de arquivos precisa ler uma fila, baixar um objeto, registrar um resultado, publicar um alerta e enviar pedidos para outra fila. Isso não significa dar acesso a todos os serviços da AWS. Significa conceder exatamente essas operações nos recursos do projeto.

#### Como configurei

1. IAM → Funções → Criar função para o serviço Lambda.
2. Criei lambda-s3-validation-role-gabrielfalcao e associei AWSLambdaBasicExecutionRole para gravar logs.
3. Depois de criar as filas, acrescentei a política de consumo SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao.
4. Acrescentei a política de integração S3ReadSQSProcessDynamoSNSSQSFiFOPermissions-gabrielfalcao com os destinos específicos. Ela não precisa dar acesso administrativo a S3, DynamoDB ou SNS.
5. Conferi a relação de confiança e associei a role à Lambda 03.

| Permissão | Para quê? |
|---|---|
| ReceiveMessage, DeleteMessage, GetQueueAttributes | Receber e tratar as notificações na Standard de arquivos. |
| s3:GetObject | Baixar o objeto do bucket; o ARN termina em /* porque o acesso é aos objetos. |
| dynamodb:PutItem | Gravar ou substituir o registro do arquivo na tabela de histórico. |
| sns:Publish | Enviar a notificação ao tópico configurado. |
| sqs:SendMessage | Enfileirar pedidos transformados na FIFO compartilhada do Lab 01. |

Essas permissões pertencem à identidade da Lambda. A permissão para o **S3 publicar na fila Standard** será configurada separadamente na própria fila (resource-based policy). É como separar a chave de quem entrega uma encomenda da chave de quem abre e processa as encomendas.

#### Evidências — IAM — a identidade da Lambda de arquivos

**Figura 02.001 — Role de validação S3**

![Figura 02.001 — Role de validação S3](./assets/screenshots/lab-02/lab-02-001-iam-role-s3-validation.png)

*Role da Lambda 03 criada em 03/12 às 16:32 BRT, três políticas: logs, consumo da Standard e integração S3/DynamoDB/SNS/FIFO.*

**Figura 02.002 — Relação de confiança**

![Figura 02.002 — Relação de confiança](./assets/screenshots/lab-02/lab-02-002-iam-trust-s3-validation.png)

*Trust policy para lambda.amazonaws.com com sts:AssumeRole. Assim o runtime assume a identidade que autoriza o SDK.*



### 2.2 SQS Standard: receber o aviso sem carregar o arquivo

Criei `s3-arquivos-json-queue-gabrielfalcao` e `s3-arquivos-json-dlq-gabrielfalcao`. Ambas são Standard, com SSE-SQS. A notificação direta S3 → SQS utiliza uma fila Standard; o pedido já normalizado é enviado posteriormente à FIFO. O S3 não entrega o arquivo inteiro na notificação: ela fornece metadados do evento, incluindo bucket e chave do objeto.

A Standard oferece entrega pelo menos uma vez e ordenação de melhor esforço. Isso exige atenção a duplicatas e reprocessamento. A FIFO reaproveitada atende à necessidade de ordenar por grupo no fluxo de pedidos.

| Configuração observada | Valor |
|---|---|
| Visibility Timeout | 60 s |
| Retenção | 4 dias |
| Atraso / espera de recebimento | 0 s / 0 s |
| Tamanho máximo | 1024 KiB |
| DLQ | Standard de arquivos |
| Máximo de recebimentos | 3 |

A visibilidade foi ajustada para 60 s, igual ao timeout da Lambda 03. Para um ambiente de produção, revisar a margem recomendada entre visibilidade e timeout (a prática recomendada para Lambda com SQS é pelo menos seis vezes o timeout, acrescido da janela de lote), em vez de copiar os valores didáticos.

#### Por que outra fila, e por que Standard?

No Lab 01 o conteúdo da mensagem era um pedido. Aqui, o conteúdo da primeira mensagem é um aviso de que um arquivo chegou ao S3. Esse arquivo pode conter vários pedidos; a Lambda ainda precisa baixá-lo e interpretá-lo.

O S3 envia notificações diretamente para SQS Standard, não para FIFO nesse tipo de integração. Escolhemos a Standard para receber os avisos e reutilizamos a FIFO depois que os pedidos foram convertidos ao formato central. A fila Standard pode entregar uma mensagem mais de uma vez e fora da ordem original, então o consumidor deve ser preparado para duplicatas.

#### Como configurei

1. SQS → Filas → Criar fila Standard para s3-arquivos-json-dlq-gabrielfalcao.
2. Criei s3-arquivos-json-queue-gabrielfalcao também como Standard.
3. Mantive a criptografia SSE-SQS e configurei 60 segundos de visibilidade.
4. Associei a DLQ Standard à fila principal, com máximo de três recebimentos.
5. Conferi os detalhes e guardei a URL e o ARN para as integrações seguintes.

**Por que 60 segundos aqui e 30 no Lab 01?** A nova Lambda faz mais trabalho: download de objeto e chamadas a múltiplos serviços. O timeout de execução ficou em 60 s e a visibilidade também em 60 s. Essa configuração foi usada na prática, mas oferece pouca folga para retentativas. A recomendação de produção é dimensionar a visibilidade com uma margem maior (pelo menos seis vezes o timeout, somada à janela de lote).

O restante das propriedades tem o mesmo sentido explicado na seção 1.2: retenção determina por quanto tempo a fila guarda uma mensagem; atraso controla disponibilidade inicial; limite de tamanho limita a mensagem. A DLQ é uma rota de isolamento de falhas, não um backup do arquivo. O objeto continua no S3.

#### Evidências — SQS Standard — fila de ingestão e DLQ

**Figura 02.003 — DLQ Standard de arquivos**

![Figura 02.003 — DLQ Standard de arquivos](./assets/screenshots/lab-02/lab-02-003-sqs-standard-dlq.png)

*DLQ Standard s3-arquivos-json-dlq-gabrielfalcao com SSE-SQS. Isola mensagens com falhas técnicas do processamento de arquivos.*

**Figura 02.004 — Fila Standard de arquivos**

![Figura 02.004 — Fila Standard de arquivos](./assets/screenshots/lab-02/lab-02-004-sqs-standard-main.png)

*Fila principal Standard s3-arquivos-json-queue-gabrielfalcao, SSE-SQS, DLQ habilitada. Recebe notificações de objetos, não o conteúdo inteiro do arquivo.*

**Figura 02.005 — Configuração da fila principal**

![Figura 02.005 — Configuração da fila principal](./assets/screenshots/lab-02/lab-02-005-sqs-standard-configuration.png)

*Configuração observada: visibility timeout de 1 min, retenção de 4 dias, atraso 0, espera de recebimento 0 s e limite de 1024 KiB.*

**Figura 02.006 — Associação da DLQ**

![Figura 02.006 — Associação da DLQ](./assets/screenshots/lab-02/lab-02-006-sqs-standard-redrive-policy.png)

*Redrive policy: fila DLQ de arquivos e máximo de 3 recebimentos. Não foi demonstrada mensagem efetivamente redirecionada.*



### 2.3 DynamoDB: quem foi processado e quem deu trabalho?

Criei a tabela `controle-arquivos-historico-gabrielfalcao`, chave de partição `nomeArquivo` (String), sem sort key, modo sob demanda. A classe Standard e a chave de propriedade AWS aparecem nas telas. O objetivo é consultar o estado de validação de cada arquivo sem depender de ler todos os logs.

A Lambda usa PutItem com nomeArquivo, timestamp, statusValidacao, bucket e, quando aplicável, detalhesErro. É um registro por nome de arquivo, não um histórico imutável de cada tentativa. O reenvio do mesmo nome pode substituir o estado anterior. PITR, Streams, TTL e proteção contra exclusão não estavam habilitados; não alego backup ou alta disponibilidade além das características do serviço.

#### Por que precisamos de um banco se o S3 já guarda os arquivos?

O S3 guarda o arquivo original. Precisamos de outro recurso para saber se ele foi validado, quando foi processado e qual erro ocorreu. Procurar essas informações apenas nos logs seria possível, mas menos prático para uma aplicação que precisa consultar o estado de um arquivo pelo nome.

DynamoDB é um banco NoSQL gerenciado. Uma tabela guarda itens (registros) compostos por atributos (campos). Cada item é identificado por uma chave primária. Aqui usamos somente uma chave de partição; não criamos uma chave de ordenação.

#### Como configurei

1. DynamoDB → Tabelas → Criar tabela.
2. Nome: controle-arquivos-historico-gabrielfalcao.
3. Chave de partição: nomeArquivo, tipo String. Sem sort key.
4. Mantive o modo de capacidade sob demanda observado na captura, sem definir manualmente unidades de leitura e escrita provisionadas.
5. Aguardei o estado Ativo e configurei o nome da tabela como variável de ambiente da Lambda.

| Atributo gravado pelo código | Significado |
|---|---|
| nomeArquivo | Identificador do item, extraído da chave S3. |
| timestamp | Momento em que o resultado foi preparado. |
| statusValidacao | ARQUIVO_VALIDADO ou ERRO_VALIDACAO_ARQUIVO. |
| bucket | Nome do bucket de origem. |
| detalhesErro | Mensagem de erro, adicionada quando aplicável. |

PutItem cria um item ou substitui o item com a mesma chave. Se enviarmos novamente um arquivo com o mesmo nome, o registro pode ser sobrescrito. Portanto “histórico” neste laboratório significa o estado registrado por arquivo, e não um diário imutável de todas as tentativas. Para guardar versões, precisaríamos de outra modelagem (por exemplo, chave de ordenação por tentativa ou versão).

PITR é recuperação para um ponto no tempo; TTL permite expirar itens; Streams registra alterações; proteção contra exclusão ajuda a evitar a remoção acidental da tabela. As capturas mostram que esses recursos não estavam habilitados. Não foram tratados como implementações já realizadas.

#### Evidências — DynamoDB — o diário do arquivo

**Figura 02.007 — Visão geral da tabela de histórico**

Tabela de histórico ativa, sob demanda, chave nomeArquivo String, sem sort key, PITR desativado; contagem retrospectiva de 3 itens. A listagem lateral contém recursos de terceiros.

*Captura preservada: `lab-02-007-dynamodb-table-overview.png`. Exibição direta reservada para revisão de privacidade: Nomes de outros alunos na listagem.*

**Figura 02.008 — Chave de partição**

![Figura 02.008 — Chave de partição](./assets/screenshots/lab-02/lab-02-008-dynamodb-partition-key.png)

*Recorte da chave de partição nomeArquivo (String), sem sort key, estado ativo e 3 itens. PutItem usa o nome do arquivo como identidade, logo pode sobrescrever uma versão anterior.*

**Figura 02.009 — Modo de capacidade DynamoDB**

![Figura 02.009 — Modo de capacidade DynamoDB](./assets/screenshots/lab-02/lab-02-009-dynamodb-capacity.png)

*DynamoDB Standard sob demanda, chave de propriedade AWS, 0 índices, sem replicação adicional, Streams/TTL/proteção contra exclusão desativados. Não é uma estratégia completa de backup.*



### 2.4 SNS: quando o arquivo dá ruim, alguém fica sabendo

Criei o tópico Standard `notificacao-erro-arquivos-gabrielfalcao` e confirmei a assinatura por e-mail. A Lambda 03 publica uma notificação quando o arquivo não possui o schema esperado ou quando ocorre erro crítico. Não precisamos abrir o console a cada upload para descobrir se ocorreu problema. O SNS entrega ao assinante, e a SQS continua responsável pela fila de trabalho.

A confirmação da assinatura não prova que o alerta específico foi entregue; o e-mail do teste inválido prova essa entrega. As imagens 010–012 não são incorporadas diretamente por conterem dados pessoais.

#### SNS e SQS: dois serviços de mensagem, dois trabalhos

A SQS guarda trabalho para consumo. O SNS (Simple Notification Service) distribui mensagens publicadas em um tópico aos assinantes configurados. Aqui, o objetivo do SNS não é processar pedidos, mas avisar que houve um problema com um arquivo.

O tópico é o canal lógico; a assinatura associa um destinatário ao tópico; o protocolo indica como a mensagem chega ao destinatário. Escolhemos e-mail.

#### Como configurei

1. Amazon SNS → Tópicos → Criar tópico Standard, nome notificacao-erro-arquivos-gabrielfalcao.
2. Copiei o ARN do tópico, que seria usado em SNS_TOPIC_ARN e na política sns:Publish.
3. Na seção Assinaturas, criei uma assinatura com protocolo Email e um endereço próprio.
4. Abri a mensagem de confirmação e confirmei a assinatura. No console, o status passou a Confirmado.
5. A Lambda foi configurada para chamar sns.publish quando o arquivo não atende ao schema ou quando há uma exceção crítica.

O assunto do e-mail ajuda a identificar o arquivo. O corpo contém o nome, o status e a mensagem de erro. Isso não substitui o DynamoDB: a tabela é a referência consultável do estado, enquanto o e-mail é uma notificação para uma pessoa.

**Quando não esperamos um alerta?** Para um arquivo cujo schema é aceito, o código não envia a notificação de erro de arquivo, ainda que um pedido individual seja descartado. Isso é uma característica do código atual, e não uma afirmação de que todo pedido foi entregue. A assinatura confirmada prova a configuração; o e-mail recebido no segundo teste prova que o alerta específico chegou.

#### Evidências — SNS — o mensageiro dos erros

**Figura 02.010 — Tópico SNS Standard**

Tópico Standard notificacao-erro-arquivos-gabrielfalcao, máximo de 256 KiB mostrado, uma assinatura de e-mail confirmada; a tela contém e-mail pessoal.

*Captura preservada: `lab-02-010-sns-standard-topic.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*

**Figura 02.011 — Assinaturas do tópico**

Listagem da assinatura EMAIL com estado Confirmado. A inscrição precisa ser confirmada antes da entrega; endereço omitido da narrativa.

*Captura preservada: `lab-02-011-sns-topic-subscription.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*

**Figura 02.012 — Confirmação da assinatura**

Detalhes da mesma assinatura confirmada; vincula o endpoint ao tópico, não prova envio de uma mensagem específica.

*Captura preservada: `lab-02-012-sns-subscription-confirmed.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal.*



### 2.5 Lambda 03: o tradutor de pedidos

Criei `validacao-s3-arquivos-lambda-gabrielfalcao` em Python 3.12, com 128 MB de memória, /tmp 512 MB, timeout 60 s. Três variáveis separam a configuração do código:

| Variável | Destino |
|---|---|
| DYNAMODB_TABLE_NAME | controle-arquivos-historico-gabrielfalcao |
| SNS_TOPIC_ARN | ARN do tópico de erros |
| SQS_FIFO_PEDIDOS_URL | URL da FIFO do Lab 01 |

O handler interpreta o evento SQS, admite um envelope SNS se houver Message em formato string e ignora o evento de teste `s3:TestEvent`. Para cada evento S3 real, extrai bucket e chave, decodifica a chave com unquote_plus, chama GetObject e lê o conteúdo UTF-8. O schema aceito é um objeto JSON com `lista_pedidos` do tipo list.

Cada item precisa ser um dicionário contendo id_pedido_arquivo e id_cliente_arquivo. O item que não atende é ignorado com log. A transformação produz pedidoId, clienteId, itens, origem S3_FILE, nomeArquivoOriginal e timestamp_extracao_arquivo. Assim, a Lambda 02 não precisa saber se o pedido veio de uma requisição ou de um arquivo.

```text
id_pedido_arquivo        → pedidoId
id_cliente_arquivo       → clienteId
itens_pedido_arquivo     → itens
origem                   → S3_FILE
nome do objeto           → nomeArquivoOriginal
```

O envio usa MessageGroupId igual ao pedidoId e MessageDeduplicationId montado com nome do arquivo, pedidoId e UUID aleatório. A implementação original mantém o estado ARQUIVO_VALIDADO para um arquivo cujo schema seja válido mesmo que um pedido individual seja descartado ou seu envio falhe. O catch interno de falhas SQS apenas registra o erro; isso é uma limitação importante, não uma garantia de entrega. Se ocorrer falha crítica fora desse bloco, tenta publicar aviso SNS e relança a exceção.

O código foi preservado exatamente na lógica fornecida; não troquei datetime.utcnow, raise e ou a política de deduplicação por versões idealizadas. As fotos 014–021 foram substituídas pelo código-fonte integral.

[Abrir arquivo-fonte: src/lab-02/validacao-s3-arquivos-lambda.py](./src/lab-02/validacao-s3-arquivos-lambda.py)

[Consultar código completo original — validação de arquivos no apêndice](#codigo-lambda-03).

#### A Lambda que transforma um arquivo em pedidos

Aqui está a conexão mais importante entre os dois laboratórios. O arquivo de um sistema externo usa nomes de campos diferentes dos que a API usa. Se enviássemos esse JSON inteiro à FIFO do Lab 01, a segunda Lambda não encontraria o pedido no formato esperado.

A Lambda 03 atua como adaptador: transforma a entrada externa no contrato que já usamos. Assim, o fluxo central continua igual. Não é preciso criar uma segunda Lambda de validação de pedidos só porque o canal de entrada mudou.

#### Como configurei

1. Lambda → Criar função → validacao-s3-arquivos-lambda-gabrielfalcao, Python 3.12 e role existente de validação S3.
2. Colei o código e publiquei a função. O código original completo está no apêndice.
3. Configurei DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL com os recursos criados anteriormente.
4. Em Configuração geral, alterei o timeout para 60 s. Mantive 128 MB de memória e /tmp de 512 MB.
5. Na etapa seguinte, associei a Standard de notificações como gatilho.

#### Entendendo o algoritmo sem precisar decorar Python

| Etapa | O que o código faz | Por que faz isso |
|---|---|---|
| 1. Ler Records | Percorre as mensagens da SQS. | Uma invocação recebe um conjunto de registros, ainda que o lote configurado seja 1. |
| 2. Interpretar body | Converte texto em JSON e trata um eventual envelope SNS. | A mensagem precisa ser interpretada antes de acessar os campos. No fluxo real, S3 publica diretamente na Standard. |
| 3. Ignorar s3:TestEvent | Detecta o aviso de teste e usa continue. | O evento de teste não tem a mesma estrutura de uma notificação de objeto. |
| 4. Identificar o objeto | Extrai bucket e key; usa unquote_plus. | A chave pode estar codificada na notificação, por exemplo espaços e caracteres especiais. |
| 5. Baixar o conteúdo | s3.get_object, Body.read, decode UTF-8. | A notificação contém o endereço lógico do objeto, não o conteúdo do arquivo. |
| 6. Validar JSON e schema | json.loads; verifica objeto e lista_pedidos como lista. | Um JSON pode ser sintaticamente correto e ainda não possuir os campos exigidos. |
| 7. Verificar pedidos | Percorre a lista, ignora itens que não sejam objetos ou não tenham os dois campos obrigatórios. | Um pedido malformado não precisa impedir a leitura dos outros pedidos do mesmo arquivo. |
| 8. Normalizar | Renomeia os campos e acrescenta origem, arquivo e timestamp. | O consumidor do Lab 01 recebe o contrato que já conhece. |
| 9. Enfileirar | Envia cada pedido transformado à FIFO compartilhada. | Reaproveita a validação e a publicação no EventBridge. |
| 10. Registrar e notificar | PutItem na tabela; Publish no SNS se o arquivo for inválido. | Permite consultar o resultado e avisa sobre erros de arquivo. |
| 11. Tratar falha crítica | Registra a exceção, tenta enviar alerta e relança. | Permite que a integração trate a invocação como falha e possa tentar novamente. |

#### Um exemplo de transformação

O trecho abaixo é apenas uma ilustração baseada no formato real; não é uma nova execução de teste.

Antes (formato de entrada):
```json
{"id_pedido_arquivo":"P001","id_cliente_arquivo":"C001","itens_pedido_arquivo":[{"sku":"PROD-A","qtd":2}]}
```

Depois (campos centrais transformados):
```json
{"pedidoId":"P001","clienteId":"C001","itens":[{"sku":"PROD-A","qtd":2}],"origem":"S3_FILE","nomeArquivoOriginal":"exemplo.json"}
```

A função também acrescenta timestamp_extracao_arquivo. Os nomes se tornam compatíveis com o Lab 01, e a origem permite identificar que o pedido veio do S3.

**O que eu melhoraria depois?** O código usa UUID aleatório na deduplicação e registra falhas de envio de pedidos sem relançá-las no catch interno. Por isso, não posso usar ARQUIVO_VALIDADO como garantia de entrega de todos os pedidos. Também não exige que cada valor de ID seja não vazio. Esses pontos são aprendizados para uma futura versão, não alterações silenciosas na implementação.

#### Evidências — Lambda 03 — a ponte entre os dois laboratórios

**Figura 02.013 — Visão geral da Lambda 03**

![Figura 02.013 — Visão geral da Lambda 03](./assets/screenshots/lab-02/lab-02-013-lambda-s3-validation-overview.png)

*Visão geral da validacao-s3-arquivos-lambda-gabrielfalcao: gatilho SQS, zero Layers. A Lambda recebe o envelope de notificação.*

**Figura 02.022 — Variáveis de ambiente**

![Figura 02.022 — Variáveis de ambiente](./assets/screenshots/lab-02/lab-02-022-lambda-s3-environment-variables.png)

*Variáveis DYNAMODB_TABLE_NAME, SNS_TOPIC_ARN e SQS_FIFO_PEDIDOS_URL apontam para os recursos reais; não é necessário embutir credenciais no código.*

**Figura 02.023 — Configuração geral e timeout**

![Figura 02.023 — Configuração geral e timeout](./assets/screenshots/lab-02/lab-02-023-lambda-s3-timeout.png)

*128 MB de memória, 512 MB de armazenamento efêmero, timeout de 1 min, SnapStart não configurado. O tempo maior contempla download e chamadas a outros serviços.*



### 2.6 Event source mapping e permissões de consumo

O gatilho da Standard está habilitado, batch size 1, sem janela de lote e sem relatório de falhas parciais. O polling e a exclusão após sucesso são responsabilidade da integração Lambda/SQS. A função precisa das permissões de consumo, embora não invoque ReceiveMessage manualmente no código.

#### Como a Lambda fica sabendo que chegou uma mensagem?

Não precisamos escrever um while infinito chamando ReceiveMessage. A integração Lambda/SQS faz essa consulta e invoca a função quando encontra trabalho. É a mesma ideia do Lab 01, mas agora a fila recebe notificações de arquivos, não pedidos.

1. Lambda → validacao-s3-arquivos-lambda-gabrielfalcao → Configuração → Gatilhos → Adicionar gatilho.
2. Selecionei SQS e a fila s3-arquivos-json-queue-gabrielfalcao, não a DLQ nem a FIFO.
3. Configurei tamanho do lote 1, sem janela de lote, e habilitei o mapeamento.
4. Conferi a política SQSReadFromArquivosJsonQueueTrigger-gabrielfalcao e a role de execução.
5. Confirmei que o gatilho aparecia habilitado.

O UUID do mapeamento identifica a configuração de integração. Não é o ARN da função nem o ID de uma mensagem. As permissões ReceiveMessage/DeleteMessage/GetQueueAttributes dão acesso ao consumo. O sucesso do handler permite que o serviço remova a mensagem; uma exceção relançada impede que ela seja tratada como sucesso.

**Importante:** a DLQ configurada pertence à fila SQS, não a um destino de invocação assíncrona Lambda. Aqui usamos uma fonte de eventos SQS. A política de recebimentos da fila define quando uma mensagem pode ser isolada.

#### Evidências — IAM e event source mapping

**Figura 02.024 — Política de consumo da Standard**

![Figura 02.024 — Política de consumo da Standard](./assets/screenshots/lab-02/lab-02-024-iam-sqs-consume-policy.png)

*Política SQSReadFromArquivosJsonQueueTrigger permite ReceiveMessage, DeleteMessage e GetQueueAttributes apenas na Standard de arquivos.*

**Figura 02.025 — Gatilho SQS Standard**

![Figura 02.025 — Gatilho SQS Standard](./assets/screenshots/lab-02/lab-02-025-lambda-s3-sqs-trigger.png)

*Mapeamento de eventos habilitado na Standard: batch size 1, sem janela de lote, sem relatório parcial de falhas, sem destino de falha próprio da Lambda.*

**Figura 02.026 — Role de execução da Lambda 03**

![Figura 02.026 — Role de execução da Lambda 03](./assets/screenshots/lab-02/lab-02-026-lambda-s3-execution-role.png)

*Perfil de execução lambda-s3-validation-role-gabrielfalcao, com permissões CloudWatch Logs da política gerenciada.*



### 2.7 S3: o cofre digital e a notificação de upload

Criei o bucket `datalake-arquivos-gabrielfalcao` na região us-east-1, com bloqueio de todo acesso público e SSE-S3. Versionamento estava desabilitado. Configurei a notificação `s3-json-upload-to-sqs-gabrielfalcao` para todos os eventos de criação de objetos (`s3:ObjectCreated:*`), prefixo vazio e sufixo `.json`, com destino na fila Standard. O filtro considera o nome da chave; não valida o conteúdo JSON. Essa responsabilidade continua na Lambda.

Para o S3 publicar na fila, precisamos de uma **resource-based policy na SQS** autorizando o principal s3.amazonaws.com e sqs:SendMessage, com condições aws:SourceAccount e aws:SourceArn. Isso limita a origem ao bucket/conta esperados e reduz o risco de confused deputy. O OwnerAccess permite SQS:* ao principal da conta na fila específica, não a qualquer conta externa. Não é a role da Lambda que autoriza esse primeiro envio.

A foto 030 foi substituída pelo JSON fornecido. A cópia no apêndice preserva a estrutura e o escopo; o número da conta foi substituído por 000000000000.

[Abrir arquivo-fonte: policies/lab-02/sqs-resource-based-policy.json](./policies/lab-02/sqs-resource-based-policy.json)

[Consultar política sqs — versão documental sanitizada no apêndice](#codigo-politica-sqs).

#### O S3: onde o arquivo realmente fica

Amazon S3 é armazenamento de objetos. Um bucket é o recipiente lógico; um objeto contém os dados do arquivo e seus metadados; a key é o nome/caminho lógico daquele objeto. Ao contrário de uma fila, o S3 é o lugar onde armazenamos o arquivo original para consulta ou download.

#### Como configurei o bucket

1. S3 → Buckets → Criar bucket, nome datalake-arquivos-gabrielfalcao, região us-east-1.
2. Mantive o bloqueio de todo acesso público. Não precisamos tornar o objeto público para a Lambda baixá-lo, pois ela recebe autorização por IAM.
3. Conferi criptografia padrão SSE-S3. O S3 gerencia a criptografia em repouso.
4. Mantive o versionamento desabilitado conforme as capturas. Isso significa que não configurei um histórico de versões recuperáveis de objetos.

#### Antes da notificação: autorizar o S3 a enviar mensagens

Para o S3 publicar na Standard, a fila precisa aceitar a ação desse serviço. Em SQS → fila principal de arquivos → Políticas de filas, configurei a política baseada em recurso. Diferentemente da role, essa política fica associada à fila e define quais principais podem realizar ações nela.

| Campo do JSON | Por que existe |
|---|---|
| Statement | Conjunto de regras de autorização. |
| Sid | Nome identificador de cada regra. |
| Principal | Identidade autorizada. Aqui há o principal da conta e o serviço s3.amazonaws.com. |
| Action | Operação permitida. Para o S3, somente SQS:SendMessage. |
| Resource | ARN da fila específica. |
| Condition / aws:SourceAccount | Restringe a origem à conta configurada. |
| Condition / aws:SourceArn | Restringe a origem ao bucket definido na política. |

Essas condições ajudam a evitar que uma origem não autorizada use o serviço como intermediário. O ID de conta do JSON publicado foi substituído por 000000000000; para reproduzir em outra conta, ajuste as referências reais antes de aplicar.

#### Como configurei o aviso de upload

1. Voltei a S3 → bucket → Propriedades → Notificações de eventos.
2. Criei a notificação s3-json-upload-to-sqs-gabrielfalcao.
3. Deixei prefixo vazio e defini sufixo .json. Prefixo filtraria o começo da chave; sufixo filtra o final. Com isso, não pedimos ao S3 para ler e validar o conteúdo.
4. Marquei todos os eventos de criação de objetos (s3:ObjectCreated:*).
5. Escolhi Fila do SQS como destino e selecionei a Standard de arquivos.
6. Salvei a notificação. O S3 enviou um evento de teste, registrado nos logs. O código ignora esse aviso e espera eventos reais de objeto.

Exemplo: arquivo_com_pedidos.json corresponde ao sufixo; documento.txt não corresponde. Já um arquivo chamado errado.json pode corresponder ao filtro e mesmo assim ter conteúdo inválido. A validação de conteúdo fica com a Lambda. O filtro e a permissão têm objetivos distintos: um escolhe eventos, o outro autoriza a entrega.

#### Evidências — S3 — armazenamento, segurança e integração

**Figura 02.027 — Propriedades do bucket**

![Figura 02.027 — Propriedades do bucket](./assets/screenshots/lab-02/lab-02-027-s3-bucket-properties.png)

*Bucket datalake-arquivos-gabrielfalcao em us-east-1, criado 03/12 às 16:49:17 BRT, versionamento e MFA Delete desabilitados.*

**Figura 02.028 — Criptografia SSE-S3**

![Figura 02.028 — Criptografia SSE-S3](./assets/screenshots/lab-02/lab-02-028-s3-encryption.png)

*Criptografia padrão SSE-S3. A tela também mostra bucket key habilitada (relevante para SSE-KMS), mas não se deve confundir com uso de KMS; SSE-C aparece bloqueado.*

**Figura 02.029 — Bloqueio de acesso público**

![Figura 02.029 — Bloqueio de acesso público](./assets/screenshots/lab-02/lab-02-029-s3-public-access-block.png)

*Bloqueio de todo acesso público habilitado, quatro configurações de bloqueio marcadas. O acesso da função continua condicionado às permissões IAM.*

**Figura 02.031 — Notificação de eventos S3**

![Figura 02.031 — Notificação de eventos S3](./assets/screenshots/lab-02/lab-02-031-s3-event-notification.png)

*Notificação s3-json-upload-to-sqs-gabrielfalcao, todos os eventos de criação de objeto, filtro .json e destino Standard de arquivos.*

**Figura 02.032-v1 — Filtro .json e nome da notificação**

![Figura 02.032-v1 — Filtro .json e nome da notificação](./assets/screenshots/lab-02/lab-02-032-v1-s3-notification-json-filter.png)

*Primeira parte da tela de edição: nome da notificação, prefixo vazio (images/ é placeholder), sufixo .json. Filtra a chave, não o conteúdo do objeto.*

**Figura 02.032-v2 — Eventos de criação de objetos**

![Figura 02.032-v2 — Eventos de criação de objetos](./assets/screenshots/lab-02/lab-02-032-v2-s3-notification-json-filter.png)

*Segunda parte: todos os eventos s3:ObjectCreated:* selecionados, incluindo criação por PUT, POST, cópia e multipart.*

**Figura 02.032-v3 — Destino SQS da notificação**

![Figura 02.032-v3 — Destino SQS da notificação](./assets/screenshots/lab-02/lab-02-032-v3-s3-notification-json-filter.png)

*Terceira parte: destino Fila do SQS, ARN da Standard específica. A política baseada em recurso permite que o S3 publique ali.*

**Figura 02.033 — Política de integração da Lambda 03**

![Figura 02.033 — Política de integração da Lambda 03](./assets/screenshots/lab-02/lab-02-033-iam-s3-dynamo-sns-fifo-policy.png)

*Política S3ReadSQSProcessDynamoSNSSQSFiFOPermissions: s3:GetObject no bucket/*, dynamodb:PutItem na tabela, sns:Publish no tópico e sqs:SendMessage na FIFO compartilhada.*



### 2.8 Teste 01: arquivo de schema válido

O primeiro teste utilizou [arquivo_com_pedidos.json](./tests/lab-02/arquivo_com_pedidos.json), contendo os pedidos S3P001-gabrielfalcao e S3P002-gabrielfalcao com os campos esperados e um terceiro propositalmente incompleto. A intenção foi verificar a separação entre schema do arquivo e validação individual dos pedidos.

O log mostra que a Lambda recebeu o evento de teste do S3 às 19:52:44 UTC e o ignorou corretamente. Às 19:57:40 UTC do dia 03/12, recebeu a notificação do arquivo real. A tabela registrou ARQUIVO_VALIDADO às 19:57:40.771389Z, conforme histórico do teste e captura retrospectiva. Os dois primeiros pedidos deveriam seguir o fluxo FIFO/validação; o incompleto deveria ser descartado. Entretanto as capturas 036 e 037 terminam antes das linhas de envio, e os logs individuais 039 e 040 ficaram indisponíveis. Não há confirmação visual individual de publicação dos dois eventos, nem seus IDs. Um arquivo válido não prova por si só que cada pedido chegou ao destino.

#### Como preparei o teste válido

O objetivo era testar o caminho de entrada S3 com um arquivo contendo dois pedidos com campos esperados e um terceiro propositalmente incompleto. Isso permite verificar que a validade do arquivo (a estrutura externa) é diferente da validade de cada pedido.

1. Preparei arquivo_com_pedidos.json com a chave lista_pedidos e a lista de três objetos.
2. Entrei em S3 → bucket de arquivos → Objetos → Fazer upload.
3. Enviei o arquivo. A notificação de criação deveria entrar na SQS Standard e invocar a Lambda 03.
4. No CloudWatch, procurei o nome do objeto no grupo de logs da Lambda de arquivos. As capturas registram o início do processamento.
5. No DynamoDB → Explorar itens, selecionei a tabela de histórico e conferi o status ARQUIVO_VALIDADO.
6. Para verificar cada pedido de ponta a ponta, o ideal seria também encontrar S3P001 e S3P002 nos logs da Lambda 02 e os retornos de PutEvents. Essas capturas não foram recuperadas.

O registro de status e o início de processamento são evidências reais. O código prevê que os dois pedidos válidos sejam enviados e o incompleto seja ignorado, mas não vamos transformar essa previsão em confirmação visual individual. Um bom laboratório também ensina a distinguir o que foi observado do que foi planejado.

O teste não tem como objetivo medir throughput, custo, latência normal ou processamento exatamente uma vez.

#### Evidências — Teste do arquivo válido

**Figura 02.034 — JSON de teste válido**

![Figura 02.034 — JSON de teste válido](./assets/screenshots/lab-02/lab-02-034-test-valid-json.png)

*Conteúdo do JSON válido: dois pedidos com campos esperados (S3P001 e S3P002) e terceiro propositalmente incompleto. O schema do arquivo e a validade de cada pedido são verificações diferentes.*

**Figura 02.035 — Objetos enviados ao S3**

![Figura 02.035 — Objetos enviados ao S3](./assets/screenshots/lab-02/lab-02-035-s3-uploaded-test-files.png)

*Listagem de três objetos no bucket; os dois arquivos do Lab 02 foram enviados às 16:57:40 e 16:59:55 BRT de 03/12. O arquivo do Lab 03 foi enviado em 04/12. Classe Standard.*

**Figura 02.036 — CloudWatch — início do processamento**

![Figura 02.036 — CloudWatch — início do processamento](./assets/screenshots/lab-02/lab-02-036-cloudwatch-s3-valid-schema.png)

*Log de 03/12: s3:TestEvent recebido e ignorado às 19:52:44 UTC; nova execução às 19:57:40 UTC inicia processamento de arquivo_com_pedidos.json. A captura não chega à linha de sucesso do schema.*

**Figura 02.037 — CloudWatch — recorte do mesmo stream**

![Figura 02.037 — CloudWatch — recorte do mesmo stream](./assets/screenshots/lab-02/lab-02-037-cloudwatch-s3-fifo-orders.png)

*Outro recorte do mesmo stream, mostrando o evento de teste e o início do processamento do arquivo. Não mostra as linhas de envio dos pedidos nem descarte do inválido; nome planejado não é prova do resultado.*

**Figura 02.038 — Histórico do arquivo válido**

![Figura 02.038 — Histórico do arquivo válido](./assets/screenshots/lab-02/lab-02-038-dynamodb-valid-file.png)

*Tabela retrospectiva mostra arquivo_com_pedidos.json com ARQUIVO_VALIDADO. Também há registro inválido e arquivo posterior do Lab 03.*



### 2.9 Teste 02: arquivo de schema inválido

O segundo arquivo [arquivo_schema_invalido.json](./tests/lab-02/arquivo_schema_invalido.json) continha:

```json
{
  "alguma_outra_chave": "sem_lista_pedidos"
}
```

Ele é um JSON válido, mas não atende ao contrato da aplicação. Às 19:59:55 UTC, o histórico registrou ERRO_VALIDACAO_ARQUIVO, com detalhe: “Schema do arquivo inválido. Esperada chave 'lista_pedidos' contendo uma lista.” Às 16:59 BRT, chegou o e-mail correspondente do SNS. Essa foi a comprovação do caminho de erro de negócio; não é prova de falha técnica com retentativas e DLQ.

A foto 046, coletada em 05/12, contém três registros, incluindo o arquivo adicional do Lab 03. O terceiro registro mostra que o histórico permaneceu sendo reutilizado, não um terceiro teste do Lab 02. As fotos 042 e 043 dos logs não foram recuperadas; a tabela e o e-mail sustentam o resultado. A foto 047 de estado final das filas não foi obtida porque as filas já não apareciam no console na coleta; não é possível determinar a causa da indisponibilidade.

#### Como testei um arquivo inválido, sem precisar quebrar a infraestrutura

O segundo teste foi proposital: um arquivo com extensão .json e sintaxe válida, mas sem a chave obrigatória lista_pedidos. É uma maneira de verificar a regra de negócio sem provocar indisponibilidade de serviços.

1. Preparei arquivo_schema_invalido.json com uma chave diferente da esperada.
2. Fiz o upload para o mesmo bucket. Como o nome termina em .json, o filtro permite que o S3 envie a notificação.
3. O código interpreta o conteúdo, verifica o schema e registra o erro em controle-arquivos-historico-gabrielfalcao.
4. A função chama SNS Publish quando o arquivo não é validado. Recebi a mensagem de erro por e-mail.
5. No DynamoDB, consultei os registros e confirmei que o arquivo inválido ficou com ERRO_VALIDACAO_ARQUIVO. As capturas de CloudWatch específicas desse erro não foram recuperadas.

| Cenário | Comportamento previsto pelo código |
|---|---|
| JSON malformado | Registra erro de conteúdo e notifica se o restante da execução for bem-sucedido. |
| JSON válido sem lista_pedidos | Registra erro de schema e notifica. Foi o teste realizado. |
| Arquivo válido com pedido individual incompleto | Pula aquele pedido; arquivo pode continuar marcado como válido. |
| Exceção técnica crítica | Tenta notificar e relança a exceção para a integração tratar como falha. |

O arquivo inválido não precisa ir para a DLQ só por ser inválido. Se a função tratou o erro de negócio, gravou o status, enviou o alerta e terminou com sucesso, ela cumpriu sua responsabilidade. DLQ é relevante quando a mensagem não consegue ser processada após tentativas. Não realizamos comprovação de redirecionamento nesse teste.

Quando voltamos para coletar as fotos, algumas filas já não apareciam no console. Não sabemos a causa e não vamos reconstruir uma captura como se fosse original. A tabela e o e-mail recebido são a evidência disponível.

#### Evidências — Teste do arquivo inválido

**Figura 02.041 — JSON de schema inválido**

![Figura 02.041 — JSON de schema inválido](./assets/screenshots/lab-02/lab-02-041-test-invalid-json.png)

*JSON sintaticamente válido contendo apenas alguma_outra_chave: sem_lista_pedidos. Falha de schema, não de sintaxe JSON.*

**Figura 02.044 — Registro do arquivo inválido**

![Figura 02.044 — Registro do arquivo inválido](./assets/screenshots/lab-02/lab-02-044-dynamodb-invalid-file.png)

*Recorte de tabela com registro inválido e coluna detalhesErro; a tela trunca o status e o detalhe. O histórico textual do teste e e-mail complementam.*

**Figura 02.045 — Notificação de erro recebida por e-mail**

Notificação recebida às 16:59 de 03/12: erro de validação para arquivo_schema_invalido.json, ERRO_VALIDACAO_ARQUIVO e mensagem de ausência da lista esperada. O original contém endereço e link de cancelamento, por isso não é exibido.

*Captura preservada: `lab-02-045-sns-email-received.png`. Exibição direta reservada para revisão de privacidade: Endereço pessoal e link de cancelamento da assinatura.*

**Figura 02.046 — Resultado consolidado no DynamoDB**

![Figura 02.046 — Resultado consolidado no DynamoDB](./assets/screenshots/lab-02/lab-02-046-dynamodb-final-results.png)

*Consulta de 05/12 às 14:51 BRT mostra 3 registros: dois do Lab 02 e um válido do Lab 03. É retrospectiva, não uma captura de apenas dois itens.*



**Resultado do Lab 02:** ingestão S3, registro de arquivo válido e tratamento de schema inválido com e-mail confirmados. A publicação individual dos pedidos do arquivo não foi recuperada como evidência independente; DLQ associada, sem teste de redirecionamento comprovado. [Registro dos testes](./tests/lab-02/resultados.md).

### O que os dois laboratórios têm em comum?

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

<a id="laboratorios-03-e-04"></a>

## 03–04 · Laboratórios 03 e 04 — documentação incremental

As duas seções abaixo são reservadas para as próximas capturas. Os testes de processamento, alteração e cancelamento foram registrados na execução de 04/12/2026; a documentação detalhada, os códigos e as capturas correspondentes serão incorporados após coleta. Não use esta seção como roteiro de deploy completo.

### Laboratório 03 — Processamento central de pedidos

- Regra de evento NovoPedidoValidado → SQS Standard de pedidos pendentes → Lambda 04 → DynamoDB pedidos.
- Integração reutiliza os canais API e S3. Históricos de testes indicam registros de ambas as origens com PEDIDO_PROCESSADO.
- Diretórios reservados: `assets/screenshots/lab-03/`, `assets/architectures/lab-03/`, `src/lab-03/`, `policies/lab-03/` e `tests/lab-03/`.

### Laboratório 04 — Alteração, cancelamento e resiliência

- Eventos CancelarPedido e AlterarPedido no barramento compartilhado, regras e filas separadas, Lambdas 05/06 e UpdateItem na tabela de pedidos.
- Histórico de execução registra CANCELADO e ALTERADO em pedidos diferentes e recuperação da Lambda 04.
- O pedido da falha intencional também foi processado após restaurar o código; não há comprovação de chegada à DLQ. Não esconderemos esse detalhe.
- Diretórios equivalentes lab-04 já reservados.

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

<a id="organizacao-e-creditos"></a>

## Organização e créditos

```text
assets/
  architectures/overview/       # referência da arquitetura geral
  architectures/lab-01..04/    # diagramas específicos por etapa
  screenshots/lab-01..04/      # evidências com identificador estável
src/lab-01..04/                # funções Python
policies/lab-01..04/           # políticas de referência sanitizadas
tests/lab-01..04/              # payloads e resultados registrados
docs/                          # roteiros, inventário e arquitetura
```

- [Inventário de evidências e lacunas](./docs/inventario-evidencias-labs-01-02.md)
- [Roteiro atualizado Lab 01](./docs/roteiro-capturas-lab-01.md) · [Roteiro atualizado Lab 02](./docs/roteiro-capturas-lab-02.md)
- [Políticas e instruções de sanitização](./policies/README.md)
- [Plano mestre de documentação](./Oque_Iremos_Fazer_Para_Documentar.md)
- [Documentação complementar](./docs/README.md)

Projeto desenvolvido por Gabriel Falcão durante a Semana do Desenvolvedor da Escola da Nuvem. Agradeço à equipe e professores da escola pelo ambiente de aprendizado e pelos exercícios. Códigos são as versões registradas pelo aluno; não são apresentados como software de produção. O material didático e os diagramas fornecidos pela escola não são de autoria do aluno; a publicação e a reutilização de materiais de terceiros dependem das permissões aplicáveis. Esta documentação é um relato técnico próprio, com analogias e explicações elaboradas a partir do trabalho realizado.

Se você chegou até aqui, obrigado por acompanhar o diário de bordo! Se encontrar um erro técnico ou uma melhoria possível, a sugestão é bem-vinda. A nuvem tem bastante espaço — inclusive para aprender com os erros. ☁️

**Versão documental 0.3.2 · 05/12/2026 — Labs 01 e 02.** Revisão didática: passo a passo, arquitetura de referência no início de cada laboratório, evidências abertas e código integral recolhível no apêndice. A próxima atualização completará os Labs 03 e 04, as evidências restantes e a revisão de privacidade.

---

<a id="apendice-codigos"></a>

## Apêndice — Códigos completos

Os três arquivos Python originais e a política SQS documental estão reproduzidos integralmente nesta seção. Antes de abrir cada código, leia o guia de responsabilidades. Apenas os blocos de código completo podem ser expandidos e recolhidos; todas as imagens dos laboratórios continuam abertas. Consulte também os arquivos versionados em `src/` e `policies/` para reutilização.

<a id="codigo-lambda-01"></a>

### Código completo original — pré-validação

Esta função é o ponto de entrada HTTP. Os imports e a variável de ambiente preparam o cliente SQS; lambda_handler lê o body, valida os identificadores e envia à fila. Os blocos except cuidam das respostas de erro. A tabela abaixo ajuda a localizar cada responsabilidade antes de abrir o código.

| Bloco | Leia procurando |
|---|---|
| Inicialização | json, os, boto3 e SQS_QUEUE_URL; nenhum segredo está fixado no handler. |
| Recebimento | event.get('body') e json.loads; converte texto em objeto. |
| Validação | pedidoId e clienteId; retorna 400 se ausentes. |
| Envio | send_message, grupo e ID de deduplicação; registra o ID devolvido pela SQS. |
| Retorno e exceções | 200 confirma enfileiramento, 400 rejeita entrada, 500 sinaliza falha inesperada. |

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```python
import json
import os
import boto3

SQS_QUEUE_URL = os.environ['SQS_QUEUE_URL']

sqs = boto3.client('sqs')


def lambda_handler(event, context):

    print(f"Evento recebido do API Gateway: {event}")

    try:
        body_str = event.get('body', '{}')

        if not body_str:
            body_str = '{}'

        body = json.loads(body_str)

        pedido_id = body.get('pedidoId')
        cliente_id = body.get('clienteId')

        if not pedido_id or not cliente_id:

            print("Erro: pedidoId ou clienteId ausente.")

            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'message': 'pedidoId e clienteId são obrigatórios'
                })
            }

        response = sqs.send_message(
            QueueUrl=SQS_QUEUE_URL,
            MessageBody=json.dumps(body),
            MessageGroupId=str(pedido_id),
            MessageDeduplicationId=str(context.aws_request_id)
        )

        print(f"Mensagem enviada para SQS: {response['MessageId']}")

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'Pedido recebido e enfileirado',
                'sqsMessageId': response['MessageId']
            })
        }

    except json.JSONDecodeError:

        print("Erro: Corpo da requisição não é um JSON válido.")

        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': 'Corpo da requisição inválido, não é um JSON válido'
            })
        }

    except Exception as e:

        print(f"Erro inesperado: {str(e)}")

        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'message': f'Erro interno do servidor: {str(e)}'
            })
        }
```

</details>


<a id="codigo-lambda-02"></a>

### Código completo original — validação de pedidos

Esta função é a consumidora da FIFO e publicadora de eventos. Recebe Records da integração SQS, interpreta cada body, verifica a lista de itens e chama o EventBridge. Ela não é chamada pelo POST diretamente.

| Bloco | Leia procurando |
|---|---|
| Inicialização | EVENT_BUS_NAME e boto3.client('events'), cliente adotado após o erro do SDK. |
| Loop | for record in event['Records']; uma execução processa os registros do lote. |
| Validação | itens precisa ser uma lista não vazia; continue pula o pedido inválido. |
| Evento | Source, DetailType, Detail e EventBusName descrevem o fato de negócio. |
| Falhas | FailedEntryCount, RuntimeError e raise; a falha pode permitir reentrega pela fila. |

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```python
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
```

</details>


<a id="codigo-lambda-03"></a>

### Código completo original — validação de arquivos

Esta é a função mais extensa porque conecta vários serviços. Em vez de decorar as linhas, procure as responsabilidades na ordem em que são executadas.

| Bloco | Leia procurando |
|---|---|
| Imports | urllib.parse decodifica a chave S3; uuid gera o identificador usado na deduplicação; datetime gera timestamps. |
| Configuração | Três variáveis de ambiente e quatro clientes/recursos AWS. |
| Leitura do evento | Records, body, eventual Message e tratamento de s3:TestEvent. |
| Download | get_object, leitura e decode UTF-8. |
| Validação | json.loads e verificação de lista_pedidos; distingue schema de sintaxe. |
| Transformação | Campos do arquivo convertidos para pedidoId, clienteId e itens; acrescenta origem. |
| SQS | send_message por pedido, com MessageGroupId e deduplication_id. |
| DynamoDB | put_item grava o resultado por nomeArquivo. |
| SNS | publish quando o arquivo é inválido ou na tentativa de notificar falha crítica. |
| Tratamento de exceções | Erro de envio individual apenas registrado; erro crítico relançado. Essa distinção é uma limitação importante. |

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```python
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
```

</details>


<a id="codigo-politica-sqs"></a>

### Política SQS — versão documental sanitizada

Esta não é uma função Python. É a política da própria fila Standard que autoriza o S3 a entregar a notificação. A primeira declaração preserva o acesso do principal da conta à fila; a segunda restringe o serviço S3 à ação SendMessage e às condições do bucket e da conta. O número 000000000000 é um marcador documental, não um ID de conta para uso.

<details>
<summary><strong>Ver código completo — expandir/recolher</strong></summary>

```json
{
  "Version": "2012-10-17",
  "Id": "PolicyForS3ToSQS",
  "Statement": [
    {
      "Sid": "OwnerAccess",
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::000000000000:root"
      },
      "Action": "SQS:*",
      "Resource": "arn:aws:sqs:us-east-1:000000000000:s3-arquivos-json-queue-gabrielfalcao"
    },
    {
      "Sid": "AllowS3ToSendMessage",
      "Effect": "Allow",
      "Principal": {
        "Service": "s3.amazonaws.com"
      },
      "Action": "SQS:SendMessage",
      "Resource": "arn:aws:sqs:us-east-1:000000000000:s3-arquivos-json-queue-gabrielfalcao",
      "Condition": {
        "StringEquals": {
          "aws:SourceAccount": "000000000000"
        },
        "ArnLike": {
          "aws:SourceArn": "arn:aws:s3:::datalake-arquivos-gabrielfalcao"
        }
      }
    }
  ]
}
```

</details>

[Voltar à navegação](#navegação)
