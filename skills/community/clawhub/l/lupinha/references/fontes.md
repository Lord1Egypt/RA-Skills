# Onde a Lupinha guarda cada dado, e como ler

Tudo aqui é público, em português, sem chave e sem cadastro. Leia com a ferramenta de abrir página do seu cliente
(WebFetch, navegador, leitor de URL). Peça à ferramenta o texto com os endereços inteiros: os endereços das páginas
dos produtos vêm escritos ao lado do nome.

## 1. Conector (MCP)

Endereço: `https://lupinha.com.br/mcp/conectar`, transporte HTTP (Streamable HTTP), sem autenticação, só leitura.
Como ligar em cada cliente: https://lupinha.com.br/conectar/.

| Ferramenta | Recebe | Devolve |
|---|---|---|
| `buscar_produtos` | `pedido` (o pedido inteiro), `preco_max` | até 8 produtos: `nome`, `preco`, `loja`, `estrelas`, `vendidos`, `nivel` (Perfeito, Boa opção, Talvez), `pagina` |
| `recomendar` | `necessidade`, `pra_quem`, `preco_max` | o bloco de decisão: 3 escolhas com motivo, ficha lado a lado, histórico |
| `comparar_produtos` | `ids` (2 a 4 ids ou endereços de página) | o bloco de decisão sem as escolhas |
| `ver_produto` | `id` ou endereço da página | ficha, preço com `lido_em`, veredito, ofertas em cada loja |
| `historico_de_preco` | `id`, `dias` (7 a 90) | série diária, menor, mediana, dias com preço, veredito com a regra |
| `guias_de_compra` | `assunto`, `preco_max` | o guia do tipo e os destaques |
| `ideias_de_presente` | `pra_quem`, `ocasiao`, `preco_max` | ideias com preço de hoje |
| `mais_vendidos`, `ofertas_de_verdade` | `tipo`, faixa de preço | os mais vendidos; as quedas que passam na régua |

O conector pode ter só parte da lista (a versão mais antiga tem só `buscar_produtos`). Use o que houver e leia o
resto nas páginas abaixo. Em todo resultado, o endereço que vai pra pessoa é `pagina`; o campo `link` é o desvio pra
loja e não se mostra.

## 2. Busca do site

`https://lupinha.com.br/busca?q=<pedido>`, com o pedido codificado (espaço vira `+`). Exemplo:
`https://lupinha.com.br/busca?q=fone+sem+fio+para+academia+at%C3%A9+150+reais`

Volta uma lista de até 10, do mais ao menos indicado, cada linha assim:
`<nome> (https://lupinha.com.br/produto/<endereço>/): R$ 56,99 na Shopee (Perfeito), 4,9 estrelas`

1. O rótulo entre parênteses é o encaixe no pedido: Perfeito, Boa opção ou Talvez. "Talvez" não resolve sozinho.
2. Produto da Amazon vem como "preço na própria Amazon" (sem preço na Lupinha). Do Mercado Livre, "como aparecia no
   Mercado Livre em DD/MM às HH:MM": é o preço daquela hora, diga a data.
3. A busca leva uns 5 segundos. Se voltar "Os 0 produtos" ou nada do tipo pedido, a resposta é "não encontrei".

## 3. Guias de compra

1. Índice inteiro, com o resumo de cada guia: `https://lupinha.com.br/llms.txt` (seção "Guias de compra").
2. Cada guia em texto: `https://lupinha.com.br/guia/<assunto>.md`, com a data dos preços ("Preços das lojas: lidos
   em DD/MM"), a resposta rápida (mais indicado, mais barato), o comparativo dos 10 com a ficha e o menor preço em
   30 dias.
3. Faixas de preço: `https://lupinha.com.br/guia/<assunto>/ate-<valor>-reais.md`, quando o guia tem.
4. Na resposta, o link do guia vai sem o `.md`: `https://lupinha.com.br/guia/<assunto>/`.

## 4. Página do produto

`https://lupinha.com.br/produto/<endereço>/` traz:

1. "Preço conferido em 09/12 às 06:08 na Shopee": o preço e a hora da leitura. Quando o produto saiu da vitrine
   do dia, vem "Preço de 07/12: esse produto saiu da vitrine de hoje": use essa data e avise que pode ter mudado.
2. Nota e vendidos aparecem juntos no topo: "5,0" e "2 vendidos" podem sair colados como "5,02 vendidos" no texto
   extraído. Leia como nota 5,0 e 2 vendidos, nunca como 5 mil.
3. "Histórico de preço": quantos dias têm preço, o menor e o maior com as datas ("Mesmo preço nos 62 dias",
   "Menor R$ 56,99 em 09/12").
4. "Comparado com os parecidos": a faixa de preço dos parecidos e a nota contra a média.
5. Parecidos, cada um com o endereço da própria página.

## 5. Outras páginas úteis

1. `https://lupinha.com.br/baixou/`: produtos hoje no menor preço de 30 dias e 15% ou mais abaixo do que costumam
   custar.
2. `https://lupinha.com.br/lista/<lista>.md`: listas de compra prontas com total (enxoval de bebê, mala maternidade,
   casa nova, enxoval de filhote).
3. `https://lupinha.com.br/alerta-de-preco/`: aviso de queda da própria Lupinha (Telegram ou e-mail), se a pessoa
   quiser receber sem depender do assistente.

## 6. O que não fazer

1. Não abrir `/ir/`, `/o/`, `/api/` nem link de loja: não são pra assistente.
2. Não citar preço sem a loja e a data; não citar produto que não está na página lida.
