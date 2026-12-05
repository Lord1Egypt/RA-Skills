---
name: allrecipes-research
description: Search and compare published AllRecipes recipes using ingredients, timing, ratings, authors, and reader reviews. Use for source-backed recipe discovery, not original recipe drafting or allergy, medical, or food-safety advice.
allowed-tools: Bash(scripts/crawlora.sh:*)
---

# AllRecipes research

Find recipes for a cooking request, then compare AllRecipes' recipe details and
bounded reader-review evidence. AllRecipes is the only source in this skill;
it does not compare grocery prices or restaurant menus.

Use only the bundled helper for this skill's documented routes. Set
`CRAWLORA_API_KEY` in the environment; never place a key in a command argument
or recipe URL.
Keep calls bounded to the user's recipe question. Do not use this skill for
bulk collection, dataset construction, or AI/LLM training data.
For exact route parameters and response fields, read
[reference/endpoints.md](reference/endpoints.md).

## Search and resolve recipes

1. Clarify the dish or ingredients and practical preferences such as cook time,
   servings, method, or cuisine. Do not infer dietary or allergy safety from a
   title or incomplete ingredient list.
2. Search with `/allrecipes/search`. Results are cards for recipes and articles;
   keep the two types separate. Each search page contains up to 24 cards. Follow
   the returned `next_offset` exactly when the user asks for more results, and
   report how many pages or cards you inspected. A full page can be followed by
   an empty page; do not claim complete coverage until you reach the short or
   empty page. No sort or filter was verified, so do not invent those params.
3. Use canonical recipe URLs returned by search with `/allrecipes/recipe`.
   Preserve title, authors and `reviewed_by` attribution, source URL,
   preparation/cook/total times, servings and yield, ingredient text and
   quantities, ordered steps, nutrition label, and publication/update dates when
   present. Do not merge recipe versions with different ingredients or yields.
4. Use `/allrecipes/reviews` only when the user wants reader feedback. Start
   with one bounded page. Keep the returned sort and filters unchanged when
   following `next_cursor`; do not treat a small review sample as
   representative of all cooks.
5. Use `/allrecipes/categories` or `/allrecipes/cuisines` to discover native
   category and cuisine URLs, then pass a returned URL to `/allrecipes/taxonomy`.
   Get author URLs from a recipe's `authors` or `reviewed_by` fields and pass
   those to `/allrecipes/author`.

## Compare and report

- Compare recipe fit, time, yield, ingredients, source rating, rating count,
  and observed review themes. State when a field is missing or only a small
  review sample supports a theme.
- Search-card ratings are read from the displayed stars at half-star
  precision; use recipe detail for the exact aggregate rating and count.
- Treat AllRecipes ratings and reviews as source-specific user feedback, not a
  quality guarantee. Keep editorial articles separate from recipe records.
- Attribute nutrition values to the source and retain serving context. Do not
  claim a recipe is safe for an allergy, medical condition, or restricted diet;
  ingredients and nutrition data may be incomplete. Do not provide medical or
  food-safety advice.
- This skill reads public pages through the Crawlora API. It does not submit
  reviews, post content, buy ingredients, or change an account.

```sh
scripts/crawlora.sh /allrecipes/search q="one-pan chicken"
scripts/crawlora.sh /allrecipes/recipe url="https://www.allrecipes.com/recipe/239243/one-pan-chicken-dinner/"
scripts/crawlora.sh /allrecipes/reviews doc_id=6601595 limit=5 sort=newest
scripts/crawlora.sh /allrecipes/categories
```
