# O que iremos fazer para documentar

> Plano mestre de documentação incremental — Semana do Desenvolvedor AWS | Escola da Nuvem.
> Versão 1.0 — 03/12/2026. Este arquivo é um roteiro de trabalho, não o README final do portfólio.

## Objetivo

Transformar os quatro laboratórios complementares em um único projeto de portfólio: uma arquitetura serverless e orientada a eventos para ingestão, validação e processamento de pedidos. Documentar o que foi construído, por que cada configuração existe, como os serviços se integram, quais erros ocorreram e como foram resolvidos. A documentação será em português brasileiro, com o estilo, as analogias e o humor do autor, sem perder precisão técnica.

## Estado inicial e estratégia incremental

| Entrega | Situação inicial |
|---|---|
| Laboratório 01 — ingestão via API | Concluído funcionalmente |
| Laboratório 02 — ingestão via S3 | Concluído funcionalmente |
| Laboratórios 03 e 04 | Implementação a realizar |
| Estrutura GitHub e roteiros | Criados |
| Capturas | 0 de 79 planejadas |
| Análise integral dos READMEs de referência | Pendente |
| README principal aprofundado | Pendente |

A conclusão funcional não equivale à avaliação oficial da escola. Documentaremos agora os dois primeiros laboratórios, sem esperar os demais. Depois de cada novo laboratório, repetiremos o ciclo de captura, revisão, commit e redação. Não remover ou modificar recursos durante o tour. Capturar enquanto o ambiente estiver disponível.

## 1. Preparação no Antigravity

Repositório: https://github.com/GabrielF0900/aws-serverless-event-driven-order-pipeline

Se ainda não foi clonado:

```bash
git clone https://github.com/GabrielF0900/aws-serverless-event-driven-order-pipeline.git
cd aws-serverless-event-driven-order-pipeline
```

Se já existe localmente, verificar alterações locais e sincronizar:

```bash
git status
git pull --ff-only origin main
```

Estrutura já preparada:

```text
README.md
Oque_Iremos_Fazer_Para_Documentar.md
.gitignore
assets/
  architectures/
    overview/
    lab-01/ ... lab-04/
  screenshots/
    lab-01/ ... lab-04/
src/
  lab-01/ ... lab-04/
policies/
  lab-01/ ... lab-04/
tests/
  lab-01/ ... lab-04/
docs/
  README.md
  roteiro-capturas-lab-01.md
  roteiro-capturas-lab-02.md
  architecture/
  troubleshooting/
```

Arquiteturas ficam em assets/architectures; imagens em assets/screenshots; código autorizado em src; políticas sanitizadas em policies; payloads em tests; explicações complementares em docs. Manter o README principal como narrativa completa. Preservar os arquivos existentes.

## 2. Padrão do tour e das capturas

- Percorrer cada bloco na ordem indicada, abrindo somente os recursos próprios do aluno (região us-east-1).
- Usar Windows + Shift + S, PNG, tema consistente, zoom legível e recorte da área relevante.
- Salvar cada arquivo com o nome exato do roteiro na pasta do laboratório. Não reiniciar a numeração global de um mesmo laboratório; se precisar dividir uma imagem, usar -a, -b antes de .png.
- Não inventar telas históricas: as capturas atuais são evidências retrospectivas; se um log antigo estiver indisponível, registrar isso.
- Evitar duplicatas; 79 é a quantidade planejada, ajustável. Se uma imagem substituir outra, registrar a correspondência sem renumerar as demais.
- Registrar por imagem: nome, serviço, tela, configuração, objetivo, dependência, resultado comprovado, data quando disponível e observações.
- Marcar uma captura como concluída no roteiro correspondente somente após conferir o arquivo e seu conteúdo.
- Não disparar novos pedidos, consumir mensagens manualmente ou alterar configurações só para tirar fotos.
- O ambiente educacional será desativado segundo o aluno, mas isso não elimina dados do histórico Git nem garante revogação imediata de credenciais. Não publicar chaves, tokens, senhas, e-mails privados, links de cancelamento, dados de terceiros, identificadores internos da escola ou endpoints ativos. Recortar ou cobrir informações desnecessárias antes do commit; manter originais fora do Git. Não é necessário ocultar nomes públicos de serviços e recursos próprios não sensíveis.
- Publicar diagramas e código de terceiros somente com autorização; se necessário, produzir diagramas autorais com ícones oficiais AWS e atribuição à escola. Não copiar apostilas internas.

