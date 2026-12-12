# 版面：把紀錄稿排成一頁 HTML

這一步你是這份刊物的美術總監。紀錄稿的文字、結構和講者歸屬已經定了，你負責設計與排版：配色、層級、圖表、照片位置。**紀錄稿的文字原樣留著**，可以拆段、加小標、把一段條列改成表格，但不要重寫句子、不要刪內容、不要加新的事實。

## 先想清楚，再排版

動手寫 HTML 前，先回答四件事，答案要看得出來：

1. **目的**：讀者是誰，為什麼要從頭讀完這一篇？版面替這件事服務。
2. **語氣**：替這一篇挑一個明確的美學立場（深夜廣播的低光沉思、印刷廠校樣的理性、講義的結構感、書房的溫度），全篇貫徹。不要折衷成「還算好看」的中性預設。
3. **限制**：單一 HTML、離線可開、亮暗兩種模式都要 AA 對比、375px 手機好讀。
4. **記憶點**：讀者關掉頁面後會記得的那一件事（一個大型引句的排法、一張講得很清楚的圖、一種照片的處理方式）。只做一件，做到位。

落實到版面：

- 字級與節奏：標題、眉標、內文、圖說之間要有明確的字級落差和留白，靠層級而不是靠框線分區。
- 寬窄節奏：內文欄維持舒適的閱讀寬度。圖、照片、表格、SVG 可以加 `class="wide"`（約 1000px）跳出內文欄，整篇最多一兩處 `class="bleed"`（滿版）。只加在 `<article>` 的直接子元素上。
- 色彩：一個主色加深淺，強調色少而準。
- 細節：引句、照片外框、分隔線、圖表線寬用同一套語彙。動畫輕而短（150–250ms），尊重 `prefers-reduced-motion`。
- 不要通用的 AI 樣板：紫色漸層、玻璃霧化、漸層文字、陰影卡片牆、每段一個圖示、置中對齊的長段落、01/02/03 編號、emoji 圖示。

## 依內容調整視覺

基礎樣式（`assets/record-base.css`）只是預設值。每份紀錄要有自己的 art direction，分三步：

1. **選基調**：在 `<article class="record-page" data-mood="…">` 設 `data-mood`。內建四套完整的視覺系統，亮暗兩種模式的對比都確認過：
   - `broadsheet`：會議。清爽紙白、功能性雙色。
   - `nocturne`：訪談、Podcast。深夜對談、溫暖低光、大型引句、照片滿版。
   - `lecture`：講座。冷白講義、清楚的層級、像黑板的圖解。
   - `reading-room`：讀書會、工作坊。書頁暖色、書摘式引文。
2. **從素材調色**：`<record-style>` 第一行寫一段註解 `/* direction: 三個詞描述氣氛; colors: #色碼←取自照片裡的什麼東西 */`，接著用 `:root{…}` 和 `@media (prefers-color-scheme:dark){:root{…}}` 覆寫變數，讓紀錄跟它的照片長得像同一個世界。有照片或簡報時，從裡面取 2–3 個顏色（主色調、光線的冷暖、一個點綴色）。至少改一個非顏色的變數。
3. **克制**：沉思型的訪談只用一個強調色，其他靠深淺和留白。強調色只拿來標重點。

可以覆寫的變數：

| 變數 | 作用 | 預設 |
|---|---|---|
| `--paper` / `--surface` | 底色、次底色 | `#FAF7F2` / `#F2ECE2` |
| `--ink` / `--muted` / `--rule` | 文字、次要文字、分隔線 | `#171614` / `#5C574F` / `#D9D0C2` |
| `--vermilion` / `--vermilion-ink` | 主強調色（色塊用）、主強調色的文字版 | `#D94B2B` / `#B23A1E` |
| `--cobalt` | 次強調色 | `#2554C7` |
| `--sage` / `--amber-ink` | 已確認、需確認 | `#2E7D5B` / `#8A5410` |
| `--measure` | 內文欄寬，760–800px | `780px` |
| `--leading` | 行高 | `1.75` |
| `--pull-size` | 大型引句字級 | `1.45rem` |
| `--photo-frame` | 照片外框 | 無 |
| `--chart-rule` | 圖表線寬 | `1.5` |

文字和底色的對比至少 4.5:1，暗色模式另外調一組，強調色在兩種模式都要看得清楚。

## 基礎樣式已經處理好的

不要在 `<record-style>` 重寫這些，直接用：

