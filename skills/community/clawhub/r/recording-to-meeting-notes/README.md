# recording-to-meeting-notes

錄音整理成會議紀錄、活動紀錄。把一段錄音，加上手邊的照片和簡報，整理成一份逐條對過逐字稿、查得到出處、可以分享的紀錄。

這是一份 [Agent Skill](https://agentskills.io)。裝好之後，把錄音或逐字稿丟給 Claude，說「幫我做會議紀錄」「整理成活動紀錄」「寫成果報告」，它會自己載入。[Claude Code](https://code.claude.com/docs/en/skills) 可以直接用，其他讀得懂 `SKILL.md` 格式的工具也可以。

用自己的 Claude 和自己的轉錄金鑰就能跑，不需要訂閱任何紀錄服務。

## 交出來的是什麼

- 圖文紀錄：單一 HTML 檔，圖片內嵌、離線可開、亮暗模式、手機好讀，可以直接列印成 PDF。
- 詳細會議紀錄：一樣是 HTML，以完整可查為主，每段標講者和時間。
- Markdown 版：只要文字的話，交 `record.md`，貼到 Notion、HackMD、Google 文件都可以。

[`examples/book-club/`](examples/book-club/) 是一場虛構的讀書會幹部會議，逐字稿、編輯藍圖、版面片段和組好的 `record.html` 都在裡面，下載 `record.html` 用瀏覽器打開就看得到成品。

## 它在處理什麼

把錄音丟給模型說「整理成紀錄」，常出這幾種問題：

- 講者弄錯。自動講者分離的標籤會中途換人，模型照標籤寫，發言就掛到別人頭上。
- 數字和人名聽錯。語音辨識把「十五」聽成「五十」，模型為了句子通順照抄，或者自己猜一個。
- 內容被壓扁。一段有起因、有數字、有笑點的討論，被縮成一句「雙方交換了意見」。
- 潤稿時把事實改掉。「十五票」變成「五十票」、「大概」變成肯定句、提議被寫成決議。
- 照片配錯段。照片放在版面好看的地方，圖說卻在講另一個時段的事。

這份 skill 的做法是把工作拆開：

1. 轉錄時把專有名詞和講者名單送給引擎當提示。有兩把金鑰的話，用兩個引擎各轉一次，比對兩份聽到不一樣的地方。
2. 先寫「編輯藍圖」：講者對照表（每個標籤用錨點判斷是誰）、每章的事實清單（附講者和時間戳）、沒把握的地方。後面的步驟只能用藍圖裡的事實。
3. 再照藍圖寫成順的紀錄稿，寫作規則和 [zh-tw-writing](https://github.com/ncchen99/zh-tw-writing) 一致。
4. 查證。腳本把紀錄稿裡每個數字、引句、英文詞對回逐字稿，抓出逐字稿裡沒有的數字、被搬錯段落的數字、找不到原話的引句。能上網的話，再查專有名詞的正確拼法，以及講者引用的公開事實（統計、日期、法規、書和作者）。講者說的跟查到的不一樣時，紀錄照樣寫講者說的，查到的說法和來源放在最後的「查證備註」。
5. 最後排版面，組成單一 HTML，交件前用腳本檢查漏章、時間戳超出錄音長度、圖片 id 不存在、外部資源。

兩份逐字稿對不上、錄音裡聽不出來的東西，不會被猜成事實，會列在紀錄的「沒把握的地方」，等你確認。

## 安裝

Claude Code 外掛，一行裝好，之後會跟著更新：

```text
/plugin install recording-to-meeting-notes --marketplace ncchen99/recording-to-meeting-notes
```

用 [skills CLI](https://skills.sh) 裝，Claude Code、Cursor、GitHub Copilot、Gemini CLI 等都能用：

```bash
npx skills add ncchen99/recording-to-meeting-notes
```

或直接 clone 到 Claude Code 的 skills 資料夾：

```bash
git clone https://github.com/ncchen99/recording-to-meeting-notes.git ~/.claude/skills/recording-to-meeting-notes
```

只想在某個專案裡用，就改放到那個專案的 `.claude/skills/recording-to-meeting-notes`。之後要更新：

```bash
git -C ~/.claude/skills/recording-to-meeting-notes pull
```

其他工具的話，把整個資料夾放到它讀 skill 的位置。

## 轉錄要準備什麼

已經有逐字稿或字幕檔（Zoom、Teams、Google Meet、Otter 匯出的 .srt、.vtt、.txt）就不用轉錄，直接匯入。

要從錄音轉，設定下面其中一把金鑰，腳本會照這個順序挑第一個能用的：

| 引擎 | 環境變數 | 說明 |
|---|---|---|
| [Soniox](https://soniox.com) | `SONIOX_API_KEY` | 有講者分離，中英夾雜最準 |
| [Gemini](https://ai.google.dev) | `GEMINI_API_KEY` | 每 15 分鐘一段轉，講者用 A、B、C 標 |
| [OpenAI](https://platform.openai.com) | `OPENAI_API_KEY` | whisper-1，有時間戳、沒有講者，超過 25 MB 會用 ffmpeg 切段 |
| faster-whisper | 不用金鑰 | `pip install faster-whisper`，在自己電腦上轉，免費但慢，沒有講者 |

上傳到 Soniox 和 Gemini 的音檔，轉完會自動刪除。轉錄費用照各家的價目表算，這份 skill 不經手任何費用。

腳本只用 Python 3 的標準函式庫。有裝 `ffmpeg`（切音檔、縮照片）、`pdftoppm`（簡報轉圖片）、LibreOffice（PPTX 轉圖片）會用到，沒裝就跳過那個功能並提醒你。

## 使用

裝好後直接講就可以：

- 「這是昨天社團幹部會議的錄音，幫我做會議紀錄」
- 「這場講座的錄音和簡報都在這個資料夾，整理成一頁可以分享的筆記」
- 「用這些照片和錄音寫一份活動成果報告」
- 「我有 Zoom 匯出的逐字稿，整理成 Markdown 會議紀錄就好」

Claude 會照 `SKILL.md` 的步驟做，中間的產出都存在 `./record-work/`，中途斷掉也能接著做。

## 腳本也可以單獨用

| 腳本 | 作用 |
|---|---|
| `scripts/transcribe.py` | 轉錄錄音或匯入逐字稿，輸出統一格式的 `transcript.json` 和去掉附和語的精簡版 |
| `scripts/crosscheck.py` | 比對兩份逐字稿，列出數字、專有名詞、漏句等不一致的地方 |
| `scripts/prepare_assets.py` | 抽出簡報文字和講者備註，簡報頁轉圖片，照片縮圖、拿掉 GPS 等 EXIF、換算成錄音裡的時間點 |
| `scripts/verify_facts.py` | 把紀錄的數字、引句、英文詞對回逐字稿，列出對不上的地方 |
| `scripts/build_html.py` | 把版面片段組成單一 HTML，圖片內嵌，章節多時自動加目錄，拿掉所有外部資源 |
| `scripts/check_record.py` | 交件前的檢查，有「要修」的項目時結束碼為 1 |

每支都有 `--help`。例如比對兩份逐字稿：

```bash
python3 scripts/crosscheck.py transcript.json transcript-b.json --terms "Cloudflare Workers,原子習慣"
```

```text
- [高] 0:00:34 名詞：A「cloudflareworkers」 B「cloudflareworker」
- [高] 0:00:54 漏句：A「我會把舊網址都轉到新的地方…最晚三月十五號前可以上線測試版」 B「∅」
- [低] 0:00:14 數字寫法：A「300」 B「三百」
```

## 資料夾裡有什麼

| 路徑 | 內容 |
|---|---|
| `SKILL.md` | 從錄音到交件的步驟 |
| `references/blueprint.md` | 編輯藍圖的格式和查核規則 |
| `references/genres.md` | 會議、講座、訪談、讀書會、成果報告各自的結構 |
| `references/speakers-and-photos.md` | 講者對照表怎麼判斷、照片圖說怎麼寫 |
| `references/writing.md` | 紀錄稿的寫作規則和篇幅 |
| `references/verification.md` | 查證：對逐字稿和上網查證的做法、查到不一樣時怎麼寫 |
| `references/design.md` | 版面設計：四種風格、可覆寫的變數、圖表規則、輸出格式 |
| `assets/record-base.css` | 基礎樣式，組裝時自動嵌入 |
| `scripts/` | 上面六支腳本 |
| `examples/book-club/` | 完整範例 |
| `.claude-plugin/` | Claude Code 外掛和 marketplace 設定 |

## 隱私

- 錄音只會送到你自己設定金鑰的轉錄服務，轉完自動刪除（`--keep-remote` 可以保留）。用 faster-whisper 或匯入逐字稿則完全不上傳。
- 照片放進紀錄前會拿掉 GPS 和相機資訊。
- 產出的 HTML 不連任何外部網址（字型除外，加 `--no-fonts` 連字型也不載）。
- 紀錄裡不寫私人的事和純寒暄，也不替照片裡的人指認身分。分享前還是請自己讀一遍，確認發言者願意被公開。

## 來源

整理流程、提示詞、版面樣式改寫自 [Inkspool](https://github.com/ncchen99/inkspool)（MIT），一個把講座、Podcast、讀書會錄音做成紀錄頁的服務。中文寫作規則來自 [zh-tw-writing](https://github.com/ncchen99/zh-tw-writing)（MIT）。

---

## English

An [Agent Skill](https://agentskills.io) that turns a recording, plus any slides and photos you have, into complete, fact-checked meeting minutes, meeting notes or an event report: one self-contained HTML page (images inlined, works offline, light and dark, prints cleanly) or Markdown. Records are written in Traditional Chinese (Taiwan) by default; the pipeline also handles English and mixed-language recordings.

How it works: transcribe with Soniox, Gemini, OpenAI or a local faster-whisper (or import an existing .srt/.vtt/.txt), optionally cross-check two engines, extract slide text and photo times, then write an editorial blueprint (speaker anchors, facts with timestamps, open questions), a manuscript from the blueprint, a fact-check pass (every number, quote and term is traced back to the transcript by a script; with web search, proper-noun spelling and public claims made by speakers are checked against primary sources and conflicts are noted with sources, never silently "corrected"), and finally a designed page. Deterministic scripts assemble the HTML and check it for missing chapters, timestamps past the end of the recording, unknown images and remote resources. Things the recording cannot settle are listed for you to confirm instead of guessed.

Install for Claude Code:

```bash
git clone https://github.com/ncchen99/recording-to-meeting-notes.git ~/.claude/skills/recording-to-meeting-notes
```

The scripts need only the Python 3 standard library; ffmpeg, poppler and LibreOffice are used when present. Workflow, prompts and stylesheet adapted from [Inkspool](https://github.com/ncchen99/inkspool). MIT licensed.