## 3. Tour completo — Laboratório 01

Objetivo: construir o primeiro canal de ingestão, via API REST, e publicar pedidos validados no EventBridge Classic.

Fluxo: cliente HTTP → API Gateway POST /pedidos → Lambda 01 (pré-validação) → SQS FIFO → Lambda 02 (validação) → EventBridge Classic. A FIFO possui DLQ; IAM e CloudWatch são transversais.

Localização no console: IAM → Funções (roles de pré-validação e validação de pedidos); SQS → Filas (FIFO principal e DLQ); Lambda → Funções (pré-validação e validação de pedidos); API Gateway → API REST → Recursos e Estágios; EventBridge → Barramentos de eventos → Classic; CloudWatch → Logs → grupos das duas funções. Procurar os pedidos de teste lab001 e lab002 nos logs originais.

Destino: `assets/screenshots/lab-01/`. Roteiro operacional: [Laboratório 01](docs/roteiro-capturas-lab-01.md).


### IAM — pré-validação

- [ ] `001-iam-role-prevalidacao.png` — Permissões da role de pré-validação
- [ ] `002-iam-policy-sqs-send-message.png` — Política em linha, JSON
- [ ] `003-iam-trust-lambda-prevalidacao.png` — Relações de confiança

### IAM — validação de pedidos

- [ ] `004-iam-role-validacao-pedidos.png` — Permissões da role de validação
- [ ] `005-iam-policy-sqs-eventbridge.png` — Política em linha, JSON
- [ ] `006-iam-trust-lambda-validacao.png` — Relações de confiança

### SQS FIFO

- [ ] `007-sqs-fifo-dlq.png` — Detalhes da DLQ
- [ ] `008-sqs-fifo-main-queue.png` — Detalhes da fila principal
- [ ] `009-sqs-fifo-configuration.png` — Configuração da fila principal
- [ ] `010-sqs-fifo-redrive-policy.png` — Dead-letter queue e máximo de recebimentos

### Lambda 01

- [ ] `011-lambda-prevalidacao-overview.png` — Visão geral
- [ ] `012-lambda-prevalidacao-code.png` — Código
- [ ] `013-lambda-prevalidacao-configuration.png` — Configuração geral e runtime
- [ ] `014-lambda-prevalidacao-environment.png` — Variáveis de ambiente
- [ ] `015-lambda-prevalidacao-permissions.png` — Permissões e role

### API Gateway

- [ ] `016-apigateway-rest-api.png` — Recursos da API REST
- [ ] `017-apigateway-post-pedidos.png` — Método POST /pedidos
- [ ] `018-apigateway-lambda-integration.png` — Solicitação de integração
- [ ] `019-apigateway-stage-dev.png` — Estágio dev, ocultar endpoint
- [ ] `020-apigateway-test-response.png` — Resposta HTTP existente

### EventBridge Classic

- [ ] `021-eventbridge-classic-bus.png` — Barramento Classic, somente recurso próprio
- [ ] `022-eventbridge-bus-details.png` — Detalhes do barramento

### Lambda 02

- [ ] `023-lambda-validacao-overview.png` — Visão geral
- [ ] `024-lambda-validacao-code.png` — Código e PutEvents
- [ ] `025-lambda-validacao-configuration.png` — Configuração geral
- [ ] `026-lambda-validacao-environment.png` — Variáveis de ambiente
- [ ] `027-lambda-validacao-permissions.png` — Permissões
- [ ] `028-lambda-validacao-sqs-trigger.png` — Gatilho SQS

