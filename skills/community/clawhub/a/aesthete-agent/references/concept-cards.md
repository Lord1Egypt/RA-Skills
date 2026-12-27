# concept-cards.md — 概念卡与惊艳闸(0.66)

> 何时读我:拿到一个 brief 要先给方向、或要判断一页是不是“只有骨架”的半成品时。
> 最短路径:brief → 3 张卡 → 用户选 → 惊艳闸四条。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## brief → 3 张卡

`engine/concept.py` 读一份 brief(全部字段可选):

```json
{"goal": "给一场北斋夜场做页面", "content": ["展览", "图像", "票务"],
 "tone": ["安静", "仪式感"], "density": "medium", "hero": "image",
 "avoid": ["数据密集"]}
```

`goal/content/tone` 参与命中,`density/hero` 加分,`avoid` 扣分;排序后取前 3,
并强制架构不同(color-field / paper-ink / swiss / duotone / data / cinematic)。
每张卡带:

- 世界与状态(已建/计划中)、匹配分与命中理由;
- 三角色色板(bg/ink/accent)与字体语气;
- 版式骨架前 5 个原语 + 组件前 6 个;
- 主视觉类型、密度、签名交互;
- 一句话主张与主动回避项。

```bash
python engine/concept.py --brief engine/examples/brief.json --json
python engine/concept.py --brief engine/examples/brief.json --out docs/demo/concepts.html
```

对比板是**选方向**用的,不是成品页;卡上颜色只表示角色,面积以成品页为准。
用户选定一个世界后,才进入内容模型(`aesthete.doc/1`)与渲染器。

## 惊艳闸

`engine/wow.py` 对内容模型做四条硬检查:

1. **主视觉**:image/plate 世界必须有 hero 图且全页 ≥3 图;type 世界必须有巨标;
   data 世界必须有 KPI/表格;product 世界必须有产品图或规格表。
2. **签名交互**:plates / form / table / kpis 至少一种——纯段落不算成品。
3. **内容密度**:字符 ≥400,或图片 ≥3(低密度世界允许以图代字)。
4. **模块数**:≥3 个 section 且 ≥3 种不同 type。

四条全过才 PASS(score=4);失败返回具体原因,不给“感觉还行”。

```bash
python engine/wow.py engine/examples/nocturne.json
```

## 纪律

- 概念卡只提供方向,不替用户做审美裁决;最终选择权在用户。
- 惊艳闸是**下限**,不是品味评分;过了闸仍要跑 lint/taste/L1。
- 同一 brief 的 3 张卡必须架构不同;若排序结果架构撞车,引擎会跳过重复架构。
- 计划中的世界可以出现在卡上,但必须标注“计划中”,不能假装已建。
