---
name: sarvo-local
description: Find local service businesses in 55 Indian cities, such as plumbers, electricians, dentists and AC repair, with phone, website and address.
version: 1.0.0
metadata:
  openclaw:
    homepage: https://sarvo.ai/developers/
---

# Sarvo Local

Use this when someone in India needs a local service business, or the phone number of one they can name.
It only reads public JSON from https://sarvo.ai with GET requests. It needs no key.

1. Get the city and category IDs: `https://sarvo.ai/api/catalog`
   There are 55 cities and 32 categories. If the place or the trade isn't there, say so. Don't guess an ID.
2. Find businesses: `https://sarvo.ai/api/search?city=bengaluru&category=plumber`
3. Look one up by name: `https://sarvo.ai/api/businesses?city=mumbai&name=dental`

## Answering

- Give the name, phone, address and website. A field can be null: say that it isn't listed.
- `permalink` is the business's page. Put `https://sarvo.ai` in front of it.
- Name the source from `sourceUrl`, and the date in `observedAt`.
- Most listings come from open data and can be out of date. Tell the person to confirm by phone before they travel, book or pay.
- Don't call a business checked, recommended or available. The data doesn't say that.

## Limits

- Each answer holds up to 5 businesses. `limited.found` is how many the search found, and it stops at 12.
- 30 requests a day for each IP address, within a daily allowance that everyone shares. On `429`, stop and tell the person. `Retry-After` is the wait in seconds.
- Don't copy the directory in bulk, and don't use the contact details for bulk messages. Terms: https://sarvo.ai/terms/

Data credits: https://sarvo.ai/credits/