### CloudWatch e SQS

- [ ] `029-cloudwatch-prevalidacao-success.png` — Logs da Lambda 01
- [ ] `030-cloudwatch-validacao-pedido-001.png` — Logs do pedido lab001
- [ ] `031-cloudwatch-validacao-pedido-002.png` — Logs do pedido lab002
- [ ] `032-sqs-fifo-final-state.png` — Estado da fila principal e DLQ próprias


### Commits por bloco

| Bloco | Mensagem |
|---|---|
| IAM | docs(lab-01): adiciona evidencias das roles e permissoes IAM |
| SQS | docs(lab-01): documenta filas FIFO e estrategia de DLQ |
| Lambda 01 | docs(lab-01): documenta funcao de pre-validacao de pedidos |
| API Gateway | docs(lab-01): documenta API REST e integracao com Lambda |
| EventBridge | docs(lab-01): documenta barramento de eventos e integracao |
| Lambda 02 | docs(lab-01): documenta consumo SQS e publicacao de eventos |
| Testes | docs(lab-01): adiciona evidencias dos testes e logs |

Documentar os erros reais de IAM, criação do gatilho SQS e incompatibilidade do cliente SDK com o barramento V2, bem como a solução com EventBridge Classic. Explicar a pré-validação, Lambda Proxy, variáveis de ambiente, MessageGroupId, deduplicação, DLQ, event source mapping e PutEvents. Verificar logs e FailedEntryCount antes de afirmar publicação bem-sucedida. Não afirmar que o redrive foi testado se apenas configurado.

## 4. Tour completo — Laboratório 02

Objetivo: adicionar um canal de ingestão de pedidos por arquivos JSON no S3, reutilizando a FIFO e a Lambda de validação do Laboratório 01.

Fluxo: S3 → SQS Standard → Lambda 03 → FIFO compartilhada → Lambda 02 → EventBridge Classic. A Lambda 03 registra o resultado no DynamoDB e publica alertas SNS por e-mail quando identifica erros de arquivo ou falhas críticas. A Standard possui sua própria DLQ.

Localização no console: IAM → role de validação S3; SQS → Standard principal e DLQ; DynamoDB → Tabelas e Explorar itens; SNS → Tópicos e Assinaturas; Lambda → função de validação S3 → Código, Configuração e Gatilhos; S3 → bucket datalake → Propriedades, Permissões e Objetos; CloudWatch → logs das Lambdas 03 e 02; caixa de entrada → alerta SNS.

Destino: `assets/screenshots/lab-02/`. Roteiro operacional: [Laboratório 02](docs/roteiro-capturas-lab-02.md).


### IAM — validação S3

- [ ] `001-iam-role-s3-validation.png` — Permissões atuais, três políticas
- [ ] `002-iam-trust-s3-validation.png` — Relações de confiança

### SQS Standard

- [ ] `003-sqs-standard-dlq.png` — Detalhes da DLQ
- [ ] `004-sqs-standard-main.png` — Detalhes da fila principal
- [ ] `005-sqs-standard-configuration.png` — Configuração e visibility timeout
- [ ] `006-sqs-standard-redrive-policy.png` — Associação da DLQ

### DynamoDB

- [ ] `007-dynamodb-table-overview.png` — Visão geral
- [ ] `008-dynamodb-partition-key.png` — Chave nomeArquivo, String
- [ ] `009-dynamodb-capacity.png` — Modo de capacidade

### SNS

- [ ] `010-sns-standard-topic.png` — Detalhes do tópico
- [ ] `011-sns-topic-subscription.png` — Assinaturas
- [ ] `012-sns-subscription-confirmed.png` — Detalhes da assinatura confirmada, ocultar e-mail

### Lambda 03

