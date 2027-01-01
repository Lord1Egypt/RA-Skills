# 知网在售产品结构与选型规范

> **重要**：本文件只说明产品用途与判断边界，**不包含静态价格**。所有实时在售 `product_code`、单价、字数上下限与支持扩展名，一律以调用 `cnki_list_products` 的实时返回结果为准。

## 常见产品类别与编码用途说明

| 类别 (`category`) | 典型编码 (`product_code`) | 适用场景 | 选型要点 |
|---|---|---|---|
| `check`（文字复制比查重） | `CNKI_UNDERGRADUATE` | 本科、专科毕业论文 | 须以学校/导师当年度要求为准 |
| `check`（文字复制比查重） | `CNKI_GRADUATE` | 硕士、博士研究生学位论文 | 不可用本科版替代硕博论文 |
| `check`（文字复制比查重） | `CNKI_JOURNAL` | 期刊投稿、编辑部初审预检 | 个人预检不等同期刊终审库 |
| `aigc`（AIGC 风险检测） | `CNKI_AIGC` | 中短篇论文 AIGC 风险检测（8 万字符以内） | 与文字复制比查重相互独立 |
| `aigc`（AIGC 风险检测） | `CNKI_AIGC_OVER_80000` | 长篇论文 AIGC 风险检测（8 万字符及以上） | **常见不支持 `.txt`**，须以实时 `allowed_extensions` 为准 |

## 调用规范
1. 任何推荐前必须先调 `cnki_list_products`。
2. 选定具体 `product_code` 后再调 `cnki_recommend_product` 并尽量传入用户预估 `char_count`，以便服务端实时检查是否越界。
3. 严禁把模糊中文词（如 `"本科"`、`"查重"`）直接当作 `product_code` 传给工具。
