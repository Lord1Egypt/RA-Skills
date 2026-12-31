# POI Research & Format-A Note-Writing Guide (Skill v1.7.0)

Use this reference to differentiate how you research places, structure all four HaoToo note tiers in **Format A**, and estimate Credits.

---

## 1. Research Angles by POI Type

Avoid copying a uniform metadata card for every place. Prioritize what makes each venue memorable and practical for the traveler's real group:

### Museums, Galleries & Historical Landmarks
- **Signature highlights ("must-see")**: The 2–4 flagship artifacts, halls, or architectural stories that justify visiting.
- **Historical / cultural meaning**: 1–2 vivid sentences explaining *why* this site matters rather than dry encyclopedia dates.
- **Hard constraints**: Closed days (often Monday in China/Europe/Japan, or Tuesday for certain sites), last-entry cut-off, and advance timed-ticket windows (e.g., 7 days ahead at 20:00).
- **On-site pacing**: Best entry gate, gallery sequence, or accessibility caveat (e.g., steep tower stairs for older parents).

### Restaurants, Cafes, Bars & Food Markets
- **Named vetted spots ONLY**: Always recommend real, well-reviewed local restaurants or classic shops with verified locations — **never** write generic placeholders like `"find a noodle shop near the hotel"`.
- **Must-order dishes / drinks**: 2–4 concrete house specialties (with local names when helpful for ordering).
- **Timing, spice & queue strategy**: Opening/midday-break windows, when queues spike, reservation vs. walk-in arrival times, spice/dietary adjustments.
- **Price tier & deals**: Realistic per-person spend (cross-check cached `priceLevel`). Only include an official/booking URL when observed verbatim; for mainland China restaurants, add a concise in-app deal tip (e.g., Dianping/Meituan 2-person set) instead of pasting unstable group-buy URLs.

### Viewpoints, Parks, Temples & Natural Scenery
- **Unique landform / atmosphere**: What makes the view or walk genuinely distinct (e.g., Devonian sandstone pillars vs. karst arches, timber-lane ambiance).
- **Best time of day / light**: Sunrise, early-morning calm before tour buses, golden hour, or blue-hour illumination.
- **Zero-backtrack access**: Best entrance/exit, shuttle or cable-car rules, seasonal/maintenance notices, and downhill/easy-leg flow.

### Neighborhoods, Shopping Streets & Night Markets
- **Walking spine**: One-way start-to-end flow connecting naturally to the next stop.
- **Vibe & peak hours**: When independent boutiques open (~11:00–12:00) vs. when street snacks come alive.
- **Standout detours**: 1–2 memorable alleys, tea houses, or craft stops along the walk.

### Intercity & Cross-Border Logistics
- **Cross-city reference transport**: Search realistic high-speed trains (`G`/`D`, Shinkansen, Eurostar) or direct flights aligned with Day 1 arrival and final-day departure; save `serviceNumber`, `departureLocalTime`, `arrivalLocalTime`, and `notes` via `save_transport` with a clear reminder to confirm live schedules and fares on 12306 or the airline.
- **Cross-border trips**: Automatically cover visa/visa-free eligibility, immigration/customs arrival cards, local payment setup (Alipay/WeChat Pay/IC cards/cash), tax-refund rules, and airport-to-city transit inside the Whole-Trip Overview Note (or Day 1 note for arrival steps).

---

## 1B. Concierge 1-Round Clarification Pattern (0 Credits)

When a new-trip request leaves key choices open (e.g., `"Plan 4 days in Changsha"`), ask **at most one short round of 2–4 questions** before spending Credits or creating a trip, weaving in 2–3 concrete destination highlight options:

> 正式帮你排行程前，快速确认 3 件小事（也可以直接说“你帮我定”）：
> 1. **从哪出发与同行人**：大概几人同行（有无老人/小孩），是否顺带推荐往返参考高铁或航班？
> 2. **玩法倾向与节奏**：更偏 **① 山水人文（岳麓山＋湖南博物院）**、**② 老街逛吃夜景（太平街＋冬瓜山夜市）**，还是 **③ 两者兼顾、每天轻松慢逛**？
> 3. **预算与饮食忌口**：大概预算范围、吃辣程度或忌口？

Skip this step whenever the user already provided enough detail, pasted a guide/wishlist, or asked you to generate a draft directly.

---

## 2. Format-A Four-Tier Note Architecture (With Before/After Examples)

HaoToo collapses long stop and day notes at **3 lines** on iOS and Web public itinerary pages. **Format A** ensures a fast skimmer grabs timing/rhythm on Line 1 without expanding, while Lines 2–3 immediately reveal the destination's soul instead of a wall of taxi fares and security rules.