- [ ] `013-lambda-s3-validation-overview.png` — Visão geral
- [ ] `014-lambda-s3-code-environment.png` — Código, inicialização SDK
- [ ] `015-lambda-s3-code-file-download.png` — Código, leitura do evento e S3
- [ ] `016-lambda-s3-code-schema-validation.png` — Código, validação
- [ ] `017-lambda-s3-code-transformation.png` — Código, normalização
- [ ] `018-lambda-s3-code-fifo-send.png` — Código, envio FIFO
- [ ] `019-lambda-s3-code-dynamodb.png` — Código, PutItem
- [ ] `020-lambda-s3-code-sns.png` — Código, Publish
- [ ] `021-lambda-s3-code-exception.png` — Código, exceções
- [ ] `022-lambda-s3-environment-variables.png` — Variáveis de ambiente
- [ ] `023-lambda-s3-timeout.png` — Configuração geral, timeout

### IAM e gatilho

- [ ] `024-iam-sqs-consume-policy.png` — Role Lambda 03, política SQSRead
- [ ] `025-lambda-s3-sqs-trigger.png` — Lambda 03, gatilhos
- [ ] `026-lambda-s3-execution-role.png` — Lambda 03, permissões

### S3 e integrações

- [ ] `027-s3-bucket-properties.png` — Bucket, propriedades
- [ ] `028-s3-encryption.png` — Propriedades, criptografia
- [ ] `029-s3-public-access-block.png` — Permissões, bloqueio público
- [ ] `030-sqs-resource-based-policy.png` — Fila Standard, política de acesso
- [ ] `031-s3-event-notification.png` — Bucket, notificações
- [ ] `032-s3-notification-json-filter.png` — Notificação, filtro e destino (não salvar alterações)
- [ ] `033-iam-s3-dynamo-sns-fifo-policy.png` — IAM, política adicional

### Teste válido

- [ ] `034-test-valid-json.png` — Editor local, JSON válido
- [ ] `035-s3-uploaded-test-files.png` — Bucket, objetos
- [ ] `036-cloudwatch-s3-valid-schema.png` — Lambda 03, schema válido
- [ ] `037-cloudwatch-s3-fifo-orders.png` — Lambda 03, envio e descarte
- [ ] `038-dynamodb-valid-file.png` — Explorar itens, registro válido
- [ ] `039-cloudwatch-fifo-s3-order-001.png` — Lambda 02, pedido S3P001
- [ ] `040-cloudwatch-fifo-s3-order-002.png` — Lambda 02, pedido S3P002

### Teste inválido

- [ ] `041-test-invalid-json.png` — Editor local, JSON inválido
- [ ] `042-cloudwatch-invalid-schema.png` — Lambda 03, erro de schema
- [ ] `043-cloudwatch-sns-publish.png` — Lambda 03, publicação SNS
- [ ] `044-dynamodb-invalid-file.png` — Explorar itens, registro inválido
- [ ] `045-sns-email-received.png` — E-mail de erro, ocultar dados privados
- [ ] `046-dynamodb-final-results.png` — Explorar itens, dois registros
- [ ] `047-sqs-standard-final-state.png` — Estado da fila principal e DLQ próprias


### Commits por bloco

| Bloco | Mensagem |
|---|---|
| IAM inicial | docs(lab-02): documenta role de validacao de arquivos |
| SQS | docs(lab-02): documenta filas de ingestao de arquivos |
| DynamoDB | docs(lab-02): documenta tabela de historico de arquivos |
| SNS | docs(lab-02): documenta topico SNS e assinatura de email |
| Lambda 03 | docs(lab-02): documenta processamento e validacao de arquivos JSON |
| Gatilho | docs(lab-02): documenta permissoes de consumo e gatilho SQS |
| S3 | docs(lab-02): documenta bucket S3 e notificacoes de eventos |
| Sucesso | docs(lab-02): adiciona evidencias do processamento de arquivo valido |
| Erro | docs(lab-02): documenta tratamento de arquivos invalidos e alertas SNS |

