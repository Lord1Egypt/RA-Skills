# Promo Videos & Winning Ad Plays Track (`stringers.io/en/ads/` · `stringers.io/ads/`)

Use this track when the user wants to **write short-form promo video scripts**, **find winning ad hooks**, **plan UGC / faceless screen-recording launch videos**, **repurpose an app's core demo into 3–5 swappable hooks**, or **study what Meta / TikTok / Reels video ads actually keep running profitably** for mobile apps.

All **814 winning evergreen ads** in this library come from non-game mobile apps earning **≥ $10K/mo**, where each individual ad has run continuously for **60–865 days** across 222 earning apps (242 super-evergreen ads running ≥ 180 days). Every single ad has a standalone **frame-by-frame Markdown teardown** + raw **`.mp4`** video URL, synthesized bottom-up into **26 unnumbered, parallel, cross-category Creative Plays** — **100% free, zero login.**

## Step 1 — Inspect the user's actual app first (never write brochure copy)

Before touching ad templates, inspect the current workspace (README, screens, paywall, copy, assets, or user brief) to lock down:
1. The **single sharpest moment of magic** visible in 2 seconds on screen (before/after, score, output, relief, status shift).
2. Who actually feels the pain (or holds the wallet) and what awkward excuse / old habit / skepticism stops them today.
3. Production constraint: **faceless screen-recording** (`A_faceless_screen`), **talking-head / UGC** (`C_ugc_talking`), or **hybrid** — and whether the user needs zero third-party IP (`ip: false`).

## Step 2 — Pick 2–3 fitting Creative Plays & fetch real teardowns (zero login, play-first, low-token)

**Language:** use `https://stringers.io/ads/` (Chinese) when the user works in Chinese and `https://stringers.io/en/ads/` (English) otherwise. Paths below are identical under both; only the prefix changes.

**No workspace clutter:** never create download folders or scratch files inside the user's workspace (no `.dl/`, `tmp/`, `downloads/`, or similar). Read `.md` files straight from `curl -s` stdout. If something must be saved (the JSON index, an MP4), write it only under `/tmp/stringers-ads/`.

**Fetch in this order — cheapest first:**

1. Pick 2–3 play IDs from the table below (it is already in context; no fetch needed to choose).
2. Read those plays (~3–6KB each). Each one holds the psychology, execution micro-craft, pitfalls, **and links to its top 10 longest-running winning ad teardowns**:
   ```bash
   curl -s https://stringers.io/en/ads/plays/<play-id>.md
   ```
3. Read 2–3 of the ad teardowns linked from those plays (~1,600 chars each: second-by-second table + 3 micro-craft insights):
   ```bash
   curl -s https://stringers.io/en/ads/reports/<ad-id>.md
   ```

That is enough for most requests. Do **not** fetch the full index by default.

**Only when the user needs strict filtering** (faceless only → `tier == "A_faceless_screen"`, a specific category → `cat`, zero third-party IP → `ip == false`, minimum days live, etc.), download the full index (814 ads, ~540KB) to `/tmp` and filter it locally. Never `curl` it to stdout or `cat` it — print only the rows you need:

```bash
mkdir -p /tmp/stringers-ads && curl -s https://stringers.io/en/ads/ads_814_index.json -o /tmp/stringers-ads/index.json
python3 -c "import json;A=json.load(open('/tmp/stringers-ads/index.json'))['ads'];[print(a['id'],a['days'],a['cat'],a['app'],','.join(a['plays']),sep=' | ') for a in sorted((a for a in A if a['tier']=='A_faceless_screen' and not a['ip']),key=lambda a:-a['days'])[:15]]"
```

Adjust the `if` clause as needed (e.g. `a['cat']=='Fitness'`, `'result-first' in a['plays']`). Ad fields: `id`, `app`, `title`, `cat`, `days`, `rev`, `dur`, `tier` (`A_faceless_screen` / `B_light_pov` / `C_ugc_talking` …), `ip`, `plays`, `one`, `url`. Then `curl -s` the matching `reports/<ad-id>.md` as in step 3.

**Raw MP4** (only when pacing or framing must be inspected visually): `https://stringers.io/media/mv/<ad-id>.mp4` — save to `/tmp/stringers-ads/<ad-id>.mp4`, never into the workspace.

### The 26 Parallel Creative Plays (pick 2–3 that fit the product's truth — no hierarchy, combine freely)

