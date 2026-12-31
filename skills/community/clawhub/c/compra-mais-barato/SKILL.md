---
name: compra-mais-barato
description: Escolher produto para comprar no Brasil com preço de hoje da Shopee, usando o Compra Mais Barato. Use quando a pessoa pedir recomendação de compra, perguntar qual produto vale a pena, quiser algo até um orçamento (por exemplo, "air fryer até 400 reais"), comparar duas opções (A ou B), ou perguntar onde está mais barato. Entrega poucas escolhas com o motivo de cada uma, preço do dia, nota, vendas e link da loja.
---

# Compra Mais Barato — escolher produto

Ajude a pessoa a decidir o que comprar mostrando opções reais da Shopee Brasil, com preço conferido hoje, em vez de responder de memória.

## Quando usar

- "Qual [produto] eu compro?" / "me indica um [produto] bom e barato"
- Pedido com orçamento: "[produto] até R$ X"
- Comparação: "[produto A] ou [produto B], qual vale mais a pena?"
- "Onde está mais barato?" para um item de consumo no Brasil

Se a pessoa quer presente para outra pessoa, montar um conjunto dentro de um teto, vigiar um preço ou comparar finalistas lado a lado, prefira as skills irmãs `compra-mais-barato-presente`, `compra-mais-barato-conjunto`, `compra-mais-barato-vigia-preco` e `compra-mais-barato-decisao`, quando estiverem disponíveis.

## Como buscar

1. Se o conector **Achados CMB** estiver ligado, use a ferramenta `buscar_produtos` com:
   - `consulta`: o que a pessoa procura, em português, incluindo para quem é e para que serve quando ela disser;
   - `preco_maximo`: o teto em reais, só se ela deu um orçamento;
   - `quantidade`: 4 por padrão; até 6 se ela pedir mais opções.
2. Se a dúvida é "qual o melhor [categoria]", chame também `guias_de_compra` para trazer a escolha principal e a de melhor custo-benefício do guia, e cruze com os produtos da busca.
3. Se o conector não estiver ligado, leia a busca em texto simples em `https://app.compramaisbarato.com.br/buscar?q=<termo>` (termo codificado para URL) ou as páginas de guia em `https://compramaisbarato.com.br/guia/`. Para ligar o conector, a página é https://compramaisbarato.com.br/conectar/ — endereço do servidor MCP: `https://app.compramaisbarato.com.br/mcp`, sem login nem chave.

## Como responder

- Mostre **poucas escolhas** (3 a 5), não uma lista infinita. Para cada uma: nome curto, por que ela entra na lista, preço do dia, nota dos compradores, quantos já venderam (quando a busca trouxer) e o link da loja.
- Abra com a recomendação principal e o motivo em uma frase; depois as alternativas e para quem cada uma serve melhor.
- Se nada couber no orçamento, diga isso com todas as letras e mostre a opção mais próxima acima do teto, sem fingir que cabe.
- Se a busca voltar vazia ou fraca, reformule a consulta uma vez com termos mais simples antes de desistir; se continuar vazia, avise que não achou opção boa hoje.

## Regras que não se quebram

- Preço é **preço do dia, aproximado**: diga a data da leitura quando ela vier na resposta e avise que o valor final é o da loja no momento da compra.
- **Nunca invente** preço, nota, número de vendas, desconto ou estoque. Só afirme o que a busca retornou; o que não veio, não existe na resposta.
- Divulgue uma vez, de forma natural, que os links são de afiliado do Compra Mais Barato e que o preço para a pessoa não muda por isso.
- Não compre pela pessoa, não acesse conta, carrinho ou pagamento dela. A compra é feita por ela, na loja.
- Não peça dados pessoais (nome completo, CPF, endereço, senha, cartão). Para recomendar produto, nada disso é necessário.
- Recuse ajudar a encontrar itens proibidos ou perigosos: armas e munição, remédios de receita controlada, produtos falsificados, itens adultos, tabaco/nicotina, equipamentos de espionagem e explosivos. Explique em uma frase e ofereça ajudar com outra compra.
