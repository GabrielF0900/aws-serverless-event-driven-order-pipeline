<a id="inicio"></a>

# Laboratório 01 — Ingestão via API REST

> Capítulo 1 de 4 · Diário de bordo AWS · Escola da Nuvem · documentação v0.3.3

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [Lab 02 →](../lab-02/README.md)

### Arquitetura apresentada no Laboratório 01

![Arquitetura de referência apresentada no primeiro laboratório](../../assets/architectures/overview/lab-01-04-arquitetura-completa-serverless.webp)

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


<a id="navegacao"></a>

## O que você vai aprender e como este capítulo se conecta

**Ponto de partida:** não depende de nenhum laboratório anterior. Precisa de acesso autorizado à conta AWS, região us-east-1, e das permissões de criação dos recursos. O [guia de conceitos](../../docs/conceitos-fundamentais.md) explica os termos usados ao longo da jornada.

| Recurso | Origem | O que deixa pronto para os próximos capítulos |
|---|---|---|
| API REST + Lambda 01 | Criado aqui | Entrada HTTP e pré-validação |
| SQS FIFO + DLQ FIFO | Criado aqui | Buffer central de pedidos, reutilizado no Lab 02 |
| Lambda 02 | Criado aqui | Validação do contrato de pedidos, reutilizada no Lab 02 |
| EventBridge Classic | Criado aqui | Barramento usado pelos Labs 02, 03 e 04 |
| Duas roles IAM | Criado aqui | Permissões separadas de envio e consumo |

**Contrato compartilhado:** o pedido chega à FIFO com pedidoId, clienteId e itens. Quando passa pela validação, a Lambda publica o evento NovoPedidoValidado com Source lab.aula1.pedidos.validacao. O Lab 03 irá consumir esse fato.

## Passo a passo — índice

