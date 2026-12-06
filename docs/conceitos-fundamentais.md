# Conceitos fundamentais — antes de entrar nos laboratórios

[← Página inicial](../README.md) · [Começar pelo Lab 01](../labs/lab-01/README.md)

## Se você está chegando agora na AWS, comece por aqui

Não precisa conhecer todos os serviços para acompanhar este projeto. Pense primeiro em uma loja: recebemos pedidos, conferimos os dados, guardamos o trabalho até alguém poder executá-lo e avisamos outros setores quando algo acontece. Cada serviço tem uma responsabilidade nessa história.

| Serviço ou termo | Explicação simples | Onde aparece |
|---|---|---|
| Região (us-east-1) | Localidade da infraestrutura AWS utilizada. | Recursos regionais dos laboratórios. |
| Sandbox | Conta de aprendizado com permissões e recursos limitados. | Ambiente usado nas aulas. |
| API Gateway | Porta HTTP para receber pedidos. | Lab 01. |
| Lambda | Executa uma função quando é chamada. | Labs 01 a 04. |
| SQS | Guarda mensagens até o consumidor poder trabalhar. | Labs 01 a 04. |
| EventBridge | Recebe e roteia fatos da aplicação por regras. | Lab 01 e etapas seguintes. |
| S3 | Armazena arquivos como objetos. | Lab 02. |
| DynamoDB | Banco de dados gerenciado para consultar registros. | Labs 02 a 04. |
| SNS | Distribui notificações aos assinantes. | Lab 02. |
| IAM | Controla quem pode realizar quais operações. | Labs 01 a 04. |
| CloudWatch Logs | Guarda registros que ajudam a acompanhar execuções. | Labs 01 a 04. |
| Boto3 | SDK para chamar APIs da AWS a partir de Python. | As seis funções. |

Um **evento** é uma informação sobre algo que aconteceu; uma **mensagem** carrega dados para processamento. **Síncrono** significa que o chamador aguarda a resposta da operação; **assíncrono** significa que o processamento pode acontecer depois, sem manter o cliente esperando por todo o fluxo. Nesta arquitetura, o POST recebe uma confirmação de enfileiramento e os passos seguintes acontecem de forma assíncrona.

A proposta de leitura é: entenda o desenho, conheça o serviço, acompanhe a configuração, observe as capturas e só depois leia o código completo. Não é um tutorial de implantação automatizada: é uma reconstrução didática dos passos registrados no ambiente educacional, com os nomes e parâmetros que efetivamente utilizamos. Para reproduzir em outra conta, será necessário adaptar recursos, permissões, custos e endpoints.

## Ordem recomendada

Leia os capítulos na ordem 01 → 02 → 03 → 04. Os recursos de cada etapa serão reutilizados na etapa seguinte. Se encontrar um termo novo, volte a este guia ou às explicações específicas de cada capítulo.

## Como ler as evidências

Cada figura tem um identificador estável, por exemplo **01.029**, correspondente ao arquivo `lab-01-029-...`. As evidências aparecem diretamente abaixo da explicação técnica de cada etapa, em uma coluna, com legenda. As 120 capturas estão organizadas por laboratório; 113 são incorporadas diretamente nos READMEs individuais. Sete originais contendo e-mail, link de cancelamento ou nomes de outros alunos ficam descritos, mas não são exibidos até revisão de privacidade.

> [!NOTE]
> Algumas telas foram capturadas retrospectivamente em 05 e 06/12/2026 e já mostram recursos dos laboratórios posteriores. Uma configuração de DLQ não demonstra um teste de redirecionamento bem-sucedido. As lacunas estão registradas no inventários de evidências dos [Labs 01 e 02](./inventario-evidencias-labs-01-02.md), [Lab 03](./inventario-evidencias-lab-03.md) e [Lab 04](./inventario-evidencias-lab-04.md).

> [!IMPORTANT]
> Os originais enviados ao repositório não foram alterados. Identificadores de sandbox, endpoints e metadados podem aparecer nas capturas; a revisão de exposição dos arquivos e do histórico Git ainda está pendente. Não use os endpoints do laboratório como ambiente de testes público.

[Inventário de evidências](inventario-evidencias-labs-01-02.md) · [Lab 01](../labs/lab-01/README.md)
