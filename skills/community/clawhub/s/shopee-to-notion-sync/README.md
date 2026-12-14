# Shopee to Notion Sync 1.0.1

A skill consulta a API de afiliados da Shopee Brasil e prepara uma prévia das alterações em uma base do Notion. A prévia faz consultas externas. A gravação exige confirmação na mesma sessão.

## Migração da versão 1.0.0

- Use Node.js 22 ou superior. O pacote usa apenas módulos nativos e dispensa instalação de dependências.
- A configuração vem do ambiente do processo. O script deixou de carregar arquivos de credenciais do computador.
- Substitua chamadas antigas com argumentos posicionais pelo fluxo em duas etapas abaixo. Automações que gravavam sem confirmação precisam ser adaptadas.
- O nome da skill agora coincide com o identificador do ClawHub, `shopee-to-notion-sync`. Se a configuração do agente usava a chave `shopee_notion_sync`, ajuste a chave.
- A integração usa a versão 2025-09-03 da API do Notion. Mantenha o ID da base. A skill identifica a fonte de dados e interrompe a operação se não houver exatamente uma.

## Configuração

Defina estas quatro variáveis no ambiente protegido do processo que executa o Node. Se usar um ambiente isolado do OpenClaw, configure as variáveis nele. Não inclua valores de credenciais no pacote ou na conversa.

| Variável | Uso |
| --- | --- |
| SHOPEE_APP_ID | Identificador numérico do aplicativo de afiliados da Shopee Brasil |
| SHOPEE_SECRET | Chave usada para assinar as consultas à Shopee |
| NOTION_TOKEN | Token da integração do Notion com acesso apenas à base necessária |
| NOTION_DATABASE_ID | ID da base, com ou sem hifens. Use o ID da base, sem a URL ou o ID da visualização |

Use uma integração do Notion com leitura, inserção e atualização de conteúdo. Compartilhe apenas a base pretendida com ela. Prepare as colunas abaixo antes do primeiro uso.

| Coluna no Notion | Tipo | Conteúdo recebido |
| --- | --- | --- |
| id | Número | Identificador único do produto na Shopee |
| nome | Título | Nome do produto |
| valor | Número | Preço mínimo |
| valor da comissão | Número | Comissão |
| categoria | Seleção | Opção Shopee |
| url da imagem | URL | Imagem |
| link do produto | URL | Página do produto |

## Uso no OpenClaw

Peça, por exemplo, “Prepare uma prévia de 5 tênis de corrida da Shopee para sincronizar no Notion”. Confira a lista e autorize apenas se quiser aplicar aquelas alterações. O agente precisa de execução com entrada interativa e acesso à sessão pelo recurso process. Um pedido comum de pesquisa não deve acionar a sincronização.

## Uso direto pelo terminal

Na pasta da skill, inicie o programa sem argumentos.

```sh
node jobs/sync-shopee-notion.js
```

Em até um minuto, digite uma linha JSON e pressione Enter.

```json
{"keyword":"tênis de corrida","limit":5,"target":"shopee_produtos"}
```

Apenas a palavra-chave é obrigatória. O limite padrão é 10, com mínimo de 1 e máximo de 50. O destino fixo é shopee_produtos.

1. Confira a prévia. Cada item indica criação (`create`) ou atualização (`update`). As sete colunas da tabela serão preenchidas ou substituídas. Um link nulo limpa a coluna correspondente. As demais colunas permanecem intactas.
2. Para cancelar, digite `{}` e pressione Enter. A sessão também cancela se a entrada fechar ou se passarem três minutos.
3. Para gravar, substitua o valor do exemplo abaixo pelo código exibido em `confirmationCode` e envie a linha na mesma sessão. O código vincula a resposta à prévia atual. Ele não autentica uma pessoa.

```json
{"confirm":"código da prévia atual"}
```

A saída final inclui contagens de criados, atualizados, falhas e itens ignorados (`skipped`). Uma busca sem resultados retorna `empty`. O resultado `cancelled` indica que a sessão terminou sem aplicar a prévia.

## Dados e falhas

A palavra-chave e o limite vão para https://open-api.affiliate.shopee.com.br/graphql. As consultas à base e as gravações usam https://api.notion.com. Os links recebidos dos produtos são dados e não são acessados pelo programa. A prévia contém dados de produtos e pode ficar no histórico do terminal ou do agente.

A skill bloqueia identificadores duplicados ou inválidos. Antes de gravar, confere de novo a fonte e a página de cada produto. Se a página mudou, o item recebe `PREVIEW_OUTDATED`. Evite execuções simultâneas. A consulta e a gravação são operações separadas e o lote não é uma transação.

Se aparecer `incomplete`, algumas alterações podem já ter sido aplicadas. Confira a base e solicite uma nova prévia. Em caso de falha de rede durante uma gravação, verifique também o item que falhou. O programa não repete a gravação automaticamente.

## Licença

MIT-0
