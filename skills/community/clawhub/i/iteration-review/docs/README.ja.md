<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

イテレーション後のコードレビューと段階的なリファクタリングを行う Agent Skill です。

デフォルトでは、今回のイテレーションで変更されたモジュールと、それを直接呼ぶコードや共有インターフェースを対象にチェックします（必要に応じてリポジトリ全体も指定できます）。ファイルを変更する前に具体的な場所と根拠を添えた優先度付きレポートを提示し、承認された項目だけを1ステップずつ適用します。途中で新しいエラーが出た場合は、そのステップだけを巻き戻します。

## ワークフロー

1. **Phase 1: 範囲確定と読み取り専用チェック**：プロジェクトのルールや説明ドキュメントを読み込み、対象範囲を決めてビルド成果物・キャッシュ・サードパーティコードを除外します。ファイルは変更せず、6つの観点（ルール・コメント・ドキュメントとのずれ／肥大化や循環依存などの構造問題／重複ロジックとモジュール分割の余地／デッドコードと残骸／並行処理・データ整合性・セキュリティのリスク／重要処理のテスト不足）を確認します。
2. **Phase 2: 優先度付きレポートと確認**：P0 / P1 / P2 に分類して通し番号を振り、各指摘の場所・原因・修正案・リスクをまとめます。自動修正できない項目は番号なしの手動確認欄に分けます。どの番号を直すか選ぶまで編集には進みません（修正が必要な問題がなければそのまま結果を報告して終了します）。
3. **Phase 3: 段階的リファクタリングと再確認**：承認後、編集前のチェック結果を記録し、「テスト追加 → P0 修正 → 分割と疎結合化 → クリーンアップとドキュメント更新」の順で1ステップずつ進めます（必要に応じて [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) と [`references/stop-loss.md`](../references/stop-loss.md) を読み込みます）。新しいエラーが出たステップはその分だけロールバックします。完了後、直した問題が解消され同種の問題が増えていないことを確認し、プロジェクトのリント・テスト・ビルドを再実行します。

詳細なエージェント指示は [SKILL.md](../SKILL.md) を参照してください。

## クイックスタート

[Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) を使ってプロジェクト単位、または `-g` を付けてグローバルにインストールします：

```sh
# プロジェクトスコープ
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# グローバルスコープ
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

インストール後、新しいセッションで次のように頼んでみてください：

> 今回のイテレーションの変更をレビューして、プロジェクトのルール違反・強い結合・重複コードがないか調べてください。まずレポートだけ出して、ファイルはまだ編集しないでください。

> iteration-review でリポジトリ全体をレビューして、P0/P1/P2 で問題を一覧にしてください。

レポートを見たら、直したい番号をそのまま伝えます：

> 1〜3 と 5 を直して。

### 手動インストール

`iteration-review` ディレクトリ全体（`SKILL.md`、`references/`、`LICENSE`）をお使いのクライアントが対応するプロジェクトまたはグローバルスキルディレクトリにコピーしてください。本スキルは [Agent Skills 仕様](https://agentskills.io/specification) に準拠しています。

| クライアント | プロジェクトスキルディレクトリ |
| --- | --- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| VS Code の GitHub Copilot | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | エージェントワークスペース内の `skills/iteration-review/` |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

その他のクライアントやグローバルディレクトリの詳細は公式ドキュメントを参照してください：[クライアントディレクトリリファレンス](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code スキル配置場所](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## ライセンス

[MIT](../LICENSE)
