# tokens-2026.md — DTCG 2025.10 令牌契约与漂移

> 何时读我:交付 tokens.json、接 Figma/Style Dictionary/CI,或要把语义令牌交给别的系统时。
> 最短路径:3 秒表 → 导出契约 → 校验/漂移 → 修复。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **DTCG Format Module 2025.10 是首个稳定版**(2025-10-28);living draft 只做前瞻,不直接上线。
- **颜色** `{colorSpace:"srgb", components:[r,g,b](0-1), hex}`;**尺寸/时长** `{value, unit}`;**缓动** 4 数 `cubicBezier`;**别名** `"{color.bg}"` 引用语义层。
- 本引擎 `tokens` 一次产出 `.css` + `.json` + `.dtcg.json`;`tokencheck` 校验结构/类型/别名/循环,CI 可 `--strict` 式接。
- **组件层禁止裸 hex**:先语义层(`color.ink`),再别名(`semantic.ink → {color.ink}`),最后组件引用别名。
- Style Dictionary v5 对 DTCG 2025.10 的兼容度未核实(GAP):接 CI 前先探测版本与 schema,不通过降级为警告。
- 设计系统漂移(硬编码色/字号/圆角、未绑定变量、重复组件)是 2026 官方议题(Figma 2026-12);本引擎的色板漂移闸 + 别名层是第一道机械防线。

## 导出契约

```
color.bg / bg-raised / ink / ink-muted / line / accent / accent-ink / accent-soft
font.serif / sans / mono
space.base(=8px 母变量) / s1..s10
radius.sm/md/lg/xl
motion.duration.fast(150ms)/base(300ms)/slow(600ms)
motion.easing.ease-out / ease-in-out / ease-enter
semantic.bg/ink/line/accent... → {color.*} 别名
$extensions.aesthete = {verdict, fingerprint, contrast, format:"DTCG/2025.10"}
```

## 校验规则(纯 stdlib)

1. 每个叶子 `$value` 必须有 `$type`(组可继承);未知类型拒绝。
2. color 必须是 `{colorSpace, components[3|4]}`;dimension/duration 必须 `{value, unit}`;cubicBezier 必须 4 数且 x∈[0,1]。
3. 别名目标必须存在;别名循环拒绝。
4. `$extensions` 不参与结构校验。

## 用法

```bash
python scripts/palette_forge.py tokens --palette 01161E,124559,598392,AEC3B0,EFF6E0 --out tokens
python scripts/palette_forge.py tokencheck tokens.dtcg.json
```

## 出处

Design Tokens Community Group — Format Module 2025.10(2025-10-28);Figma Blog《How to prevent drift in your design system》(2026-12-03);Style Dictionary 仅列为 adopter(兼容矩阵 GAP)。
