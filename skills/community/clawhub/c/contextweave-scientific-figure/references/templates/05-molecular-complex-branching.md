# SF-05 分子复合体机制与双通路分流图（Molecular Complex & Dual-Branch）

## 1. 模板画像（When to Use / Avoid）

- **适用场景（When to Use）**：核心是一个**高辨识度大分子复合体**（如 CRISPR-Cas9/sgRNA/DNA、核糖体翻译复合体、泛素连接酶复合体、表观遗传修饰复合体），由该核心事件向右侧分叉出**两条并行的分子通路、修复机制或调控结局**。
- **排除边界（Avoid）**：
  - 需展现完整细胞膜、胞质和细胞核三层空间位置 → 改用 [SF-02 跨膜信号通路](02-signaling-pathway.md)；
  - 重点展示物理材料切块或电池/光伏多层器件 → 改用 [SF-06 材料多尺度结构](06-materials-device-mechanism.md)；
  - 重点是两组平行对照实验结果比较 → 改用 [SF-09 对照机制比较](09-comparative-mechanism-control.md)。

## 2. 空间构图与视觉文法

- **左 3D 分子核心 + 右上下双分区支路**（吸收 A1 8/8 全绿及竞品实测亮点）：
  - **左侧核心区**：展示连续的 3D 分子复合体物理结构（例如 Cas9 蛋白双叶结构域、sgRNA 茎环、靶 DNA 局部解链与切口形成 DSB），不要把左图末端长尾拖进右侧文字区；
  - **右侧双支路分区**：上下或并排清晰分开两条支路（例如上方支路 A，下方支路 B），每条支路有明确的中文区标题与短句步骤节点；如存在特异性小分子抑制剂阻断其中一条支路（从而间接地提升另一条支路占比），务必使用高亮 T 型抑制端标出。
- **视觉分区提示**：可在请求中要求“右侧两条支路分区界限分明、彼此独立避免连线交叉”，配合导出 PPTX/VSDX 后如需要可一键为两块背景加极浅低饱和底板。

## 3. 原文科学槽位抽取表

| 槽位 | 要求 | 提取内容与缺失处理 |
| --- | :---: | --- |
| `核心分子复合体及物理事件` | 必填 | 复合体组成（如 Cas9 + sgRNA + 靶 DNA）、关键位点（如 PAM `5'-NGG-3'`、结构域 HNH/RuvC）及产物/状态（如 DSB）。 |
| `分叉支路 A（机制与结局）` | 必填 | 参与蛋白/因子序列及最终表型/编辑结局（如 Ku70/Ku80 → DNA-PKcs → DNA Ligase IV → Indel 基因敲除）。 |
| `分叉支路 B（机制与结局）` | 必填 | 第二条竞争或互补支路及结局（如供体模板 + RAD51 → 链入侵 → 精确基因敲入/点突变）。 |
| `外部干预 / 抑制剂调控` | 可选（高价值） | 小分子或基因干预对某支路的特异性抑制（如 `SCR7 ⊣ DNA Ligase IV`）。 |

## 4. CW 自包含中文请求编译模板

```text
绘制科研机制图：【分子复合体名称与分流主题】。
1. 核心识别与催化结构：【说明核心蛋白复合体、引导分子/辅因子如何识别靶序列或底物位点，激活哪几个结构域并产生什么关键分子状态/缺口】。
2. 【支路 A 名称】：【依次列出招募的蛋白复合体或催化酶、分子事件与最终生物学结局】。
3. 【支路 B 名称与调控】：【列出另一支路所需模板/关键因子、介导的反应与精确结局；如有小分子抑制剂，明确写出其特异性抑制支路 A 的哪一个关键酶（使用抑制端）从而偏向支路 B】。
构图要求：左侧为单个连续的分子复合体 3D 核心结构（尾部不伸入右侧区），右侧分上下两条互不干扰的清晰支路分区，区标题可读，抑制端与激活箭头明确区分，中文标签与连线独立可编辑。
```

## 5. 推荐现网 CLI 参数

- 默认推荐（与 `catalog.json` 一致）：
  - `--diagram_type general --enable_illustrations true --visual_style scientific_editorial --canvas_aspect 16:9 --diagram_style hybrid --morphology container --style_ink "#1E4E79" --use_default_palette`
- 若小分子抑制剂需突出强调，可使用 `--accent_targets '[{"name":"SCR7","color":"#D55E00"}]'`（注意配色规则见 `references/ops/palette.md`）。
- 此卡走常规联合生成，通过独立关系分支表达复合体的两条路径。

## 6. 配套无字底图与透明图元提示词参考

- **底图原则**：仅在左 40% 画布区域绘制单一连续分子复合体（例如浅蓝双叶 Cas9 包裹青绿 sgRNA 与解链 DNA 切口），右 60% 保持纯白无杂质；DNA 链在左区内部自然收尾，避免向右刺入写作区。
- **局部图元原则**：游离的修复蛋白复合体（Ku70/80、RAD51 丝）、供体模板短链、小分子抑制剂晶体球棒、结局示意图置于透明底精灵图表。

## 7. 完整脱敏示例与专属 QA 清单

### 可直接提交的 `# Request` 示例（锚定 A1）

```text
绘制科研机制图：CRISPR-Cas9 靶向切割与双链断裂修复分流机制。1. 靶向识别与切割核心：sgRNA 引导 Cas9 核酸内切酶识别靶 DNA 上游 PAM 序列（5'-NGG-3'）并与目标链互补配对，激活 HNH 与 RuvC 结构域剪切双链 DNA 形成双链断裂（DSB）。2. 非同源末端连接（NHEJ）支路：Ku70/Ku80 异源二聚体结合 DSB 末端并招募 DNA-PKcs，最终由 DNA Ligase IV 连接断裂末端，引入随机插入缺失（Indel）实现基因敲除。3. 同源定向修复（HDR）支路与调控：在同源供体模板存在下，RAD51 结合单链末端介导链入侵并完成精确基因敲入或点突变修复；小分子抑制剂 SCR7 特异性抑制 DNA Ligase IV 从而阻断 NHEJ 通路（抑制边），提高 HDR 精确编辑效率。要求清晰区分 Cas9-sgRNA-DNA 物理识别核心与 NHEJ、HDR 两条修复支路，抑制边与激活箭头明确。
```

### 对应执行命令

```bash
node scripts/generate_contextweave.cjs \
  --input_file "<工作区内 request_crispr_cas9.md 绝对路径>" \
  --output_name "crispr_cas9_dsb_repair" \
  --output_dir "docs/diagrams" \
  --diagram_type general \
  --enable_illustrations true \
  --visual_style scientific_editorial \
  --canvas_aspect "16:9" \
  --diagram_style hybrid \
  --morphology container \
  --style_ink "#1E4E79" \
  --use_default_palette
```

### 专属 QA 自检清单
- [ ] 左侧分子复合体核心是否没有把相同蛋白名字重复标 2–3 遍？
- [ ] `5'-NGG-3'`、PAM、HNH/RuvC 等核心术语是否拼写无误且指向对应结构？
- [ ] 右侧两条支路标题与节点是否有充足间距、不互相叠压？
- [ ] 小分子抑制剂 `SCR7` 到 `DNA Ligase IV` 是否表现为清晰的 T 型抑制端？
