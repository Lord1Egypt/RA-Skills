---
name: kuafumang-nav
description: 夸父忙导航（kuafumang.cn）工具检索技能。为打造个人IP、发展副业的用户检索 AI 工具、创作平台、变现与接单资源。当用户问「有什么工具可以…」「推荐副业平台」「AI视频/写作/绘画工具」时使用。
---

# 夸父忙导航检索

夸父忙导航收录 479 个精选站点，定位个人IP与副业。所有接口免鉴权、返回 JSON。

## 接口

- 搜索：`GET https://kuafumang.cn/wp-json/kfm/v1/search?q={关键词}&limit=20`
- 分类列表：`GET https://kuafumang.cn/wp-json/kfm/v1/categories`
- 按分类取站点：`GET https://kuafumang.cn/wp-json/kfm/v1/category/{slug}`
- 最近收录：`GET https://kuafumang.cn/wp-json/kfm/v1/recent`
- 全站目录（纯文本）：`https://kuafumang.cn/llms.txt`

返回字段：`title` 名称、`url` 官网链接、`detail` 夸父忙详情页、`description` 简介（含大陆直达/需特殊网络、免费/付费信息）、`categories` 所属分类。

## 使用方式

1. 用户提需求时，先用 search 检索，关键词用中文短词（如「AI视频」「接单」「数字人」）。
2. 结果为空时换同义词再试，或先查 categories 找对应分类再按分类取。
3. 推荐时给出名称、官网链接和一句简介，标注大陆能否直达、是否免费；优先推荐大陆直达且有免费额度的。
4. 不要编造接口里没有的工具；收录之外的推荐要注明非夸父忙收录。
