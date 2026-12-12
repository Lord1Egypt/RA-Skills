# Bloco de decisão (versão 1)

É o mesmo dado que a ferramenta `recomendar` e `comparar_produtos` do conector da Lupinha devolvem. Se veio do
conector, use como veio e acrescente `pedido`. Se você montou pelas páginas do site, siga este formato.

## 1. Campos

| Campo | O que é |
|---|---|
| `tipo`, `versao` | `"bloco_de_decisao"`, `1` |
| `titulo` | o título da página, ex.: `"Cadeira de escritório até R$ 800"` |
| `pedido` | `{texto, teto, pra_quem}`: o que a pessoa quer, o teto em reais (número ou `null`) e pra quem |
| `escolhas[]` | até 3: `{escolha, motivo, id, custa_a_mais?}`; `escolha` é "Mais indicada", "Mais barata que resolve" ou "Um degrau acima"; `custa_a_mais` em reais contra a mais indicada (negativo quando custa menos) |
| `produtos[]` | 2 a 6, na ordem de indicação: `id`, `nome`, `preco` (número), `loja`, `pagina`, `lido_em` (`"DD/MM"` ou `"DD/MM HH:MM"`), e se houver: `foto`, `encaixe_no_pedido` (Perfeito, Boa opção), `avaliacao_na_loja` `{estrelas, avaliacoes}`, `vendidos_na_loja`, `veredito_preco` |
| `veredito_preco` | `{rotulo, frase, dias_com_preco, menor_90d, menor_em, mediana_90d, serie[{dia, preco}]}`; só o que leu |
| `ficha_lado_a_lado[]` | `{campo, valores[]}`, um valor por produto na ordem de `produtos`; `"não informado"` quando falta |
| `o_que_muda[]` | até 3 frases com número: mais barato, mais estrelas, mais vendido |
| `guia` | `{titulo, url}` do guia do assunto na Lupinha, ou `null` |
| `conjunto` | só no modo conjunto: `{teto, itens[{necessidade, id, troca_mais_barata?, troca_melhor?}]}` com ids de `produtos` |

`id` pode ser o fim do endereço da página (ex.: `s58265384288`) ou qualquer texto único; só precisa casar entre
`escolhas`, `produtos` e `conjunto`.

## 2. Exemplo curto

```json
{"tipo": "bloco_de_decisao", "versao": 1, "titulo": "Air fryer pra família até R$ 400",
 "pedido": {"texto": "air fryer pra família de 4", "teto": 400, "pra_quem": "família de 4"},
 "escolhas": [
  {"escolha": "Mais indicada", "id": "a1", "motivo": "6,5 L, cabe comida pra 4 de uma vez; 1º no encaixe da Lupinha"},
  {"escolha": "Mais barata que resolve", "id": "a2", "motivo": "5,5 L, a menor das que servem pra 4", "custa_a_mais": -109.1}],
 "produtos": [
  {"id": "a1", "nome": "Air Fryer Britânia 6,5L Redstone", "preco": 399.0, "loja": "Shopee", "lido_em": "09/12 06:08",
   "pagina": "https://lupinha.com.br/produto/air-fryer-britania-6-5l-cesto-quadrado-redstone-1700w-s58265384288/",
   "encaixe_no_pedido": "Perfeito", "avaliacao_na_loja": {"estrelas": 5.0},
   "veredito_preco": {"rotulo": "Acima do menor", "frase": "R$ 20,00 acima do menor dos 65 dias (R$ 379,00 em 29/10)",
                      "dias_com_preco": 65, "menor_90d": 379.0, "menor_em": "29/10"}},
  {"id": "a2", "nome": "Air Fryer Philco 5,5L PAF55B", "preco": 289.9, "loja": "Shopee", "lido_em": "09/12 06:08",
   "pagina": "https://lupinha.com.br/produto/air-fryer-philco-5-5l-revestimento-redstone-1500w-paf55b-s19999723740/"}],
 "ficha_lado_a_lado": [{"campo": "Capacidade", "valores": ["6,5 L", "5,5 L"]}],
 "o_que_muda": ["A Philco custa R$ 109,10 a menos e tem 1 L a menos."],
 "guia": {"titulo": "Qual a melhor air fryer?", "url": "https://lupinha.com.br/guia/air-fryer/"}}
```

## 3. Veredito do preço

1. "Menor preço em 90 dias": hoje igual ao menor do histórico.
2. "Abaixo da mediana", "Na mediana", "Acima da mediana": hoje contra a mediana dos dias guardados (do conector).
3. Pela página do produto (menor, maior e dias, sem mediana): "Menor dos N dias", "Acima do menor" (com quanto e a
   data do menor) ou "Mesmo preço nos N dias".
4. "Histórico insuficiente": menos de 14 dias com preço, ou loja sem histórico (Amazon, Mercado Livre).
5. A `frase` diz a regra e os números; o `rotulo` é curto.