Explicar S3 ObjectCreated, filtro .json, política de recurso da fila, IAM de execução, timeout de 60 segundos, batch size conforme verificação, leitura do evento, download, schema lista_pedidos, transformação, FIFO, DynamoDB PutItem e SNS Publish.

Evidências já apresentadas: arquivo_com_pedidos.json com ARQUIVO_VALIDADO; arquivo_schema_invalido.json com ERRO_VALIDACAO_ARQUIVO e e-mail de erro recebido. O arquivo válido contém dois pedidos válidos e um inválido proposital; confirmar nos logs o envio, descarte e publicação dos dois eventos. Os IDs individuais dos eventos do S3 ainda não foram coletados. Documentar o tratamento de s3:TestEvent e a verificação do tipo de pedido; registrar a limitação do UUID aleatório, do tratamento de falhas individuais de envio e da chave nomeArquivo que pode sobrescrever o registro anterior.

## 5. Laboratórios 03 e 04

Após cada implementação, recuperar o roteiro original, histórico, inventário, códigos, políticas, erros e testes. Criar docs/roteiro-capturas-lab-03.md e lab-04.md com a mesma estrutura e numeração local. Usar as pastas já existentes. Documentar objetivo, arquitetura, configurações, dependências, resultados e conexão com o restante do sistema. Não antecipar serviços ou funcionalidades não confirmados. Atualizar o diagrama geral, TL;DR, sumário e README após cada etapa.

## 6. Git e Conventional Commits em português

Prefixos convencionais em inglês (docs, chore, feat, test, fix, refactor), descrição em português. Agrupar por contexto técnico, não por imagem. Antes de cada commit revisar arquivos e dados expostos; adicionar somente caminhos revisados.

```bash
git status
git add assets/screenshots/lab-01/
git diff --cached --stat
git commit -m "docs(lab-01): adiciona evidencias das roles e permissoes IAM"
git push origin main
```

Repetir para cada bloco com a mensagem correspondente. Versionar também os checklists atualizados após conferir as imagens. Para código, políticas e testes, realizar commits próprios, por exemplo:
- feat(lab-01): adiciona codigos das funcoes Lambda
- test(lab-02): adiciona cenarios de validacao de arquivos
- docs(lab-01): consolida documentacao da ingestao via API
- docs(lab-02): consolida documentacao do processamento de arquivos
- docs: integra arquitetura dos dois primeiros laboratorios

Para revisão extensa do README, considerar branch de documentação e Pull Request. Não alterar outros repositórios.

## 7. Mapeamento de todos os meus repositórios AWS

Antes de redigir o README aprofundado, mapear todos os repositórios de https://github.com/GabrielF0900?tab=repositories, inclusive projetos AWS sem AWS no nome. Verificar descrições, arquivos, tecnologias e conteúdo. Ler integralmente cada README relevante, incluindo seções e imagens acessíveis, sem depender de snippets.

Produzir diagnóstico de títulos, TL;DR, badges, emojis, organização visual, sumários, explicações de arquitetura, imagens, analogias, humor, vocabulário, primeira pessoa, problemas e soluções, conclusões e posicionamento profissional. Identificar padrões recorrentes e referências mais representativas. Projetos anteriores são somente leitura. Usar estilo autoral real, não inventar experiências ou transformar o documento em piadas.

## 8. Construção do README principal