| Tier | Length Guardrail | Required Structure | Explicitly Avoid |
| --- | --- | --- | --- |
| **Stop note** | `120–260` ZH chars / `80–170` EN words | **Line 1**: strictly 1 bold quick-scan line (`<= 35` ZH chars: window + duration + 1 timing reason) → **Body**: 2–3 vivid sentences of POI soul / named dishes → **Bottom**: 1–3 concise hard tips | Subway/taxi fares on Line 1, repeating map transit times, generic `"great spot"` fluff, unnamed `"nearby restaurant"` |
| **Day note** (`dayId` set) | `120–240` ZH chars / `80–160` EN words | **Line 1**: 1 scannable day-rhythm line (anti-traffic window, train/ferry, key light slot) → **Body**: 2–3 sentences on day theme & flow → **Bottom**: 1–2 day-level pitfalls | 20+ mechanical clock timestamps, routine short taxi fares |
| **Whole-trip overview** (`dayId: null`) | `250–500` ZH chars (`<= 600` cross-border) / `180–350` EN words | **Opening**: 2–3 sentences on route logic & why the base fits the group → **`###` Toolbox**: cross-border customs/visa/payments/tax refund, intercity strategy, hard booking & closed-day matrix | Re-listing daily stops, smuggling full budgets into Free trip notes |
| **Budget note** (Pro `set_budget`) | Concise Markdown breakdown | `###` category headings + `- **Category (amount)**: details`, realistic tier & peak early-bird vs. last-minute spread | Logging estimates via `add_expense`, repeating budgets inside stop/day notes |

### Example 1: Heritage / Attraction Stop (Chinese — Before vs. After)

**Avoid (Old logistics-wall failure — soul missing in collapsed preview):**
> - **建议时段**：傍晚 16:45–17:45（打车 15 分钟约 ¥18）
> - **门票与无障碍**：65 岁免票刷身份证，带父母切忌登塔。
> - **下一站**：步行 3 分钟去吃晚饭。

**Format A (Good — 1-line quick-scan + soul + hard tips):**
> **建议 16:45–17:45 · 约 1 小时（赶日落蓝调，避开午后团客）**
>
> 提起大雁塔，它不只是西安的天际线符号，更是盛唐长安的精神地标——玄奘法师西行归来后在此主持国家级译场，亲自督造七层方形砖塔安放天竺经像与舍利。南广场仰望玄奘铜像与古塔同框，傍晚绕去北广场看飞檐亮灯与水舞光影，最能感受到长安气象。
>
> - **实用贴士**：周一不闭馆；65 岁以上免票，塔内木梯陡窄，带长辈建议绕塔漫步不登塔。

### Example 2: Named Local Restaurant Stop (Chinese — Before vs. After)

**Avoid (Generic placeholder):**
> - **建议时段**：12:00–13:00，在酒店步行圈随便找一家潮汕粿条汤或牛肉火锅解决午餐，人均约 ¥60。

**Format A (Good — named vetted restaurant + signature dishes + timing):**
> **建议 11:15 前到店 · 约 1 小时（抢首轮免排队，避开 12:00 午高峰）**
>
> 潮汕牛肉讲究“从屠宰场到餐桌不超过三小时”，这家老牌明档能直接看师傅逆纹现切吊龙、匙柄与嫩肉，清牛骨汤锅底涮 8 秒起锅蘸沙茶酱，满口鲜甜不膻。带老人小孩可再加一份手打生牛肉丸与湿炒牛肉粿条，清润暖胃。
>
> - **实用贴士**：五花趾与胸口朥限量最易售罄，落座先点；人均约 ¥110–130，大众点评可先看双人/四人套餐。

### Example 3: Scenery Stop (English — Format A)

> **Best 08:00–10:30 · ~2.5 hrs (crisp morning light before tour groups jam the ridge)**
>
> Yuanjiajie is the heart of Zhangjiajie's Devonian quartz-sandstone pillars — vertical stone needles rising straight out of misty ravines that inspired *Avatar*'s floating peaks. Every cliffside terrace reveals a fresh angle, from sweeping views at Enchanting Platform (*Mihun Tai*) to Qiankun Pillar and First Bridge Under Heaven, a 25-meter natural rock arch suspended 357 meters above the valley floor.
>
> - **Zero-Backtrack Exit**: Take the 5-min eco-bus from Bailong Upper Station to Mihun Stage, then walk strictly one-way to Yuanjiajie Eco-Bus Station (never loop back) to catch the shuttle toward Tianzi Mountain.

### Example 4: Day Note (Chinese — Format A)

