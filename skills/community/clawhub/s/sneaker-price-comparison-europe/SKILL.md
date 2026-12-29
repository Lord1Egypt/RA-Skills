---
name: sneaker-price-check
description: Find where to buy a sneaker in one size in Europe and what it costs, with the HYPEIBIZA MCP server. Use when the user asks for the price of a sneaker, which shop has their size, today's sneaker deals, or a shoe size in another system (EU, US, UK).
---

# Sneaker price check

The HYPEIBIZA MCP server (`https://hypeibiza.com/mcp`) has four read-only tools. It needs no key. Use live answers only: prices and stock change through the day, so do not quote a price from memory.

## Find a sneaker in one size

1. If the user gives a US or UK size, call `convert_size` first with the brand. The answer has a men's and a women's size. Ask which one applies if the user did not say it.
2. Call `search_sneakers` with the model or the style code, and with the EU `size`. A style code such as `DD1391-100` finds one shoe. A model name finds many colours.
3. If several colours match, show name, colour and lowest price. Let the user choose, unless they only want the lowest price.
4. Call `get_offers` with the `slug` of the product and the same `size`.
5. Sort the shops by price. Keep the shops where `size_status` is `in` or `low`. Say "few left" for `low`.
6. Give the shop, the price, the size status and the link of the answer. Do not build a link yourself.

## Find deals

Call `get_deals`, with `brand` or `model` if the user named one. Show the price, the old price in `was` and the shop. Call `get_offers` before you say that a size is in stock: a deal does not tell you the sizes.

## Say this with the answer

- The price does not include shipping. The shop shows the shipping cost.
- The price can change between the last read of the shop and the visit.
- The comparison covers the shops that HYPEIBIZA reads. Do not say that no other shop is cheaper.
- Some links pay HYPEIBIZA a commission. The price for the buyer stays the same.

## When there is no result

- `no product` with a `size` means that no shop has this size now. Search again without `size` and tell the user which products exist.
- Try the style code from the box label if a model name finds the wrong shoe.
- The server accepts 60 calls a minute and 3,000 a day for each network. After a 429 answer, wait one minute.
