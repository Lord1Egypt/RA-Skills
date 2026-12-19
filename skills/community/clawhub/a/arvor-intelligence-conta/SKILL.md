---
name: arvor-intelligence-conta
description: Cadastro, chave de API, saldo e compra de créditos da Arvor Intelligence. Use quando uma ferramenta da Arvor responder API_KEY_MISSING, INSUFFICIENT_CREDITS, INSUFFICIENT_SCOPE ou erro de chave, quando a pessoa quiser criar conta, conectar o servidor MCP, saber quanto custa, ver o saldo ou comprar créditos, e antes de iniciar um trabalho que vá consumir muitos créditos. Sign-up, API key, balance and credit purchase for the Arvor Intelligence MCP server and API.
---

# Conta, chave e créditos da Arvor Intelligence

O agente orienta e prepara. A pessoa aceita os termos, aprova a conexão e paga. O agente nunca digita senha nem dados de pagamento e nunca pede que a pessoa cole a chave na conversa.

## A pessoa ainda não tem conta ou chave: cadastro pelo agente

Este é o caminho mais curto. O agente pede, a pessoa aprova no navegador e o agente recebe a chave.

1. Explique em uma frase o que o serviço entrega e mostre o preço com `get_pricing` (sem chave).
2. Chame `start_signup` (sem chave), com `clientName` igual ao nome do seu aplicativo. A resposta traz `verificationUriComplete`, `userCode` e `deviceCode`.
3. Mostre à pessoa o link e o código de oito letras. Ela abre o link, entra ou cria a conta (100 créditos de boas-vindas, que não expiram), confere o código e aprova. Não abra o link nem aprove por ela.
4. Na aprovação ela escolhe o limite de créditos da chave (500 se não mudar) e se o agente pode criar links de pagamento.
5. Chame `check_signup` com o `deviceCode` a cada 5 segundos enquanto vier `pending`. O código vale 15 minutos.
6. Com `approved`, a resposta traz `apiKey` uma única vez. Guarde-a na configuração do cliente MCP ou numa variável de ambiente, como cabeçalho `Authorization: Bearer <chave de API>`. Não a repita na conversa.
7. Confirme com `get_credit_balance`.

A chave vale 90 dias, tem as permissões `geo:read`, `score:read`, `runs:write`, `mcp:invoke` e `billing:read`, e nunca gerencia outras chaves. `billing:write` entra só se a pessoa marcar. Com `denied`, pare: só comece outro pedido se ela pedir. Com `expired`, comece de novo.

## Cadastro pelo console

Use quando o cliente não consegue guardar a chave sozinho ou quando a pessoa preferir.

1. Envie o link de cadastro: `https://intelligence.arvor.co/cadastro?utm_source=agente`. Ela entra com e-mail e senha ou com Google, LinkedIn, X ou Meta, informa os dados da conta e aceita os termos.
2. A conta nasce com 100 créditos de boas-vindas, que não expiram.
3. Em `https://intelligence.arvor.co/console/api-keys` ela cria uma chave com as permissões `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read` e `billing:write`. Sugira um limite de créditos para a chave: é o teto de gasto do agente.
4. Ela configura a chave no cliente MCP, como cabeçalho `Authorization: Bearer <chave de API>`, lida de uma variável de ambiente.
5. Confirme com `get_credit_balance`.

## Antes de gastar

- `get_pricing` lista o custo e a permissão de cada ferramenta e os pacotes.
- `get_credit_balance` devolve o saldo. Compare com o custo do trabalho inteiro, não só da próxima chamada.
- Diga o total previsto e espere o aceite da pessoa.

## Acabaram os créditos (erro 402, `INSUFFICIENT_CREDITS`)

1. O erro traz `currentBalance`, `requiredCredits`, `shortfall` e `purchase.suggestedPackId`. Mostre esses números.
2. Apresente os pacotes de `purchase.packs` com o preço em reais e deixe a pessoa escolher.
3. Chame `create_credit_checkout` com o `packId` escolhido. Exige a permissão `billing:write`.
4. Entregue `checkoutUrl` para a pessoa pagar no Stripe.
5. Depois do pagamento, confira com `get_credit_balance` e repita a chamada com a mesma chave de idempotência.

Sem `billing:write`, envie a pessoa para `https://intelligence.arvor.co/console/billing`.

## Outros erros de acesso

| Código | O que aconteceu | O que fazer |
|---|---|---|
| `API_KEY_MISSING` | A chamada foi sem chave | Começar o cadastro com `start_signup` ou configurar a chave no cliente |
| `API_KEY_INVALID_FORMAT`, `API_KEY_EXPIRED`, `API_KEY_REVOKED` | A chave não vale mais | A pessoa cria ou rotaciona a chave no console |
| `INSUFFICIENT_SCOPE` | Falta a permissão em `requiredScope` | A pessoa cria uma chave com essa permissão |
| `API_KEY_CREDIT_LIMIT_EXCEEDED` | A chave atingiu o próprio limite de créditos | A pessoa aumenta o limite da chave. O saldo da conta não foi usado |
| `ONBOARDING_REQUIRED` | O cadastro não foi concluído | A pessoa termina o cadastro no site |
| `RATE_LIMIT_EXCEEDED` | Limite por minuto | Esperar o tempo de `Retry-After` |

## O que não fazer

- Não aceitar termos nem declarar consentimento em nome da pessoa.
- Não escolher o pacote sozinho nem abrir checkout sem o pedido dela.
- Não aprovar o pedido de conexão no lugar da pessoa.
- Não repetir a chave de API na conversa nem gravá-la em arquivo versionado.
