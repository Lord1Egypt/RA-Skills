# free-games-claim

Epic Games Store / Steam / GOG の「期間限定でもらえる無料ゲーム」を見つけて、ログイン済みブラウザで受け取る OpenClaw スキル。

ブラウザ拡張 [spin311/epic-free-games-claim](https://github.com/spin311/epic-free-games-claim) (GPL-3.0) の調査結果（どこを見れば無料作品が分かるか、どのボタンを押すか）を参考に書き起こした。コードは流用していない。

## しくみ

| 段階 | やること | ログイン |
| --- | --- | --- |
| 検出 | `scripts/free_games.mjs` が公開 API/ページから今無料・次に無料を集める | 不要 |
| 受け取り | エージェントが OpenClaw の `browser` でストアのボタンを押す | 必要 (本人が一度だけ) |
| 記録 | 結果を `state/claims.json` に残し、二度押しと無限リトライを防ぐ | - |

## 使い方

```bash
node scripts/free_games.mjs list       # 今無料 + 予告
node scripts/free_games.mjs pending    # まだ受け取っていないもの
node scripts/free_games.mjs record --store epic --url <URL> --outcome claimed
node --test tests/*.test.mjs
FREE_GAMES_COUNTRY=JP node scripts/free_games.mjs pending   # 地域を指定
```

## 前提

- Epic は headless ブラウザを Cloudflare で止める。画面ありで起動するプロファイルを用意し、各ストアへ一度ログインしておく。手順は [references/browser-setup.md](references/browser-setup.md)。
- 拡張機能版にある IndieGala と Prime Gaming はまだ入れていない。
