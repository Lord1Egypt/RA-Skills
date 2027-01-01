# build-pipeline.md — 端到端编排(0.76)

> 何时读我:要从一份 brief 一口气生成草稿、页面和闸门结果,而不是手动逐步调用时。
> 最短路径:输入 → 五步流水线 → 输出文件 → 失败语义 → 命令。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 输入

`--brief brief.json`(同 scaffold:goal/content/tone + 可选 headline/lead/points/facts/assets/cta/price)。
`--world` 可选:不指定时用概念卡排序第一名,并把候选理由写进 manifest。

## 五步流水线

```
brief ──choose_world──▶ world
      ──scaffold──────▶ doc.json      (aesthete.doc/1)
      ──render────────▶ page.html
      ──gates─────────▶ render.validate + wow 四闸 + 微文案 P1
      ──audit(可选)───▶ L1 渲染审计(Playwright;P1=0 才算过)
      ──▶ manifest.json (aesthete.build/1)
```

## 输出(默认 out-dir)

- `<name>.html`:页面(纯 ASCII/UTF-8,无外链依赖);
- `<name>.doc.json`:内容模型(可改后单独 render);
- `<name>.manifest.json`:`aesthete.build/1`——world + 选择理由、brief/doc/page 的 sha256、
  三道闸门结果(`render_validate` / `wow` / `copy_p1` / `l1`),以及总判定 `ok`。

## 失败语义

- 未知世界 / doc 校验失败 → 抛错,不写半成品;
- wow 不过或微文案 P1 → 文件仍写出供检查,但 manifest `ok=false`,CLI 退出码 1;
- `--audit` 且 L1 有 P1 → `ok=false`;L1 跑不起来(无浏览器)→ 记 error 并 `ok=false`,不静默放过。

## 命令

```bash
python engine/cli.py build --brief engine/examples/brief-full.json --world nocturne --out-dir out/
python engine/cli.py build --brief engine/examples/brief-full.json --out-dir out/ --audit --width 390 --height 844
```

## 边界

- assets 路径按原样写入 HTML,不复制文件——发布时把 out-dir 与素材目录一起部署即可;
- build 是编排壳,单层能力仍在 concept/scaffold/render/wow/repair,可单独调用;
- 想复算/对比:比较 manifest 里的 sha 字段即可。