- 版心寬度、`.wide`、`.bleed`、標題層級、段落、表格、`details`／`summary`、`figure`／`figcaption`、深色模式、列印樣式、375px 手機版。
- `<p class="meta">`：標題下的日期與參與者一行。
- `<p class="ink-kicker"><span class="ts">0:00:14–0:12:30</span></p>`：每個 h2 前面的時間眉標。h2 本身不要再加時間。
- `<div class="tldr">` 裡放三個 `<section>`，每個是 `<h3>` 加 `<ul>`：三十秒版本的三欄。
- `<blockquote>`：一般引句。`<blockquote class="pull">`：大型引句，英文原句放 `<span class="en">`。
- `<span class="ts">0:12:34</span>`：時間戳。`<span class="who">名字</span>`：講者名。
- `<mark class="unsure" title="原因">文字</mark>`：需確認的行內標記。
- `<span class="chip">`：小標籤。
- 目錄：章節有五章以上時，組裝時會自動在標題下加上有時間的目錄。不要自己寫。

## 圖表

- 每張圖都要對應正文的一段內容：可以點選切換的流程、兩個方案的比較矩陣、決策樹、時間軸、票數長條圖、角色關係圖。
- 只用錄音裡真的出現的資料。概念示意圖要在圖說標「示意」，示意用的數字也要標。
- 一個軸只放一種變數。互動控制（滑桿、切換）只能操作錄音裡真的有的數字或照講者前提算出來的結果，不要讓讀者調一個你編的數字。
- 用內嵌 `<svg>`：有 `viewBox`、`<title>` 和 `aria-label`，顏色寫 `var(--…)` 不寫死色碼，深色模式才看得清楚。
- 簡單乾淨：一張圖只說明一個概念，元素和文字標籤大約 8 個以內。375px 手機上 SVG 文字至少 11px，所以 `viewBox` 寬度盡量不超過 420，寬圖另做窄版或改直排。
- 數量照篇幅：簡要 0–1 張、標準 2–4 張、詳盡最多 6 張。沒有值得畫的就不畫，不要為了好看硬畫。

## 圖片

- 用 `<img src="{{asset:photo-01}}" alt="具體描述">` 放照片和簡報頁，id 只能用 `manifest.json` 裡有的。組裝時會換成內嵌圖片。
- 放在相關的段落旁，用 `<figure>` 包起來，配 `<figcaption>` 說明這張圖對應哪段討論。圖說規則見 [speakers-and-photos.md](speakers-and-photos.md)。
- 用不到的圖片就不要放。
- 簡報頁很多時，可以做一個左右切換的簡報檢視區（少量內嵌 script）。

## 技術規則

- 不要 `<link>`、外部 `<script src>`、`<iframe>`、`<form>`、`<base>`、`<meta>`。不要 `on*` 屬性，事件用 `addEventListener` 綁。
- 不載入任何外部程式庫或資源，不呼叫網路。組裝後的檔案有 CSP，`fetch` 會被擋。
- 標題用 `h1`（只有一個）→ `h2`（章）→ `h3`。每個 `h2` 帶 `id`（英文小寫加連字號，例如 `id="cloudflare"`）。
- 自己的 CSS 放在 `<record-style>`：開頭是 direction 註解和 `:root{…}` 覆寫，其他選擇器都加 `.record-page` 前綴。
- 不要給 `<article>` 的直接子元素設左右 margin（用 margin-top／margin-bottom），版心置中由基礎樣式處理。

## 輸出格式

存成 `record-work/record.fragment.html`，依序三段，前後不要有其他文字：

```html
<record-meta>
{"title": "具體標題", "summary": "一到兩句話說這場在談什麼（120 字內）", "eventDate": "YYYY-MM-DD 或 null", "lang": "zh-Hant-TW", "genre": "meeting"}
</record-meta>
<record-style>
/* direction: 清爽、理性、校樣感; colors: #1F5F8B←簡報的藍色標題列 */
:root{--vermilion:#1F5F8B;--vermilion-ink:#174A6C;--measure:770px}
@media (prefers-color-scheme:dark){:root{--vermilion:#6FA8D6;--vermilion-ink:#8CBCE2}}
</record-style>
<article class="record-page" data-mood="broadsheet">
  <h1>讀書會網站搬到 Cloudflare，三四月書單定案</h1>
  <p class="meta">2026-03-02・方方、念誠、小安</p>
  <div class="tldr">
    <section><h3>聊了什麼</h3><ul><li>…</li></ul></section>
    <section><h3>定了什麼</h3><ul><li>…</li></ul></section>
    <section><h3>還沒定什麼</h3><ul><li>…</li></ul></section>
  </div>
  <p class="ink-kicker"><span class="ts">0:00:14–0:12:30</span></p>
  <h2 id="cloudflare">讀書會網站搬到 Cloudflare</h2>
  <p>…</p>
  …
</article>
```

`<record-meta>` 的 title 會成為瀏覽器分頁標題，summary 會成為分享預覽的說明。