- [1.1 A base de segurança: IAM](#etapa-1-1)
- [1.2 As filas FIFO e a DLQ](#etapa-1-2)
- [1.3 Lambda 01: o porteiro dos pedidos](#etapa-1-3)
- [1.4 API Gateway: a porta de entrada REST](#etapa-1-4)
- [1.5 EventBridge e o primeiro plot twist](#etapa-1-5)
- [1.6 Lambda 02: consumindo e publicando eventos](#etapa-1-6)
- [1.7 Troubleshooting e evidências de ponta a ponta](#etapa-1-7)
- [Apêndice — códigos completos](#apendice-codigos)

<a id="etapa-1-1"></a>

### 1.1 A base de segurança: IAM

Antes de pedir à Lambda para sair trabalhando, é necessário dar a ela as permissões apropriadas. Uma role é o crachá; a trust policy diz quem pode usá-lo e as permission policies dizem quais portas ele abre. Não confundir os dois é uma pequena vitória para a paz de espírito de quem depura `AccessDenied`.

| Role | Permissões associadas |
|---|---|
| `lambda-prevalidacao-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSSendMessageToPedidosFIFO-gabrielfalcao |
| `lambda-validacao-pedidos-role-gabrielfalcao` | AWSLambdaBasicExecutionRole + SQSReadEventBridgePutPolicy-gabrielfalcao |

A primeira só envia mensagens à fila de pedidos. A segunda consome mensagens (ReceiveMessage, DeleteMessage e GetQueueAttributes) e publica eventos no barramento específico (events:PutEvents). Ambas possuem a política gerenciada para logs. Não configuramos chaves de acesso estáticas no handler: Boto3 usa as credenciais temporárias da role.

Políticas de referência com ID de conta substituído: [envio FIFO](../../policies/lab-01/sqs-send-message.json) · [consumo e publicação](../../policies/lab-01/sqs-read-eventbridge-put.json). Os originais foram consultados nas fotos 002 e 005; estes JSONs são referências documentais e exigem adaptação antes do uso.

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

![Figura 01.001 — Role de pré-validação](../../assets/screenshots/lab-01/lab-01-001-iam-role-prevalidacao.png)

*Role de pré-validação criada em 03/12 às 11:53 BRT; duas políticas, a gerenciada de logs e a inline de envio. Separa a identidade do produtor da identidade do consumidor.*

**Figura 01.002 — Política de envio à FIFO**

![Figura 01.002 — Política de envio à FIFO](../../assets/screenshots/lab-01/lab-01-002-iam-policy-sqs-send-message.png)

*Política SQSSendMessageToPedidosFIFO: permite exclusivamente sqs:SendMessage na FIFO principal. O produtor não precisa receber ou excluir mensagens.*

**Figura 01.003 — Relação de confiança da pré-validação**

![Figura 01.003 — Relação de confiança da pré-validação](../../assets/screenshots/lab-01/lab-01-003-iam-trust-lambda-prevalidacao.png)

*Trust policy: lambda.amazonaws.com pode executar sts:AssumeRole. Identifica quem assume a role; não concede acesso a filas por si só.*

**Figura 01.004 — Role de validação**

![Figura 01.004 — Role de validação](../../assets/screenshots/lab-01/lab-01-004-iam-role-validacao-pedidos.png)

*Role da validação criada às 11:54 BRT; política de logs e política inline de consumo/publicação. A função tem uma responsabilidade diferente da pré-validação.*

**Figura 01.005 — Política de consumo SQS e publicação EventBridge**

![Figura 01.005 — Política de consumo SQS e publicação EventBridge](../../assets/screenshots/lab-01/lab-01-005-iam-policy-sqs-eventbridge.png)

*SQSReadEventBridgePutPolicy: ReceiveMessage, DeleteMessage e GetQueueAttributes na FIFO, mais events:PutEvents no barramento. Corrige a falta de permissão do gatilho.*

**Figura 01.006 — Relação de confiança da validação**

![Figura 01.006 — Relação de confiança da validação](../../assets/screenshots/lab-01/lab-01-006-iam-trust-lambda-validacao.png)

*Relação de confiança da segunda role: o serviço Lambda assume a identidade de execução via STS.*



<a id="etapa-1-2"></a>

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

![Figura 01.007 — DLQ FIFO](../../assets/screenshots/lab-01/lab-01-007-sqs-fifo-dlq.png)

*DLQ FIFO de pedidos com SSE-SQS, sem DLQ própria e sem modo de alto throughput. É a fila de isolamento de falhas do consumo.*

**Figura 01.008 — Fila principal FIFO**

![Figura 01.008 — Fila principal FIFO](../../assets/screenshots/lab-01/lab-01-008-sqs-fifo-main-queue.png)

*FIFO principal com SSE-SQS, alto throughput desativado e DLQ habilitada. É a fronteira assíncrona entre entrada e validação.*

**Figura 01.009 — Configurações da FIFO**

![Figura 01.009 — Configurações da FIFO](../../assets/screenshots/lab-01/lab-01-009-sqs-fifo-configuration.png)

*Visibility Timeout de 30 s, retenção de 4 dias, atraso 0, espera de recebimento 0 s e máximo de 1024 KiB; deduplicação por conteúdo e alto throughput desativados; escopo por fila.*

**Figura 01.010 — Política de redirecionamento**

![Figura 01.010 — Política de redirecionamento](../../assets/screenshots/lab-01/lab-01-010-sqs-fifo-redrive-policy.png)

*Política de redirecionamento: associa pedidos-fifo-dlq-gabrielfalcao.fifo e define máximo de 3 recebimentos. Configuração, não prova de redrive executado.*



<a id="etapa-1-3"></a>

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

[Abrir arquivo-fonte: src/lab-01/pre-validacao-lambda.py](../../src/lab-01/pre-validacao-lambda.py)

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

![Figura 01.011 — Visão geral da Lambda 01](../../assets/screenshots/lab-01/lab-01-011-lambda-prevalidacao-overview.png)

*Visão geral de pre-validacao-lambda-gabrielfalcao com API Gateway como gatilho e zero Layers. É a função síncrona de entrada.*

**Figura 01.013 — Configuração geral da Lambda 01**

![Figura 01.013 — Configuração geral da Lambda 01](../../assets/screenshots/lab-01/lab-01-013-lambda-prevalidacao-configuration.png)

*Configuração geral da Lambda 01: 128 MB de memória, 512 MB de /tmp, timeout de 3 s e SnapStart não configurado.*

**Figura 01.014 — Variável SQS_QUEUE_URL**

![Figura 01.014 — Variável SQS_QUEUE_URL](../../assets/screenshots/lab-01/lab-01-014-lambda-prevalidacao-environment.png)

*SQS_QUEUE_URL aponta para a FIFO principal. A URL é configuração de ambiente; o SDK usa as credenciais temporárias da role.*

**Figura 01.015 — Permissões da Lambda 01**

![Figura 01.015 — Permissões da Lambda 01](../../assets/screenshots/lab-01/lab-01-015-lambda-prevalidacao-permissions.png)

*Perfil de execução da Lambda 01 e permissões de criação de grupo/stream e envio de logs do CloudWatch.*



<a id="etapa-1-4"></a>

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

![Figura 01.016 — Recursos da API REST](../../assets/screenshots/lab-01/lab-01-016-apigateway-rest-api.png)

*Árvore de recursos da API REST: /pedidos com método POST. A raiz selecionada não tem método; o POST está no recurso filho.*

**Figura 01.017 — Método POST /pedidos**

![Figura 01.017 — Método POST /pedidos](../../assets/screenshots/lab-01/lab-01-017-apigateway-post-pedidos.png)

*Diagrama de execução POST /pedidos: cliente, solicitação de método, integração Lambda e resposta proxy. O API Gateway encaminha o corpo e recebe status/headers/body.*

**Figura 01.018 — Integração Lambda proxy**

![Figura 01.018 — Integração Lambda proxy](../../assets/screenshots/lab-01/lab-01-018-apigateway-lambda-integration.png)

*Integração Lambda proxy habilitada, região us-east-1, resposta em buffer e timeout padrão de integração de 29 s; destino pre-validacao-lambda-gabrielfalcao.*

**Figura 01.019 — Estágio dev**

![Figura 01.019 — Estágio dev](../../assets/screenshots/lab-01/lab-01-019-apigateway-stage-dev.png)

*Estágio dev com implantação ativa de 03/12 às 12:11 BRT, cache inativo, taxa 10000 e pico 5000 na tela. Não são resultados de teste de carga.*

**Figura 01.020 — Registro da resposta da API**

![Figura 01.020 — Registro da resposta da API](../../assets/screenshots/lab-01/lab-01-020-apigateway-test-response.png)

*Registro visual do JSON de sucesso: Pedido recebido e enfileirado e sqsMessageId 4eb14e69-8193-4c1f-a0fc-cb1cbf36a333. É captura do retorno registrado, não do terminal nem dos headers HTTP.*



<a id="etapa-1-5"></a>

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

![Figura 01.021 — Listagem do EventBridge Classic](../../assets/screenshots/lab-01/lab-01-021-eventbridge-classic-bus.png)

*Listagem filtrada do barramento pedidos-event-bus-gabrielfalcao-classic, tipo Classic; descoberta de schemas não iniciada.*

**Figura 01.022 — Detalhes do barramento**

![Figura 01.022 — Detalhes do barramento](../../assets/screenshots/lab-01/lab-01-022-eventbridge-bus-details.png)

*Detalhes do barramento Classic, criado em 03/12 às 12:27 BRT. A captura retrospectiva já apresenta três regras, adicionadas nos Labs 03/04; não atribuí-las ao Lab 01.*



<a id="etapa-1-6"></a>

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

[Abrir arquivo-fonte: src/lab-01/validacao-pedidos-lambda.py](../../src/lab-01/validacao-pedidos-lambda.py)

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

![Figura 01.023 — Visão geral da Lambda 02](../../assets/screenshots/lab-01/lab-01-023-lambda-validacao-overview.png)

*Visão geral da Lambda 02 com SQS como gatilho e zero Layers. O consumidor não é acionado diretamente pelo cliente HTTP.*

**Figura 01.025 — Configuração geral da Lambda 02**

![Figura 01.025 — Configuração geral da Lambda 02](../../assets/screenshots/lab-01/lab-01-025-lambda-validacao-configuration.png)

*Lambda 02: 128 MB, /tmp de 512 MB, timeout de 3 s e SnapStart não configurado.*

**Figura 01.026 — Variável EVENT_BUS_NAME**

![Figura 01.026 — Variável EVENT_BUS_NAME](../../assets/screenshots/lab-01/lab-01-026-lambda-validacao-environment.png)

*EVENT_BUS_NAME contém o nome do barramento Classic. A escolha do destino não fica hardcoded no handler.*

**Figura 01.027 — Permissões da Lambda 02**

![Figura 01.027 — Permissões da Lambda 02](../../assets/screenshots/lab-01/lab-01-027-lambda-validacao-permissions.png)

*Role lambda-validacao-pedidos-role-gabrielfalcao associada à Lambda 02; permissões de logs exibidas.*

**Figura 01.028 — Gatilho SQS FIFO**

![Figura 01.028 — Gatilho SQS FIFO](../../assets/screenshots/lab-01/lab-01-028-lambda-validacao-sqs-trigger.png)

*Event source mapping habilitado, FIFO principal, batch size 1, sem janela, sem relatório parcial de falhas; polling gerenciado pela Lambda.*



<a id="etapa-1-7"></a>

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

![Figura 01.029 — CloudWatch — envio do primeiro pedido](../../assets/screenshots/lab-01/lab-01-029-cloudwatch-prevalidacao-success.png)

*Log de 03/12 às 15:13:39 UTC: POST /pedidos recebido, mensagem enviada à SQS, Duration 296,23 ms, Billed 784 ms, memória 128 MB.*

**Figura 01.030 — CloudWatch — publicação do primeiro pedido**

![Figura 01.030 — CloudWatch — publicação do primeiro pedido](../../assets/screenshots/lab-01/lab-01-030-cloudwatch-validacao-pedido-001.png)

*Log de 03/12 às 15:41:49 UTC: mesmo messageId, lab001-gabrielfalcao validado, FailedEntryCount 0, EventId b820b87b-f887-c7b4-c62e-07671932a334; Duration 327,12 ms e Billed 821 ms.*

**Figura 01.032 — Estado final das filas FIFO**

Na listagem retrospectiva ambas as filas próprias aparecem com zero mensagens disponíveis e em trânsito, deduplicação por conteúdo desabilitada e SSE-SQS. Não prova entrega exatamente uma vez nem redrive. A tela contém recursos de outros alunos.

*Captura preservada: `lab-01-032-sqs-fifo-final-state.png`. Exibição direta reservada para revisão de privacidade: Nomes de outros alunos na listagem.*

**Figura 01.033 — Troubleshooting — UnknownServiceError**

![Figura 01.033 — Troubleshooting — UnknownServiceError](../../assets/screenshots/lab-01/lab-01-033-troubleshooting-eventbridge-unknown-service-error.png)

*Log do erro real de inicialização em 03/12 às 15:24:45 UTC: UnknownServiceError para eventbridgev2. A correção foi usar o cliente events e o barramento Classic.*



**Resultado do Lab 01:** fluxo de API até EventBridge comprovado para o primeiro pedido e segundo resultado registrado no histórico. A criação e associação de DLQ foi comprovada; o redirecionamento efetivo não foi testado neste laboratório. [Registro dos testes](../../tests/lab-01/resultados.md).

## Conexão com o próximo laboratório

A próxima etapa adiciona outro canal de entrada sem reescrever a validação central. Vamos aproveitar a FIFO, a Lambda 02 e o barramento que acabamos de construir.

**Continue:** [Lab 02 — Ingestão de arquivos via S3](../lab-02/README.md).

<a id="apendice-codigos"></a>

## Apêndice — códigos completos

Os exemplos e explicações estão abertos. Os códigos integrais abaixo podem ser expandidos; foram mantidos como registrados na implementação. Consulte os arquivos versionados para reutilização.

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

[Voltar ao índice](#navegacao)


---

[Página inicial](../../README.md) · [Guia para iniciantes](../../docs/conceitos-fundamentais.md) · [Lab 02 →](../lab-02/README.md)