> **今日节奏：07:00 前过南澳大桥避开 2–4 小时堵车 → 东线顺时针环岛 → 17:30 蓝调灯塔收尾**
>
> 今天从古城烟火切进海岛松弛模式：顺着环海公路从长山尾红白灯塔一路向东，午前看青澳湾北回归线标志塔与细腻白沙，午后在后宅吃一顿刚上岸的紫菜炒饭与清蒸海鱼，傍晚海风转凉后看灯塔亮灯，全程不绕回头路。
>
> - **硬避坑**：南澳大桥春节不免高速费（小车进岛单向 ¥96），务必提前在「南澳畅行」预约；如不想早起，直接推迟到晚 `20:30` 后看导航转绿再进岛，切忌 `12:30` 或 `17:00–18:00` 强闯。

### Example 5: Whole-Trip Overview Note (English — Cross-Border Format A)

> Designed for a relaxed first-time visit without hotel-hopping exhaustion: two calm nights beside Kyoto's eastern heritage lanes followed by two lively nights in central Osaka so you experience quiet temple mornings, world-class street food, and effortless KIX airport departure.
>
> ### Entry, Payments & Transit Toolbox
> - **Entry & Customs**: Register on Visit Japan Web 48+ hours before flying for QR immigration/customs gates; carry your physical passport daily for tax-free shopping (¥5,000+ per store).
> - **Transit & Cards**: Add mobile Suica or ICOCA to Apple Wallet before landing (works on Haruka airport express, Kyoto buses, Osaka Metro, and convenience stores); keep ~¥10,000 cash for shrines and small ramen counters.
> - **Hard Bookings**: Book Kyoto kaiseki/wagyu dinners 2–3 weeks ahead and check Monday closures before swapping any museum day.

---

## 3. China Mainland vs. International Lookup Tips

- **Mainland China POIs**: Query `search_places` using the exact Chinese place name plus city (e.g., `苏州博物馆 苏州`, not an ambiguous English translation). For hotels, pass `filter: "more", moreFilter: "lodging"`. Double-check official WeChat mini-program reservation lead times for major museums and scenic areas.
- **Japan / Korea / Europe / Americas**: Pair the well-known name with the city or district (e.g., `Fushimi Inari Taisha Kyoto`, `Tsukiji Outer Market Tokyo`) so `search_places` returns the exact venue on the first try.
- **Avoid duplicate searches**: Do broad discovery via open web search or `search_public_trips` (0 Credits) first, then make one targeted `search_places` call per finalized venue.

---

## 4. Quick Credit Estimation Math

| Action | Credits | Notes |
| --- | --- | --- |
| `read_membership`, `list_trips`, `read_trip`, `read_budget`, `set_budget` | 0 | Always free (never log budget estimates via `add_expense`) |
| `read_trip_services`, `search_public_trips`, `read_public_trip`, `get_place_details` | 0 | Live Services links (`servicesUrl`, Fliggy/Klook), public trips, or cache-only details |
| `resolve_location`, `create_trip`, `update_trip_details`, `update_trip_sharing` | 0 | Always free (confirm destructive/public guards when returned) |
| `add_stops_batch`, `update_stop_details`, `create_trip_note`, `update_trip_note`, `add_preparation_item`, `save_stay`, `save_transport` | 0 | Always free |
| `optimize_day`, `notify_trip_ready`, `grant_import_consent`, `get_travel_guide_read` | 0 | Free route optimization, iOS push handoff, consent registration, and guide polling |
| `search_locations`, `search_places` | 2 | Non-empty results; 0 when empty |
| `plan_days` | 0 (Pro) / 20 (Free) | Always 0 Credits for HaoToo Pro; for Free accounts, 20 Credits first run per trip and 0 thereafter |
| `read_travel_guides` (1–5 public URLs) | App parity | `0` to quote; `10` min / guide (`5`/image up to 10, `10`/5k text chars, `3`/video min); `0` if unreadable/empty |

**Rule of thumb for a typical 3–5 day trip (12–20 stops)**:
- `1` destination lookup (`search_locations`): `2` Credits (+ `2` if departure city searched)
- `12–20` finalized stop/hotel/station anchors (`search_places`): `24–40` Credits
- Free `get_place_details` + `add_stops_batch` + `create_trip_note` + `optimize_day` + `read_trip_services` + `notify_trip_ready`: `0` Credits
- **Total without `plan_days`**: ~`26–44` Credits (add `20` only if a Free user invokes `plan_days` on an unpaid trip — `0` for Pro accounts).

**Soft Confirmation Trigger**:
- Pause and confirm before metered searches if `estimatedCredits > availableCredits / 2`, OR `availableCredits <= 30`, OR `estimatedCredits > availableCredits`. Otherwise state the brief estimate and proceed cleanly.
