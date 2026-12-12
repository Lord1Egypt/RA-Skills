# Localizations and countries

## A localization is keyword space, not a translation

Each App Store localization has its own name (30), subtitle (30) and keyword field (100). A storefront reads more than one localization. Apple publishes which, in its "App Store localizations" table: https://developer.apple.com/help/app-store-connect/reference/app-store-localizations/

Examples from that table (fetched November 2026):

| Storefront | Default | Also reads |
|---|---|---|
| United States | English (U.S.) | Arabic, Chinese (Simplified, Traditional), French, Korean, Portuguese (Brazil), Russian, Spanish (Mexico), Vietnamese |
| Canada | English (Canada) | French (Canada) |
| Germany | German | English (U.K.) |
| Switzerland | German | English (U.K.), French, Italian |
| Mexico | Spanish (Mexico) | English (U.K.) |
| Brazil | Portuguese (Brazil) | English (U.K.) |
| Japan | Japanese | English (U.S.) |
| South Korea | Korean | English (U.K.) |
| India | English (U.K.) | Hindi, Bengali, Tamil, Telugu, Urdu and six more |
| Saudi Arabia, UAE | English (U.K.) | Arabic |

What this means in practice:

- **English (U.K.) is read in 172 of 175 storefronts and is the default in 135**, wherever the local language has no App Store localization. Its keyword field is some of the most valuable space you have. Don't leave it as a copy of English (U.S.).
- **The U.S. storefront reads Spanish (Mexico), Russian, Korean and others.** Those localizations can carry English or local searches for U.S. users, in addition to their home country.
- **The table is not the whole truth.** We measured Russian being indexed in Kazakhstan although Apple's table lists only English (U.K.) there. When rank data disagrees with the table, trust the rank data.

## Choose countries by doors, not market size

Generic advice ranks markets by size and revenue: US, UK, Germany, Japan first. For a new app that sends you into the most crowded rooms.

Instead, per country:

1. List the searches for the app's job in that country's language or languages. Locals use different words: "Haushaltsbuch", not "budget tracker".
2. Check each for a door: is the name still free?
3. Get demand where you can.
4. Rank countries by **demand × door**, not by market size.

A name taken in the US is often free in Germany, Brazil or Japan. The apps that rank in many countries at once translate the name itself per storefront, with the search first in the local language.

## Per localization, write

- **Name:** the local door first, in the local language. The brand can follow or be dropped.
- **Subtitle:** the next local search.
- **Keyword field:** local searches, then English ones the storefront also reads (where English is the secondary localization), without repeating words already in the name or subtitle.
- **Description:** natural local language. AI assistants retell it.

## Adding a localization the app doesn't have

1. Find which storefronts would read it, using Apple's table above. With Lazy ASO: `missing_localizations`.
2. Find doors in those storefronts. With Lazy ASO: `doors` / `keyword` with `new_localization: true`.
3. Write it, measure it, save it, then upload after the user says yes. With Lazy ASO: `check_listing` → `save_draft` → `upload_draft`.

Adding a localization never removes anything from existing ones. It's the cheapest way to get more keyword space.
