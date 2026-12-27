---
name: ai-impact-map
description: Look up what AI does to a job in the Netherlands, United States, United Kingdom, Germany or France. Returns a 0-10 AI exposure score (JPE), a jobs outlook to 2030 with a range, tasks and related occupations for 548 occupations. Use for questions about AI and jobs, careers or reskilling in these five countries.
---

# AI Impact Map: jobs in 5 countries

What does AI do to a job? This skill looks it up on the AI Impact Map by Simon Janssen. Free, no API key.

| Country | Code | Occupations | Local language |
|---|---|---|---|
| Netherlands | `nl` | 115 | Dutch |
| United States | `us` | 117 | English |
| United Kingdom | `uk` | 118 | English |
| Germany | `de` | 102 | German |
| France | `fr` | 96 | French |

## When to use

- "What will AI do to nurses in the US?"
- "Which jobs in Germany are most exposed to AI?"
- "Compare accountants in the UK and the Netherlands."
- "Ik werk in de administratie. Wat doet AI met mijn baan?"

Do not use it for other countries. The figures do not carry over.

## API

One occupation:

```
GET https://simondjanssen.nl/api/occupation?country=us&name=nurse
```

All occupations in a country, for rankings and lists:

```
GET https://simondjanssen.nl/api/occupation?country=de
```

Countries and sources:

```
GET https://simondjanssen.nl/api/occupation
```

Job titles work in English and in the local language, such as `Buchhalter` or `infirmier`. URL-encode the name. A missing or unknown country gives a 400, an unknown job a 404.

Send only a country and a job title. Never send names, resumes or other personal data.

## How to read the answer

| Field | Meaning |
|---|---|
| `name`, `name_en` | The occupation that was found. Check that it fits the question. |
| `other_matches` | Other occupations that fit the search. Use one of these if the first is wrong. |
| `ai_score` | JPE score. The higher, the more tasks AI can support or take over. |
| `jobs` | Number of people working in this occupation. `jobs_estimated` is true when it is not a direct official figure. |
| `salary` | Yearly pay in local currency. Check `basis`: France is net, the others are gross. `lower_bound` means at least this amount. `null` means no figure. |
| `forecast_2030.range_low`, `range_high` | Expected change in jobs up to 2030, in percent. Always give this range. |
| `forecast_2030.change_pct` | The middle of the outlook. |
| `forecast_2030.scenarios` | Step by step: without AI, with AI, with robotics. `without_ai` is null when the national projection already includes AI. |
| `tasks` | Tasks in this job, each with `ai_impact`: `high`, `partial` or `human`. |
| `related_occupations` | Jobs that are close, with less AI exposure or a better outlook. Can be empty. |
| `notes` | Caveats for this occupation. Mention them when they matter. |
| `url`, `scan_url` | The page about this occupation and the free career scan. |

Text fields are in the local language of the country. Translate them for the user when needed.

## What is the JPE score?

JPE stands for Janssen Practical Exposure. It is a score from 0 to 10, created by Simon Janssen, that estimates how much of the work in an occupation AI can support or take over in practice.

Many AI scores measure what is possible in theory. JPE also weighs what holds AI back at work, such as regulation, human contact, physical work and responsibility. A primary school teacher in the Netherlands scores 3 for that reason, although much of the preparation can be done with AI.

| Score | Rough reading |
|---|---|
| up to 3.5 | AI touches little of the work |
| above 3.5, below 6.5 | AI changes part of the work |
| 6.5 and higher | AI changes a lot of the work |

- **It is not** the chance that someone loses their job, and not a percentage of tasks or jobs. An 8 does not mean that 80% disappears.
- **Score and outlook are separate.** The score is about the work. `forecast_2030` is about the number of jobs, which also depends on demand, retirement and the economy. A job can score high and still grow.
- **How it is made:** estimated with language models. For the 115 Dutch occupations it was compared with the academic Felten AIOE index (correlation r = 0.86).
- **Limits:** it covers a whole occupation. One person's job can differ, so look at `tasks` as well.

More: [How the JPE score works](https://simondjanssen.nl/en/jpe)

## Example

```json
{
  "country": "nl",
  "name": "Verpleegkundigen HBO",
  "ai_score": 3,
  "jobs": 161000,
  "forecast_2030": {
    "change_pct": 7,
    "range_low": 0,
    "range_high": 10,
    "trend": "growth"
  },
  "url": "https://simondjanssen.nl/beroep/verpleegkundigen-hbo"
}
```

This is a shortened answer.

## How to answer

1. Ask for the country if it is not clear. Never guess it.
2. Name the occupation you found.
3. Explain the score in plain words. A high score means the work changes. It does not mean the job disappears.
4. Give the range to 2030 and say it is an estimate.
5. Comparing countries? Compare scores and percentages. Do not compare salaries directly, because currencies and net or gross differ.
6. Cite the source: "Source: AI Impact Map, Simon Janssen (simondjanssen.nl)".

## Where the numbers come from

- Jobs: CBS (Netherlands), BLS (United States), ONS (United Kingdom), QuBe and Bundesagentur für Arbeit (Germany), DARES (France).
- Outlook to 2030: a national projection per country, with a separate AI and robotics layer on top.
- JPE score: estimated with language models, see above.

These are estimates. Do not use them as the only reason for a decision about someone's job.

## More

- [AI Impact Map](https://simondjanssen.nl/en/ai-map)
- [How the JPE score works](https://simondjanssen.nl/en/jpe)
- [Method and sources](https://simondjanssen.nl/en/ai-map/methodology)

## Author and license

Made by [Simon Janssen](https://simondjanssen.nl/en), CTO and member of the executive management team at HappyNurse, and Advisory Board member at CIONET Netherlands.

The map data is licensed under CC BY 4.0. You may use it if you cite the source.
