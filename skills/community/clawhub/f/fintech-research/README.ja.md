<div align="center">

# 📈 CC Fintech Research Toolkits

**無料の株式リサーチエージェント — 米国・香港・中国株に対応する機関水準の分析、サブスク費用ゼロ**

[![GitHub Stars](https://img.shields.io/github/stars/fredtai/Fintech-research?style=social)](https://github.com/fredtai/Fintech-research/stargazers)
[![Version](https://img.shields.io/badge/version-2.2.0-blue.svg)](https://github.com/fredtai/Fintech-research/releases)
[![100% Free](https://img.shields.io/badge/cost-%240-brightgreen.svg)](#-データソース--完全無料)
[![Zero Dependency Core](https://img.shields.io/badge/dependencies-stdlib%20core-brightgreen.svg)](scripts/)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-native-blueviolet.svg)](#-クイックスタート)
[![License](https://img.shields.io/badge/license-MIT-yellow.svg)](#-ライセンス)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

</div>

---

## ✨ これは何？

**CC Fintech Research Toolkits** は Claude Code を、米国株（AAPL、NVDA、TSLA）・香港株（0700.HK、9988.HK）・中国株を統一的にカバーするプロフェッショナルな株式リサーチエージェントに変えます。

> 🎯 **データファースト・バリュエーション対応・誰にでもわかる。** 実際の市場データは無料のローカル MCP サーバー経由で自動流入。機関水準のバリュエーションエンジン（DCF、逆DCF、EPV、EVA、モンテカルロ）と財務品質スキャナー（Beneish M-Score、Altman Z-Score）が分析を実行し、すべての結論には非専門家向けの平易な解説が付きます。

### なぜ作ったのか

既存の株式リサーチツールは、おおよそ次の3択を強いられます。

| 一般的なツール | 課題 |
|----------------|------|
| 有料ターミナル（Bloomberg、FactSet） | 高額・企業限定・習得コスト大 |
| プロンプトのみのスキルパック | 実データなし——AI は数字を幻覚させるか貼り付けを要求する |
| Web ダッシュボード | ワークフロー統合なし・テーゼ管理なし・再現性なし |

このプロジェクトはそのトレードオフをなくします。**実データ＋機関水準メソッド＋ゼロコスト**をすべてセルフホストで。

---

## 🚀 クイックスタート

### GitHub からインストール

```bash
git clone https://github.com/fredtai/Fintech-research.git
cd Fintech-research
pip install -r requirements.txt
claude
```

Claude Code 内で `/mcp` を実行してローカルサーバー接続を確認し、`/probe AI us` から始めてください。

### ClawHub からインストール

```bash
clawhub install fredtai/fintech-research
# または
npx clawhub@latest install fredtai/fintech-research
```

---

## 📋 コマンド一覧

| コマンド | 目的 | 例 |
|----------|------|-----|
| `/probe` | テーマ発掘・スクリーニング・アイデア生成 | `/probe AI us`、`/probe EV hk` |
| `/dive` | 単銘柄の深いファンダメンタル分析 | `/dive AAPL`、`/dive 0700.HK` |
| `/track` | ポートフォリオ監視・テーゼ検証・ウォッチリスト | `/track NVDA`、`/track` |
| `/landscape` | 中・港・米のマクロ分析 | `/landscape global` |
| `/value` | 機関水準バリュエーションエンジン | `/value dcf 0700.HK`、`/value reverse AAPL` |

すべてのコマンドは `--depth quick|balanced|deep`（トークン制御）をサポートし、米国ティッカー、`.HK` ティッカー、AH ペアに対応します。

---

## 🧮 バリュエーションエンジン（`scripts/valuation.py`）

ゼロ依存 Python（標準ライブラリのみ）。スタンドアロン実行または `/value` 経由で利用：

| メソッド | 解く問い |
|----------|----------|
| **3シナリオ DCF** | 確率加重フェアバリュー（強気 25%／中立 50%／弱気 25%） |
| **逆 DCF** ⭐ | *現在の株価はどの程度の成長を織り込んでいるか？* |
| **EPV** | Greenwald 収益力価値——今日から成長しなくなった場合の価値（モート判定） |
| **EVA** | ROIC > WACC か？成長は価値を創造するか毀損するか |
| **モンテカルロ** | 不確実性が高い場合の P10–P90 フェアバリュー分布 |
| **PVGO** | 株価の内訳——既存事業 vs 成長期待 |
| **Kelly-lite** | 上振れ/下振れの非対称性からポジションサイジング参考値 |

```bash
python3 scripts/valuation.py --demo   # 平易な解説付き完全デモ
```

## 🔍 財務品質スキャン（`scripts/forensic.py`）

**買う前に**利益操作と財務危機を検出：

| チェック | 検出器 |
|----------|--------|
| **Beneish M-Score** | 8 変数による利益操作統計モデル（M > −1.78 で警告） |
| **Altman Z-Score** | 5 変数破産予測（Z < 1.81 で危険水域） |
| **収益の質** | CFO vs 純利益——現金か会計利益か |
| **レッドフラグ** | 売上を上回る受領書増、マージン低下、資産の「柔軟化」 |

出力は **A/B/C/D 信頼性グレード**＋平易な解説。

```bash
python3 scripts/forensic.py --demo-healthy        # → A グレード
python3 scripts/forensic.py --demo-manipulative # → D グレード 🚨
```

---

## 📡 標準出力：シグナルブロック

24 スキルすべてが同一の出力契約——機械可読**かつ**人間可読：

```
╔══════════════════════════════════════════════════════════╗
║                 投資シグナル（INVESTMENT SIGNAL）          ║
╠══════════════════════════════════════════════════════════╣
║  シグナル:  BULLISH  │  スコア:   8.5 / 10              ║
║  信頼度:    HIGH     │  期間:     LONG-TERM            ║
╠══════════════════════════════════════════════════════════╣
║  アクション: BUY     │  信念:     STRONG               ║
╚══════════════════════════════════════════════════════════╝
```

すべての分析は次の3要素で締めくくります。

1. **Data & Sources ヘッダー**——基準日・出典・取得方式・信頼度
2. **JSON フッター**——`{signal, score, confidence, ...}`（下流自動化向け）
3. **一般投資家向け解説**——意味・主要ドライバー・最大リスク・誰に合うか・次の一手——**専門用語ゼロ**、技術用語が出る場合は用語集付き

---

## 🌍 3 つの実行モード

| モード | 用途 | 方法 |
|--------|------|------|
| **MCP モード**（デフォルト） | ローカルツール付き Claude Code | データ自動取得・キャッシュ・上限付き |
| **純プロンプトモード** | ChatGPT / Claude.ai / 任意の LLM | `prompts/stock-eval-prompt.md` を使用——ローカル環境不要 |
| **スタンドアロンスクリプト** | CI・ノートブック・他エージェント | `python3 scripts/valuation.py --config x.json` |

## 🏭 セクター KPI パック

業界別の深掘りスキル（`docs/industries/`）：

| パック | 業界固有メトリクス |
|--------|-------------------|
| `tech.md` | ARR、NRR、Rule of 40、Magic Number、LTV/CAC |
| `bank.md` | CET1、NIM、Efficiency Ratio、NPL、P/B ロジック、AH 中国銀行メモ |

---

## 🔌 データソース——完全無料

| 優先度 | ソース | カバレッジ | 認証 |
|--------|--------|-----------|------|
| P0 | **yfinance** | 世界の相場・ファンダメンタル・履歴（米/港/中） | 不要 |
| P0 | **HKEX News** | 香港開示情報 | 不要 |
| P1 | **SEC EDGAR** | 米国提出書類（10-K/10-Q/8-K） | 不要 |
| P1 | **FRED** | 米国・世界マクロ系列 | 不要 |
| P2 | **NewsAPI + RSS** | ニュースシグナル（無料枠＋フィード） | 無料キー |
| P3 | 東方財富 / 新浪 | 中国 A 株フォールバック（文書化済み） | 不要 |

> サブスクゼロ。有料 API ゼロ。任意キーは NewsAPI 無料枠のみ。それ以外は一切の認証不要です。

## 🗂️ リポジトリ構成

```
├── .mcp.json                     # ローカル MCP サーバー登録
├── .claude/                      # コマンド + mode/style 設定
├── community-skills/             # 24 スキル: probe(3) dive(5) track(3) landscape(3) + shared
│   └── _shared/signal-block.md   # 出力標準（EN + 中文）
├── anthropic-equity-research-skills/  # 内蔵深掘りリファレンス（遅延ロード）
├── mcp-server/                   # FastMCP サーバー：SQLite キャッシュ + クライアント群
├── scripts/                      # ⭐ valuation.py · forensic.py（標準ライブラリのみ）
├── prompts/                      # Claude Code 以外のユーザー向け純プロンプトモード
├── docs/
│   ├── data-sources.md           # EN · 中文简体 · 中文繁體
│   ├── tools.md                  # MCP ツールリファレンス（EN · 中文 · 繁體）
│   └── industries/               # セクター KPI パック
└── SKILL.md                      # レジストリ用スキルマニフェスト
```

## 🧠 トークン規律

- スキルは各 300 行以下・オンデマンドロード。内蔵深掘りリファレンスは明示選択時のみ遅延ロード
- MCP 出力上限：価格履歴 ≤100 行・一括 ≤10 銘柄・SQL ≤20 行
- 単一銘柄の繰り返し呼び出しより `batch_ticker_info` を優先。生の財務諸表より事前集計レシオを優先
- `--depth quick|balanced|deep` で証拠量を問いの規模に合わせる

## 🤝 謝辞

- バリュエーション手法は [rollingSirius/equity-research-skill](https://github.com/rollingSirius/equity-research-skill)（MIT）を改変——ゼロ依存標準ライブラリに書き直し
- シグナルブロック形式とテーゼ反証パターンは [yennanliu/InvestSkill](https://github.com/yennanliu/InvestSkill) に着想
- 内蔵深掘りスキルは Anthropic の株式リサーチスキル集を改変

## 📄 ライセンス

MIT —— [LICENSE](LICENSE) を参照。
