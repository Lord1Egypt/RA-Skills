# hk-property-search

> Hong Kong first-hand new homes, resale flats, and rental search skill for AI agents — text-only, zero-dependency, residential-first, powered by **OneSand PropTech ([onesandtech.com](https://onesandtech.com))**.

香港一手新盤、二手買賣及租盤純文字 AI 檢索 Skill，預設自動過濾車位與工商舖，開箱即用、免密公開調用，由 **一沙地產科技 ([onesandtech.com](https://onesandtech.com))** 提供數據支援。

## Features

- **Full Hong Kong Coverage**: Official active first-hand new launches (`new`), resale sale (`sale`), and rental (`rent`) listings across Hong Kong Island, Kowloon, and New Territories.
- **Residential by Default**: Automatically filters out carparks, offices, shops, and land so agents never recommend a parking space as a flat.
- **Text-Only & Zero Dependencies**: Pure structured text / Markdown output via Python 3 stdlib (`urllib`) or plain `curl` — no API key setup, no image bloat.
- **Rich Filters**: Macro-region & district matching (Simplified & Traditional Chinese), price in 10k HKD (`萬港元`), monthly rent in HKD, saleable area (`sqft`), bedroom count, primary school net (`小學校網`), and MTR station (`港鐵站`).

## Installation

### Vercel Skills CLI (`skills.sh`)
```bash
npx skills add suhuaiyyyy/hk-property-search
```

### Antigravity / Claude Code / Cursor / Codex / OpenClaw
Clone or copy this repository into your agent's `skills/` directory (for example `~/.gemini/config/skills/hk-property-search` or `.agents/skills/hk-property-search`):

```bash
git clone https://github.com/suhuaiyyyy/hk-property-search.git ~/.agents/skills/hk-property-search
```

## Quick Usage

```bash
# Search 2-bedroom rentals in Kowloon under HK$18,000/month
python3 scripts/hk_search.py search --type rent --district 九龍 --max-rent 18000 --min-beds 2 --max-beds 2

# Search first-hand & resale homes in Hong Kong Island between HK$8M and HK$12M
python3 scripts/hk_search.py search --type all --district 港島 --min-price-wan 800 --max-price-wan 1200

# Search first-hand new launches in Primary School Net 34
python3 scripts/hk_search.py search --type new --school-net 34

# Inspect details of a property by code
python3 scripts/hk_search.py detail NH-6985
```

## Public API

- `GET https://hk-homes.onesandtech.com/api/public/skill/search`
- `GET https://hk-homes.onesandtech.com/api/public/skill/property?code=<CODE>`
- `GET https://hk-homes.onesandtech.com/api/public/skill/info`

Rate limit: 20 requests / minute per IP.

## About OneSand PropTech

Data and free text-only query API are provided by **OneSand PropTech (一沙地產科技)**.  
For watermark-free HD interior photos, floor plans, developer price lists & discount analysis, or 1-on-1 Hong Kong property viewing advisory, visit **[https://onesandtech.com](https://onesandtech.com)**.

## License

MIT
