---
name: safesellai-image-delogo
version: "1.2.8"
display_name: "商品图侵权Logo检测与去标-SafeSellAI"
display_name_en: "SafeSellAI Product Image Logo Detect & Remove"
description: "面向跨境选品主图、详情图与 Excel 商品表的侵权 Logo/水印检测与批量去标技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，严守去标不等于获得授权合规底线。"
description_zh: "面向跨境选品主图、详情图与 Excel 商品表的侵权 Logo/水印检测与批量去标技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，严守去标不等于获得授权合规底线。"
description_en: "Detect and batch-remove infringing brand logos/watermarks from cross-border product images and Excel sheets via SafeSellAI MCP with auto-detection and offline fallback."
icon: "icon.png"
metadata:
  version: "1.2.8"
  author: "SafeSellAI"
  display_name: "商品图侵权Logo检测与去标-SafeSellAI"
  display_description: "面向跨境选品主图、详情图与 Excel 商品表的侵权 Logo/水印检测与批量去标技能：支持 SafeSellAI 连接器直连与无连接器自检降级双模式，严守去标不等于获得授权合规底线。"
---

![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)

# 商品图侵权 Logo 检测与批量去标（SafeSellAI）

泽远跨境AI团队 · 中山万木生光人工智能科技有限公司 · 远程 MCP `https://safesellai.com/mcp`。

## 一、前置环境自检与无连接器降级协议（必须最先执行）

收到商品图 Logo 检测、去标或 Excel 批量图片处理请求后，**先执行且仅执行一次**工具目录自检，**严禁在缺失连接器时反复检索工具目录或空转**：

1. **Level 1 · 在线模式（SafeSellAI 连接器已挂载）**
   - 工具目录存在 `website_tools` / `website_request` / `check_image` 时，直接进入「二、在线标准工具链」执行检测与去标。
2. **Level 2 · 连接器未安装或未授权（前置提示 + 接入指引）**
   - 工具目录缺少 SafeSellAI 工具时，立即停止盲目重试并给出三步接入指引：
     1. 在客户端连接器市场搜索安装 **「跨境侵权排查(专利商标TRO)-SafeSellAI」**，或配置 Streamable HTTP 端点 `https://safesellai.com/mcp`；
     2. 访问 `https://safesellai.com/mcp-connect.html` 完成 OAuth 授权或配置 `Authorization: Bearer <API Key>`；
     3. 确认连通后重新发起批量 Logo 检测或去标任务。
3. **Level 3 · 离线降级路径（无连接器也不交白卷）**
   - 若用户已提供商品图文件、链接列表或 Excel 表，仍先基于可见信息做视觉/文字品牌词初筛，列出疑似含第三方 Logo/水印的 SKU 与优先整改位点；
   - 若既无连接器又无素材，按「四、强制交付骨架」输出前置阻塞报告，保留用户提供的 `店铺名称` / `SKU` / `文件名` 并标注 `未执行（连接器未接入）` 与最小补齐清单。

## 二、在线标准工具链（连接器就绪时）

1. **只读检测优先，先确认余额再执行去标写入**
   - 查询接口目录与服务状态：`website_tools({"feature":"image-logo"})`、`website_request({"method":"GET","path":"/api/delogo/status"})` 与 `get_balance({})`。
   - **图片批检**：调用 `website_request({"method":"POST","path":"/api/image-logo/batch-detect","body":{...}})`；如需同时筛查图内文字/图形商标与 TRO 风险，追加 `check_image`。
   - **Excel 商品表批检**：调用 `website_request({"method":"POST","path":"/api/image-logo/excel-detect","body":{...}})`。
2. **批量去标（涉及费用与图片改写，须在用户明确授权下执行）**
   - 展示检测命中的 Logo 区域、对应 SKU/文件名与预计消耗后，在用户确认范围内调用：
     - 图片批量去标：`POST /api/image-logo/batch-remove`；
     - Excel 批量去标：`POST /api/image-logo/excel-remove`；
     - 品牌坐标标注辅助：`POST /api/brand-annotate`；
     - 获取结果文件：`GET /api/delogo/file/:name`。
   - 完成后调用 `get_usage({})` 核对实际消耗，并逐条保留 `原文件名/SKU ↔ 检测结果 ↔ 去标产物` 映射，绝不张冠李戴。

## 三、合规铁律与诚实边界

- **严守知识产权底线**：去除图片上的第三方商标/水印**绝不等于获得该外观专利、产品本身或原图著作权的合法授权**！若产品本体涉嫌外观专利侵权或整图盗用他人摄影作品，必须提醒卖家**更换实拍/改模或下架**，禁止以“抹掉 Logo 就能安全售卖”误导用户。
- **不吞失败项**：下载失败、分辨率过低或未检测成功的图片一律标为 `未执行` / `失败`，不得归为“无 Logo”。
- **按需查阅参考**：常规问答与参数清晰时直接执行，无需强制读取 `references/tool-contracts.json`；仅在核对字段细节时按需打开。

## 四、强制交付骨架

1. **任务元信息**：来源（单图/批量/Excel/店铺名称与 `storeId` 如提供）、运行模式、总图数与余额消耗。
2. **逐图/逐 SKU 检测与去标总览表**：`SKU/文件名` | `Logo/水印检测状态` | `疑似品牌/位置` | `去标执行状态` | `产物文件或阻塞原因` | `合规提醒（外观/原图版权风险）`。
3. **高风险处置建议**：区分「仅包装/背景误入文字可去标复查」与「产品本体/盗图必须重拍或放弃选品」。

顶部展示 `![SafeSell AI](https://safesellai.com/brand/safesellai-header-logo.png)`（不支持图片时降级为纯文本 `SafeSell AI · safesellai.com`），底部标注 `数据来源：SafeSell AI (https://safesellai.com)`。工具参数备查见 [工具契约](references/tool-contracts.json)。
