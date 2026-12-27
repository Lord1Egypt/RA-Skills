---
name: in-rent-vs-buy
description: Compare renting and buying a home using EMI, price, rent and expected price growth (rent vs buy, flat kharidna, EMI, home loan)
homepage: https://www.incometax.gov.in
metadata:
  {
    "openclaw": { "emoji": "⚖️" },
    "india":
      {
        "area": "housing-property",
        "access": "document",
        "languages": ["en", "hi"],
        "users": ["salaried", "young professionals"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rent versus buy calculator

## When to use

- "Flat kharidna better hai ya rent pe rehna?"
- "Rent or buy a 80 lakh flat in Pune?"
- "EMI aur rent compare karo"

## What you need

Flat price, down payment, loan interest rate and tenure, current monthly rent, rent growth per year, expected price growth per year, and how many years the user plans to stay. Ask for each missing number; offer clearly labelled example values only if the user says to assume.

## Steps

1. Compute the EMI from loan amount, rate and tenure with the standard EMI formula.
2. Add the cost of buying: down payment, stamp duty and registration, brokerage, maintenance, property tax, and loan interest. Ask the user for these amounts. Do not guess stamp duty; use the in-stamp-duty-calc skill.
3. Compute the cost of renting: rent over the years with the growth rate, and assume the down payment is invested at a rate the user chooses.
4. Compare the net position after the planned years: value of the flat minus loan left minus total cost, against the invested amount minus rent paid.
5. Show a small table by year 5, 10 and the planned stay. List the assumptions in one block and say that a small change in price growth or rate flips the answer.
6. Mention that home loan interest and principal can have tax benefits and send the user to the Income Tax page to check current limits. Do not give investment advice.

## Privacy

Do not keep income, loan or address details after the reply.

## Reply

Reply in the user's language. First line: which option costs less over the stay, and by how much. Then the table, the assumptions and the next action.

## Sources

https://www.incometax.gov.in