Estrutura proposta, adaptável ao diagnóstico:
1. Título, subtítulo, identidade visual e badges de tecnologias reais.
2. TL;DR para recrutadores: problema, solução, fluxo, tecnologias, competências, resultados e integração dos laboratórios.
3. Contexto da Escola da Nuvem e preparação Developer Associate, com atribuição.
4. Sumário navegável.
5. Arquitetura geral e tecnologias, visão macro antes dos detalhes.
6. Laboratórios 01, 02, 03, 04 em ordem cronológica, cada um com objetivo, problema, arquitetura, recursos, implementação, dependências, evidências, configurações, troubleshooting, testes, resultados, aprendizados e conexão com o seguinte.
7. Como os quatro laboratórios formam um único sistema: percorrer um pedido de ponta a ponta, explicar fontes de ingestão, fronteiras assíncronas, transformação, validação, persistência, erros, permissões, observabilidade e desacoplamento.
8. Resultados comprovados e competências relacionadas ao guia oficial aplicável da certificação Developer Associate.
9. Limitações e melhorias futuras (IaC, idempotência, deduplicação, falhas parciais, retentativas, testes automatizados, CI/CD, alarmes, X-Ray, segurança, custos e escalabilidade quando pertinentes).
10. Conclusão autoral, créditos e referências.

### Regra para absolutamente cada imagem

Inserir a imagem com caminho relativo, texto alternativo e explicação próxima. Descrever o que vemos, o que foi configurado, por que, como funciona, qual problema resolve, qual serviço depende, como se conecta à arquitetura, conceito AWS aplicado e resultado que comprova. Acrescentar humor e analogias contextualizados conforme estilo encontrado nos READMEs. Nenhuma imagem decorativa sem função técnica; nenhuma legenda genérica. Distinguir evidência de configuração, teste e resultado.

### Arquiteturas visuais

Analisar os diagramas fornecidos pela escola; utilizar originais apenas com autorização, caso contrário redesenhar fielmente a arquitetura implementada. Criar uma visão individual para cada laboratório e uma consolidada. Explicar todos os diagramas e a evolução das integrações. Usar ícones oficiais conforme condições de uso.

### Troubleshooting

Para cada erro: contexto, mensagem, sintomas, hipóteses, solução, resultado, causa raiz quando comprovada, aprendizado e prevenção. Não esconder erros nem inventar causas. Distinguir melhorias propostas de recursos implementados.

## 9. Ciclo incremental e versões

| Versão documental | Objetivo |
|---|---|
| 0.1 | Estrutura inicial e TL;DR preliminar |
| 0.2 | Laboratório 01 completo |
| 0.3 | Laboratório 02 e integração com o 01 |
| 0.4 | Laboratório 03 e arquitetura ampliada |
| 0.5 | Laboratório 04 |
| 1.0 | Revisão integral, TL;DR definitivo e portfólio completo |

A cada bloco: capturar → salvar → revisar → commit → push → verificar no GitHub → explicar. O aluno captura no console; o assistente revisa pelo repositório se houver acesso visual, ou recebe imagens em lotes pelo chat. Não assumir acesso direto à AWS nem prometer leitura visual de PNG antes de verificar. Registrar os nomes no README conforme arquivos reais.

## 10. Critérios de aceite final

- [ ] Mapear todos os repositórios AWS relevantes e ler READMEs integralmente.
- [ ] Consolidar estilo, humor e identidade autoral.
- [ ] Concluir os quatro roteiros e registrar capturas, lacunas e correspondências.
- [ ] Organizar códigos, políticas e testes autorizados.
- [ ] Documentar arquiteturas individuais e consolidada.
- [ ] Criar TL;DR e sumário navegável.
- [ ] Explicar cada imagem em ordem cronológica, com contexto técnico.
- [ ] Documentar problemas e soluções reais.
- [ ] Verificar resultados de sucesso e falha; não inventar métricas nem afirmar testes não realizados.
- [ ] Explicar os quatro laboratórios como um único sistema.
- [ ] Revisar segurança, privacidade e autorização de materiais.
- [ ] Verificar links relativos, imagens, renderização GitHub e consistência dos nomes.
- [ ] Revisar português, precisão técnica e posicionamento profissional.
- [ ] Consolidar commits, arquivos, eventuais limitações e relatório final.

## 11. Próxima ação

