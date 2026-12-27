# 焗米 Skill 包 assets 清單

焗米：橘白貓、不穿衣服、**雙眼都霧程度不同（一隻很霧、另一隻小塊霧）**，不可修好、不可對稱化、不可只做成淺藍色。
真照片不疊改眼睛/臉；風格做在世界、背景與 UI，不做在貓臉上。

## 生成前必上傳真焗米參考（2026-12-16 首席令，寫死流程）

任何生成焗米 sprite／封面／頭像／素材的任務，**生成前先上傳真焗米原始照片當參考**，不准只靠文字描述生泛用橘貓：

1. **參考圖（固定上傳這組）**：主站 `assets/jumi-sit.webp`（坐姿、霧眼最清楚，主參考）＋ `assets/jumi-stand.webp`（站姿揮爪）；去背版 `assets/jumi-sit-trim.webp`＋`assets/jumi-stand-trim.webp`。本包內附 sit/stand trim 版可直接上傳。`jumi-photo.jpg` 是合成圖不是原始照片，不當參考。
2. **prompt 明寫**：照參考圖這隻貓——橘白、兩眼都霧程度不同（一隻很霧、另一隻小塊霧，不修好、不對稱、不是淺藍）、粉鼻長鬍鬚、不穿衣服、全身入鏡（除非該素材本來就是頭像）、歪頭。
3. **生成後對照檢查**：與參考圖並排親眼驗霧眼（兩眼都霧、程度不同、左右不換邊）、橘白花色、不穿衣服、全身非只有頭；不合格重生，不准用程式疊畫眼睛補救生成圖（真照片更不准疊改）。
4. **交件紀錄**：附「已上傳參考圖：<檔名>」與並排 contact sheet；沒附＝沒上傳＝退回。工具不支援上傳參考圖時，改用真照片去背素材本身或 canvas 變形，不生泛用橘貓充數。

- 來源庫：`~/workspace/jumi-games/assets/`（焗米遊戲公司自家素材庫，2026-12-16 挑選複製）
- 授權：全部為焗米遊戲公司自家素材（真焗米照片去背 / 自家插畫 / 真焗米錄音剪輯 / 自寫模板與程式），可隨本 Skill 包公開散佈；不得拿去冒充其他貓、不得修掉霧眼後再散佈。
- 總大小：165,035 bytes（約 161 KB，12 檔含本清單）；單檔最大 39,142 bytes。webp 優先，未收大檔原圖。

## 圖像素材（去背，皆 RGBA 透明底）

| 檔 | 大小 (bytes) | 尺寸 | 來源 | 霧眼查核（2026-12-16 逐張親眼看） |
|---|---|---|---|---|
| `jumi-sit-trim.webp` | 15,970 | 208×366 | `assets/jumi-sit-trim.webp` 真照片去背坐姿 | ✅ 橘白全身、不穿衣服；一眼整片霧藍灰、另一眼深色帶小塊霧，不對稱。**辨識度最高，預設用這張。** |
| `jumi-stand-trim.webp` | 20,694 | 334×462 | `assets/jumi-stand-trim.webp` 真照片去背站姿揮爪 | ⚠️ 橘白全身、張牙舞爪姿勢對；但仰頭瞇眼，霧眼在此角度看不清。適合動作/跳舞段，不適合當身分辨識圖。 |
| `jumi-head-keyed.webp` | 33,316 | 512×512 | `assets/jumi-head-keyed.webp` 自家插畫頭像去背 | ✅ 橘白、粉鼻長鬍鬚；一眼整片深藍灰霧、另一眼深色帶小塊霧。封面/頭像用。 |
| `jumi-dance-keyed.webp` | 39,142 | 512×512 | `assets/jumi-dance-keyed.webp` 自家插畫揮爪去背 | ⚠️ 橘白揮爪、瞇眼笑；一隻霧藍眼可見、另一隻瞇成縫。適合慶祝/招呼，不當辨識圖。 |
| `jumi-angry.webp` | 11,786 | 256×256 | `assets/sprites/jumi-angry.webp` 自家卡通表情 | ✅ 橘白臉、張嘴吼；一眼霧藍、另一眼深色小塊霧，對比最強。表情/UI 用。 |