| Play ID | Play Name (EN / 中文) | Proof | Essence |
|---|---|---|---|
| `native-disguise` | **Native Disguise** / 素人伪装 | 257 ads · 45 cats · med 134d | Make the first few seconds look like a friend's casual post so nobody clocks it as an ad. |
| `identity-upgrade` | **Sell the New Identity** / 卖新身份 | 175 ads · 33 cats · med 121d | Don't sell features. Sell how people see you after—and who you become. |
| `result-first` | **Result First** / 成品先甩 | 160 ads · 32 cats · med 112d | Flash the finished result at 0:00 to hook desire. Cut the process. |
| `tiny-threshold` | **Tiny Threshold** / 门槛切碎 | 125 ads · 24 cats · med 114d | Slice the commitment into absurdly small numbers and shut down every "I can't" excuse. |
| `borrowed-voice` | **Borrowed Voice** / 借嘴背书 | 115 ads · 36 cats · med 119d | Let someone else do the gasping and praising. The brand just lays out the evidence. |
| `face-saving-excuse` | **Face-Saving Excuse** / 替他开脱 | 109 ads · 26 cats · med 148d | Give users a dignified way out first, then hand them the tool. |
| `guilt-free-permission` | **Permission Slip** / 发放许可 | 106 ads · 24 cats · med 143d | Don't make people quit what they love. Give it a guilt-free label. |
| `instant-flip` | **One-Frame Flip** / 一帧翻转 | 103 ads · 29 cats · med 127d | Compress before-and-after into a single gesture or frame so the eye gets it instantly. |
| `pain-live` | **Pain Live** / 痛点直播 | 97 ads · 29 cats · med 153d | Let viewers watch the exact moment someone gets stuck or things go wrong, then bring the app in. |
| `humble-input` | **Ugly Input** / 原料越土 | 93 ads · 20 cats · med 131d | Deliberately pick the worst, most ordinary input so the gap screams "I could do this too." |
| `product-as-prop` | **Hidden Product** / 产品藏身 | 88 ads · 26 cats · med 152d | The app only appears in the one second it's needed; the rest belongs to real life and real faces. |
| `value-first` | **Value-First Sampling** / 先送干货 | 86 ads · 20 cats · med 136d | The ad itself is a free sample lesson; viewers get real value before the brand appears. |
| `kill-old-way` | **Kill the Old Way** / 堵死旧路 | 75 ads · 27 cats · med 134d | Call out the broken old method or who's ripping them off so the app becomes the only way out. |
| `viewer-challenge` | **Quiz Provocation** / 出题挑衅 | 62 ads · 21 cats · med 117d | Throw out a question or task for viewers to answer on the spot—once they answer, they're in. |
| `cliffhanger-cut` | **Cliffhanger Cut** / 悬念截断 | 60 ads · 18 cats · med 99d | Cut one beat before the reveal; the only way to see the answer is to download. |
| `many-doors` | **Multi-Door Carousel** / 多门轮播 | 58 ads · 13 cats · med 112d | Lock the frame and core line, rapid-fire scenarios—one of them is bound to hit. |
| `insider-code` | **Insider Signal** / 递个暗号 | 56 ads · 25 cats · med 113d | Frame the app as an insider secret or tip viewers can copy right now. |
| `preempt-doubt` | **Preempt Skepticism** / 先认怀疑 | 53 ads · 20 cats · med 106d | Say the viewer's doubt out loud before they do, then knock it down on the spot. |
| `visible-progress` | **Proof of Time** / 进度显影 | 52 ads · 13 cats · med 170d | Use clocks, outfit changes, or a recurring prop to silently prove days really passed. |
| `money-anchor` | **Money Anchor** / 算账锚定 | 52 ads · 14 cats · med 130d | Convert the benefit into real money so viewers conclude not installing costs them. |
| `say-clean-show-wild` | **Clean Words, Spicy Visuals** / 嘴正画歪 | 51 ads · 17 cats · med 110d | Keep copy squeaky clean for ad review while visuals hint at the real desire. |
| `famous-analogy` | **Brand Analogy** / 名牌类比 | 40 ads · 14 cats · med 136d | Hitch the app to a brand people already trust; one analogy replaces a feature explainer. |
| `low-score-open` | **Low-Score Opener** / 低分开局 | 38 ads · 13 cats · med 190d | Hit the viewer with a specific failing score at 0:00, then raise it on the spot. |
| `punch-up-rival` | **Competitor Takedown** / 竞品降维 | 36 ads · 12 cats · med 112d | Use a category leader's fame as a stepping stone and speak from above it. |
| `free-last-strike` | **Free Closer** / 免费反杀 | 20 ads · 11 cats · med 167d | Prove value first, then drop "free" or the safety net as the closing blow. |
| `pitch-the-payer` | **Pitch the Payer** / 打给买单人 | 19 ads · 9 cats · med 72d | Aim the ad at the parent or partner holding the wallet, selling pride and peace of mind. |

**Mandatory Step 2 rule:** Always `curl` and read **at least 2–3 actual `/plays/<play-id>.md` AND 2–3 actual `/reports/<ad-id>.md`** teardowns before writing scripts. The micro-craft details inside the frame-by-frame reports (e.g., exact opening frame timing, native UI overlays, deliberate imperfections, pacing cuts) are what separate evergreen winners from generic AI ad copy.

## Step 3 — Deliver modular, shootable scripts (1 Core Demo × 3–5 Swappable Hooks)

Never output a generic brochure ("Tired of X? Meet App Y! Download now!"). Structure your deliverable for real paid-social & organic iteration:

1. **Cited real benchmarks**: list the 2–3 winning ads you fetched (App name, days live, est. revenue, play IDs, and the exact micro-craft detail you adapted).
2. **1 Shared Core Demo (seconds 3–18)**: the single reusable middle body showing the app's real UI delivering the payoff—shot or screen-recorded once.
3. **3–5 Swappable First-3-Second Hooks (seconds 0–3)**: each grounded in a different chosen play, written with **exact visual frame (`0:00–0:03`)**, **verbatim on-screen text**, **spoken line / sound cue**, and **why it stops the scroll**.
4. **Closing Beat + CTA (last 3–5s)** + optional **matching X / Xiaohongshu / TikTok text-post hook** sharing the same psychological core.
5. **Production & Compliance Floor (10 Pseudo-Plays to Reject)**:
   - Never fall back to pseudo-plays: generic *AI Snap-and-Solve*, *Feature Speed-Run* montage, unmotivated *Talking Head / AI Avatar*, hollow *"Free & 100% Accurate"* claims, or *Fake-Feature Hooks* the app cannot actually deliver (which tank retention and trigger ad-account / App Store bans).
   - Never copy a reference ad's brand, celebrity likeness, copyrighted music/IP, or fabricated testimonials.
   - If the user asks to **render or assemble the actual video** (e.g., Remotion / FFmpeg / screen capture + voiceover + captions), keep every frame faithful to the real app UI and verify pacing frame-by-frame before handing back the MP4.