Sincronizar o Antigravity e iniciar pelo Laboratório 01, IAM → Funções → role de pré-validação → Permissões. Capturar nome da role e as políticas AWSLambdaBasicExecutionRole e SQSSendMessageToPedidosFIFO. Salvar em `assets/screenshots/lab-01/001-iam-role-prevalidacao.png`. Prosseguir até a captura 006 antes do primeiro commit do bloco IAM. Em seguida, continuar pelos blocos seguintes e pelo Laboratório 02.

O presente plano deverá ser atualizado conforme avançarmos. O README principal permanece separado, destinado à documentação técnica pública do projeto.


## 12. Atualização de execução — 05/12/2026 (v0.3)

- Capturas dos Labs 01 e 02 organizadas em pasta definitiva: 30 e 35 PNG, mais duas referências de arquitetura. Preservados nomes com prefixos lab-01/lab-02 e blobs originais; a pasta coleta ficou vazia.
- Códigos Python das três funções, cinco políticas sanitizadas, payloads e resultados versionados. README aprofundado com diagramas Mermaid, TL;DR, narrativa, evidências e limitações. Roteiros e inventário atualizados.
- Mapeamento inicial dos 57 repositórios visíveis e consulta aos READMEs de projetos de referência (especialmente product-catalog, resilient-order-processor, serverless-order-orchestrator, S3 auto-remediator e Nexus). Padrões observados: TL;DR, diário de bordo, analogias, passo a passo e erros reais. Revisão autoral exaustiva de todo o portfólio ainda pendente; não atribuir esta etapa como concluída integralmente.
- Lab 01: 031 ausente, 020 é captura de registro JSON, 012/024 substituídas pelo código; extra 033. Lab 02: 014–021 e 030 substituídas por texto; 039/040/042/043/047 indisponíveis; 032 dividida em três; 036/037 não mostram conclusão dos envios.
- Implementação dos Labs 03 e 04 realizada em 04/12; coleta documental detalhada pendente. DLQ do teste final não comprovada. Nenhum recurso AWS modificado nesta atualização.
- Originais com identificadores, e-mail/link de cancelamento e nomes de terceiros continuam no repositório desde o push; não foram republicados como imagens destacadas. Revisão de privacidade e autorização das referências da escola segue pendente, inclusive histórico Git.
- Próximo: sincronizar cópia local, coletar Labs 03/04 ainda disponíveis e finalizar v0.4/v0.5/v1.0 sem inventar lacunas.


## 13. Revisão visual — v0.3.1 (05/12/2026)

