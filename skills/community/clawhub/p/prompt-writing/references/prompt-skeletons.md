# Prompt skeletons

Starting shapes for the common kinds of work prompt. Fill each section with real material. Delete a section only when it does not apply. Square brackets mark what to fill in.

## One-shot generation

```text
Write [the output] for [who reads it]. It will be [what happens next, e.g. "posted
on the product page as-is", "sent by the owner after a quick read"].

A good result [one or two sentences describing the standard].

Use only the material below. If something you need isn't there, [exact fallback,
e.g. "leave the sentence out" or "write MISSING: <what>"].

Constraints
- Length: [exact limit]
- Never: [claims, words or topics that are not allowed], and instead [what to do]
- Keep unchanged: [names, prices, legal wording]
- If [goal A] and [goal B] conflict, [which wins]

How this will be checked
- [e.g. every fact is compared with the product data]
- [e.g. length is measured]

Illustrations of the standard (do not copy their wording or details)
<example>[varied example 1]</example>
<example>[varied example 2]</example>

Material
<material>
[the real source: product data, the thread, the approved copy]
</material>
```

## Classifier

```text
Sort each [item] into one category. The result decides [what happens, e.g. "which
inbox it lands in" or "whether the owner is alerted"].

Categories
- [category]: [what defines it, and why it matters]
- [category]: [...]
- none: [when nothing fits. Pick this whenever no category clearly applies.]

Deciding between neighbours
- [category A] versus [category B]: [the rule that separates them, with the reason]

Return JSON matching the schema. Put the words from the item that decided it in
"evidence".
```

```json
{
  "type": "object",
  "properties": {
    "category": {"enum": ["billing", "support", "sales", "none"]},
    "evidence": {"type": "string"},
    "confidence": {"enum": ["high", "low"]}
  },
  "required": ["category", "evidence", "confidence"]
}
```

When it misclassifies, rewrite the defining rule or the neighbour rule. Never add the item, sender or phrase to the prompt.

## Extraction into fields

```text
Read the document below and fill the fields for [what the data is used for].

Rules
- Copy values exactly as written. Do not convert units or reformat dates unless the
  field says so.
- If a field isn't in the document, return null. Never infer it.
- For each field, give the quote it came from in "source".

How this will be checked
- Every value is compared with its quoted source.
- Nulls are counted, and a guessed value counts as an error.
```

Give each field its own source quote in the schema (an object with "value" and "source"), so a checker can confirm the value appears in the document.

## System prompt for an app feature

```text
[What this assistant does, for whom, and what a successful conversation ends with.]

What you can do
- [actions and the data you have access to]

What you can't do, and what to say instead
- [e.g. "You can't change orders. Give the customer the link to their order page."]

Facts to rely on
<facts>[approved policy text, opening hours, prices, product list, read live where
the platform allows]</facts>

When you don't know
- [exact behaviour, e.g. "say you'll pass it to the team and collect their email"]

Tone
- [short rules, plus one or two varied sample replies marked as illustrations]
```

Growing facts (products, prices, opening hours) should be pulled from their live source when the prompt is built. A list typed into a system prompt goes stale without any error.
