---
name: compra-mais-barato-vigia-preco
description: Vigiar o preço de um produto da Shopee Brasil e avisar quando cair até um valor-alvo, usando o Compra Mais Barato. Use quando a pessoa disser "me avisa se baixar", "quero esse produto por até R$ X", "fica de olho no preço" ou pedir para acompanhar uma oferta. O agente da própria pessoa guarda o produto e o preço-alvo e confere de tempos em tempos; o Compra Mais Barato não guarda contato nem dados pessoais de ninguém.
---

# Compra Mais Barato — vigia de preço

Acompanhe um produto específico até ele chegar no preço que a pessoa aceita pagar, conferindo o preço do dia em vez de chutar tendência.

## Como funciona (explique isso à pessoa)

- Quem guarda o vigia é **você, o agente dela**: produto, link, preço-alvo e data da última conferência ficam na memória/notas dela, sob controle dela.
- O Compra Mais Barato **não** recebe nome, e-mail, telefone ou qualquer dado pessoal, não manda alerta por conta própria e não sabe quem está vigiando o quê. A conferência é uma consulta de preço comum, igual à de qualquer busca.
- Por isso, o aviso acontece quando você conferir e encontrar o preço no alvo — na frequência que a pessoa combinar com você (por exemplo, ao abrir conversa ou numa rotina dela), não em tempo real garantido.

## Passo a passo

1. Registre o vigia com o que a pessoa deu: nome do produto (e link, se ela mandou), preço-alvo e, se ela quiser, prazo máximo de espera. Se faltar o preço-alvo, pergunte; sem alvo não há vigia.
2. Faça a primeira conferência na hora:
   - Com o conector **Achados CMB** ligado: `buscar_produtos` com `consulta` sendo o nome do produto e `quantidade` 4; identifique o mesmo produto (ou o equivalente mais próximo) e anote o preço do dia.
   - Sem o conector: leia `https://app.compramaisbarato.com.br/buscar?q=<produto>`. Para ligar o conector: https://compramaisbarato.com.br/conectar/ (MCP `https://app.compramaisbarato.com.br/mcp`, sem login).
3. Informe o preço de hoje, a distância até o alvo e deixe o vigia anotado de forma visível para a pessoa poder cancelar quando quiser.
4. Em cada conferência seguinte, repita a busca do mesmo produto, compare com o alvo e com a última leitura:
   - **Chegou no alvo ou abaixo:** avise na hora, com preço do dia, data da leitura e link da loja, lembrando que estoque e preço podem mudar rápido.
   - **Caiu, mas não chegou:** só comente se a queda for relevante ou se a pessoa pediu atualização a cada conferência.
   - **Subiu ou sumiu da busca:** registre; se sumir por várias conferências seguidas, avise e ofereça vigiar um equivalente.
5. Encerre o vigia quando a pessoa comprar, desistir ou o prazo combinado vencer — e confirme o encerramento.

## Regras que não se quebram

- Preço é **preço do dia, aproximado**, sempre com a data da conferência; o valor final é o da loja no momento da compra. Nunca prometa que vai baixar nem preveja preço futuro como certeza.
- **Nunca invente** preço, nota, vendas ou histórico. Se a conferência falhar ou o produto não aparecer, diga que não conseguiu confirmar o preço daquela vez.
- Divulgue, ao montar o vigia e ao avisar da queda, que o link é de afiliado do Compra Mais Barato e que o preço para a pessoa não muda por isso.
- Não peça nem guarde dados pessoais para o vigia funcionar: nada de e-mail, telefone, CPF, endereço ou senha. Produto e preço-alvo bastam.
- Não compre pela pessoa quando o preço cair; avise e deixe a decisão e a compra com ela.
- Recuse vigiar itens proibidos ou perigosos: armas, remédios de receita controlada, falsificados, itens adultos, tabaco/nicotina, espionagem e explosivos.