未收：`icon-512.png`（159,531 bytes）與 `jumi-head-keyed.webp` 同一張插畫，webp 版小 5 倍，故只收 webp；需要 PNG icon 時回來源庫拿。`jumi-dance.webp`/`jumi-head.webp`/`jumi-new.webp` 為未去背版（97–163 KB），不收。

## 程式

| 檔 | 大小 (bytes) | 來源 | 說明 |
|---|---|---|---|
| `jumi-sprite.js` | 14,495 | `assets/jumi-sprite.js` 原封複製 | 真焗米 sprite 變形（squash&stretch/爪擊/粒子），零依賴。⚠️ 它依 script 位置推素材目錄，`stand`/`sit` 對應本包已附的 `jumi-stand-trim.webp`/`jumi-sit-trim.webp`；`dance` 姿勢原指向未附的 `jumi-dance.webp`，用 dance 前先把檔內 `POSES.dance.src` 改成 `jumi-dance-keyed.webp`。 |

## 真聲音效（真錄音，非合成；2026-12-16 重檢）

來源：`assets/meow/`。2026-12-16 全面重檢：舊標籤多為呼嚕混雜、1 段人類喊「焗米」，只有 meow-06/07 為真喵候選（見來源庫 `assets/meow/labels.json`）。**呼嚕與喵叫分開標，不冒充；待複核段不當預設喵聲。**

| 檔 | 大小 (bytes) | 分類 | 來源段 | 說明 |
|---|---|---|---|---|
| `meow-01-hungry.mp3` | 8,284 | 呼嚕混雜・待複核 | `meow/meow-01.mp3`（錄音 215817 @1.85s，0.65s） | 舊標「飯呢大叫」已撤銷；重檢判呼嚕混雜，勿當預設喵聲。 |
| `meow-03-protest.mp3` | 4,444 | 短促顫音・待複核 | `meow/meow-03.mp3`（錄音 215806 @2.98s，0.30s） | 「短促抗議」，主峰 633Hz。按鈕/受擊短音。 |
| `purr-01.mp3` | 6,388 | 真呼嚕（≠喵） | `meow/purr-01.mp3`（錄音 215920 @12.95s，0.45s） | 低頻呼嚕（主峰 118Hz、低頻佔比 53%），獨立分類，蹭人/滿足時用，不准標成喵叫。 |

未收：來源庫另有真喵候選 2 段（meow-06/07）、待複核段、真呼嚕 3 段、人類喊名 1 段與 `meow/synth/` AI 合成包 18 段；合成聲不進本包冒充真喵，需要時回來源庫並誠實標示合成。

## 模板（自寫，零外部依賴）

| 檔 | 大小 (bytes) | 說明 |
|---|---|---|
| `report-card.html` | 3,163 | 戰報卡 1080×1350 概念。可填遊戲名/分數/評語/玩家/評級：改 `{{...}}` 佔位，或 URL 參數 `?game=&score=&comment=&player=&rank=`。預設圖 `jumi-sit-trim.webp`（霧眼最清楚）。 |
| `cover-template.html` | 2,696 | 遊戲封面 1200×630 概念（改 CSS aspect-ratio 可變方形）。可填標題/一句鉤子：改佔位或 `?title=&hook=`。預設圖 `jumi-head-keyed.webp`。封面必須跟實際遊戲畫面相符。 |
| `ASSETS.md` | （本檔） | 清單、來源、授權、霧眼查核。 |

## 音樂（2026-12-16 補齊，清單同步；檔案在主站 assets/music/）

原創程序合成（`tools/music_gen.py`），非 Gemini/Lyria、非真貓錄音（喵感滑音/呼嚕底為合成音色），
焗米遊戲公司可自由使用。播放器 `assets/jumi-music.js`。完整清單與授權見主站 `assets/music/README.md`。

| 檔 | 長度 | 用途 |
|---|---|---|
| `theme-jumi-night-market.mp3` | 43.6s | 主題曲（夜市五聲音階） |
| `bgm-cheerful-loop.mp3` | 15.0s | 輕快 BGM loop |
| `bgm-tense-loop.mp3` | 13.7s | 緊張 BGM loop |
| `bgm-purr-healing-loop.mp3` | 26.7s | 療癒＋合成呼嚕底 loop |
| `jingle-opening/victory/fail/can-open/levelup.mp3` | 1.1–4.3s | 開場/勝利/失敗/開罐/升級 |