- Reorganizado o README principal com hierarquia de títulos, navegação, figuras numeradas, legendas, imagens em uma coluna e caminhos relativos. Nenhum bloco details/summary permanece; código integral no apêndice, trechos junto à explicação.
- 59 das 65 capturas são exibidas diretamente. Seis originais ficam descritos, não incorporados, por conterem e-mail, link de cancelamento ou nomes de terceiros: Lab 01 (032), Lab 02 (007, 010, 011, 012, 045).
- Confirmada a estrutura física já publicada: 30 imagens em assets/screenshots/lab-01, 35 em assets/screenshots/lab-02, duas referências em assets/architectures/overview e assets/architectures/lab-02; coleta remota vazia. Nenhum blob de imagem foi alterado.
- Referências de organização: [GitHub — About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes), [Basic formatting](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax), [Best practices](https://docs.github.com/en/contributing/writing-for-github-docs/best-practices-for-github-docs), [Diagrams](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams).
- Privacidade, autorização dos diagramas didáticos, coleta dos Labs 03/04 e revisão final continuam pendentes. Nenhum código foi modificado nesta revisão visual.


## 14. Revisão didática — v0.3.2 (05/12/2026)

- Consultados 14 READMEs de referência do portfólio (incluindo projetos AWS, hub de certificações e um projeto Java usado para comparação de apresentação). O padrão aplicado é arquitetura primeiro, explicação para iniciantes, passos no console, motivo de cada configuração, interpretação de evidências e aprendizados.
- Aprofundadas as 16 etapas dos Labs 01/02; adicionado glossário introdutório, guias de leitura dos códigos e exemplos didáticos separados dos resultados reais.
- Incorporadas as duas imagens de referência fornecidas no início dos respectivos laboratórios, conforme solicitação do autor, com atribuição à Escola da Nuvem e indicação de que mostram o fluxo completo. Autorização de publicação não verificada.
- Somente os quatro blocos integrais do apêndice voltaram a ser recolhíveis. As 59 capturas já exibidas seguem abertas; seis originais continuam reservados por privacidade. Nenhum código, política ou imagem foi alterado. Os outros repositórios foram consultados como inspiração, sem alterações.


## 15. Modularização — v0.3.3 (05/12/2026)

- README principal passou a apresentar o sistema, arquitetura geral, navegação, integração dos capítulos, resultados e limites. Os quatro capítulos estão em labs/lab-01..04/README.md, com links anterior/próximo/início e tabelas de recursos herdados/criados.
- A documentação detalhada dos Labs 01 e 02, suas 59 capturas visíveis, duas arquiteturas de referência, quatro blocos de código recolhíveis e guias de leitura foram transferidos, sem duplicar ou modificar imagens, código e políticas. Conceitos comuns foram centralizados em docs/conceitos-fundamentais.md.
- Capítulos 03/04 têm resumo do fluxo e resultados registrados, não documentação completa; imagens, códigos e políticas ainda pendentes de incorporação. Não inventar evidências.
- Roteiros históricos e estrutura assets/src/policies/tests preservados. Privacidade dos originais e autorização de publicação permanecem pendentes.


## 16. Laboratório 03 — v0.4 (05/12/2026)

- 23 capturas numeradas revisadas visualmente e um diagrama recebido. Capturas permanecem em assets/screenshots/lab-03; arquitetura movida para assets/architectures/lab-03 com o mesmo blob Git.
- README individual aprofundado: identidade, SQS, DynamoDB, permissões, Lambda, EventBridge, testes e aprendizados. 22 imagens abertas e uma reservada por privacidade. Foto 019 coberta por 018, seis outras ausentes.
- Configuração observada: batch size 10 em vez do 1 planejado; visibilidade 70 s e três recebimentos máximos confirmados. Foto 030 posterior ao Lab 04; resultados originais preservados em texto, não reconstruídos.
- Código da Lambda 04 restaurado (sem falha temporária); três políticas transcritas e sanitizadas, padrão de evento, dois payloads e resultados históricos. Nenhuma mudança na AWS; sem alegação de teste de redirecionamento à DLQ.
- README principal e índice de docs atualizados. Labs 01/02 mantidos; Lab 04 ainda pendente. Revisão de privacidade e autorização das referências didáticas continuam pendentes.


## 17. Laboratório 04 e integração — v0.5 (06/12/2026)

- Recebidas 32 capturas numeradas e uma arquitetura; revisão visual concluída. Arquitetura movida para assets/architectures/lab-04 sem modificar o blob. Todas as capturas mantidas com nomes originais.
- Capítulo aprofundado com IAM, filas, Lambdas 05/06, regras, testes e recuperação. Oito imagens ausentes registradas no inventário; logs e status preservados do histórico textual. Ambas as funções têm lote 1, timeout 60 s, filas 70 s e máximo 3 recebimentos. Foto 040 posterior, sem coluna de status.
- Código integral das duas Lambdas fornecido pelo aluno; seis políticas JSON documentais, dois padrões de eventos, quatro payloads e registro separado da falha temporária. Lambda 04 funcional não alterada. Chegada à DLQ e redrive não comprovados.
- README principal, índice, guia de conceitos e revisão integrada atualizados: 120 capturas numeradas, 113 incorporadas, quatro diagramas, seis funções. Os quatro capítulos detalhados e interligados. Nenhum recurso AWS alterado.
- Versão 1.0 reservada à revisão final de publicação, privacidade dos arquivos e histórico e autorização dos diagramas. Não inventar lacunas nem alegar validação em produção.
