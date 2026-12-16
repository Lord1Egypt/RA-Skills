# 运行案例（脱敏示意）

每步成本以官网套餐为准；`--dry-run` / `--doctor` / `--version` **不计费**。真拉取按次或包月扣减。

## 1. 产品种草 · 美妆个护选题

**用户问法**：「产品种草里美妆个护最近什么笔记在跑？」

```bash
# 先验参（免 Key）
node "{baseDir}/scripts/pugongying/content-square-cli.js" --dry-run --type 2 --industry "美妆个护" --limit 10
# 真拉取
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10
```

**返回摘要**：`status=success`，约 10 条笔记；向用户摘标题 / 作者 / 互动 / 链接。  
**后续**：筛视频加 `--note-type 2`；发现场域加 `--placement 1`。空结果先去掉附加筛。

## 2. 小红书热门 · 美食视频对标

**用户问法**：「热门榜美食类目只要视频」

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 1 --category "内容类目#美食" --note-type 2 --limit 10
```

**返回摘要**：榜 1 用 `--category`（勿用 `--industry`）。  
**后续**：可换 `所属行业#美妆`；勿传 `#` 二级类目。

## 3. 客资收集 · 家居发现页

**用户问法**：「客资收集家居家装，发现页」

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 5 --industry "家居家装" --placement 1 --limit 10
```

**返回摘要**：`--placement 1` = 发现。  
**后续**：近 7 日 `--time 7`；按阅读率 `--sort 3`。

## 4. 免 Key 自检

```bash
node "{baseDir}/scripts/pugongying/content-square-cli.js" --doctor
node "{baseDir}/scripts/pugongying/content-square-cli.js" --version
```

完整信封样例：`examples/dry-run.json`、`examples/success.json`。
