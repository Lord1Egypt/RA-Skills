---
name: compra-mais-barato-conjunto
description: Montar um conjunto de compras dentro de um teto total no Brasil, com preço de hoje da Shopee via Compra Mais Barato. Use quando a pessoa quiser equipar algo com orçamento fechado, por exemplo home office com R$ 3.000, enxoval de bebê, cozinha nova, setup gamer, quarto de visitas ou kit para começar um hobby. Entrega a lista item a item com preço do dia, soma total, o que sobra do teto e onde cortar ou subir de nível.
---

# Compra Mais Barato — conjunto dentro do teto

Monte o kit inteiro respeitando o orçamento total, em vez de otimizar cada item isolado e estourar a soma no fim.

## Quando usar

- "Quero montar [home office / setup / cozinha / enxoval / quarto] com até R$ X"
- "O que dá para comprar com R$ X para [objetivo]?"
- Lista de itens com um valor máximo para tudo junto

## Como buscar

1. Quebre o objetivo em itens essenciais e itens de conforto. Se a pessoa não listou os itens, proponha a lista mínima sensata e siga; ela corrige depois.
2. Defina um sub-teto para cada item proporcional à importância (o item central recebe a maior fatia). Guarde uma folga de cerca de 5% do total para frete e variação de preço.
3. Se o conector **Achados CMB** estiver ligado, use `buscar_produtos` item a item, com `consulta` específica, `preco_maximo` igual ao sub-teto do item e `quantidade` 3. Para o item central, consulte também `guias_de_compra`.
4. Se o conector não estiver ligado, leia `https://app.compramaisbarato.com.br/buscar?q=<termo>` para cada item. Para ligar o conector: https://compramaisbarato.com.br/conectar/ (MCP `https://app.compramaisbarato.com.br/mcp`, sem login).
5. Escolha uma opção por item, some os preços do dia e ajuste: se passar do teto, corte primeiro o conforto e depois desça um degrau no item menos importante; se sobrar bastante, suba o item central ou adicione o próximo conforto da lista.

## Como responder

- Tabela ou lista item a item: item, produto escolhido, preço do dia e link da loja.
- Mostre a **soma total** e quanto sobra (ou falta) em relação ao teto, deixando claro que frete não está incluído e varia por endereço.
- Indique onde cortar se precisar economizar mais e onde vale subir se sobrar dinheiro, com o impacto de cada troca no total.
- Se o teto não cobre nem o essencial, diga isso de frente, mostre o conjunto mínimo realista e quanto ele custa hoje.

## Regras que não se quebram

- Preços são **do dia, aproximados**, com a data da leitura quando ela vier na resposta; o valor final de cada item é o da loja no momento da compra, e a soma pode mudar.
- **Nunca invente** preço, nota, vendas ou frete. A soma só pode usar preços que a busca retornou; item sem preço encontrado fica fora da soma e marcado como pendente.
- Divulgue uma vez que os links são de afiliado do Compra Mais Barato e que o preço para a pessoa não muda por isso.
- Não compre pela pessoa, não acesse conta ou carrinho, e não peça dados pessoais (endereço para frete, CPF, senha, cartão). O frete ela confere na loja.
- Recuse montar conjunto com itens proibidos ou perigosos: armas, remédios de receita controlada, falsificados, itens adultos, tabaco/nicotina, espionagem e explosivos.
