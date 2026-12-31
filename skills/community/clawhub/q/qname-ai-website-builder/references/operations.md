# 一句话建站执行说明

本文分两部分：先生成本地预览，再按需连接 Qname 发布。任何外部操作前，先确认用户是否已经明确要求，并且只操作已配置、已授权的连接。

## 一、本地预览（无需账号或 API Key）

脚本位于 `scripts/build_site.py`，样式位于 `templates/site.css`，只需要 Python 3.8+ 标准库。

```sh
python3 scripts/build_site.py --list-templates
python3 scripts/build_site.py --version
python3 scripts/build_site.py --input examples/service-chair.json --out qname-site-preview --template service
python3 scripts/build_site.py --input examples/product-lighting.json --out qname-site-preview --template product
python3 scripts/build_site.py --input examples/creator-designer.json --out qname-site-preview --template creator
```

常用参数：

- `--input FILE`：必填，读取本地 `site.json`。
- `--out DIR`：输出目录，生成 `DIR/index.html`；目录不存在时会创建。
- `--template service|product|creator`：覆盖 `site.json` 里的 `template`。
- `--check`：只校验并输出摘要，不写文件。
- `--list-templates`：列出模板和适用场景。
- `--version`：打印 `ai-website-builder 2.0.0`。

成功时标准输出是 JSON，例如：

```json
{
  "ok": true,
  "output": "/absolute/path/qname-site-preview/index.html",
  "previewUrl": "file:///absolute/path/qname-site-preview/index.html",
  "template": "service",
  "name": "南京藤椅换面",
  "sections": 4,
  "bytes": 23456
}
```

失败时退出码为 `2`，错误写到标准错误（stderr），不要忽略错误继续声称生成成功。常见错误：

- `sections[0].items 至少需要一项`：必填数组为空。
- `hero.primary.href 指向不存在的锚点 #contact`：导航或按钮锚点没有对应 section id。
- `链接需以 ... 开头`：链接使用了 `javascript:`、未知协议或协议相对地址。
- `图片地址不能包含空白字符` / `不支持的图片地址协议`：图片地址不符合规则。
- `找不到输入文件` / `不是有效 JSON`：先修正输入路径或 JSON。

### 生成后检查

1. 读取返回的 `output`，确认 `index.html` 确实存在，大小不为零。
2. 打开 `previewUrl`（或等效的本地文件地址）检查首屏、移动端宽度、导航跳转和按钮去向。
3. 核对占位联系方式是否仍需替换；未确认的联系方式只标为占位，不能直接发布。
4. 核对页面文字是否全部来自用户提供或获准公开的事实；没有核实的规格、价格、资质、案例和评价不要写进预览。
5. 检查 `site.json` 中被忽略或未使用的字段没有误导用户；需要修改时改 JSON 后重新生成。

模板选择建议：

- `service`：本地服务、工作室、门店单页，暖色编辑风，首屏居中。
- `product`：产品、外贸、经销询盘，深色分栏首屏，适合英文或双语产品页。
- `creator`：个人主页、作品集、接单介绍，强排版和大字号。

## 二、获准发布到 Qname

只有在用户明确要求发布，并且存在已配置、已授权的 Qname 连接时才继续。发布涉及本地托管、自定义域名和可能产生的费用；域名注册另计。不要把本地生成的 `index.html`、CSS 或 HTML 片段直接当作 Qname 的站点结构上传。

1. **新建草稿**：已有站点跳过此步。仅在用户明确要求并批准新建时，通过账号级 MCP 调用 `create_site` 创建未发布草稿。按页面结构选 `onepager`、`blog` 或 `portfolio`，例如 `{"name":"南京藤椅换面","type":"onepager"}`。结果不确定时不要重复创建。账号级创建权限不等同于单站编辑权限。
2. **定位站点**：需要对应的单站 MCP。依次调用 `get_editing_guide`、`get_site`，核对站点身份和草稿版本，再用 `get_page` 读取涉及的页面。连接缺失或目标不匹配就停止远程操作，交付本地预览、文案和拟改清单，并说明尚未写入。
3. **转换内容**：把本地 `site.json` 的首屏和区块内容，按 `get_editing_guide` 返回的操作说明转换成 Qname 的节点和属性；图片先用 `upload_asset` 登记，只引用其返回的素材地址。不要虚构 Qname 不支持的字段。
4. **写入草稿**：每批上传、修改前确认目标、内容和范围。每次 `apply_ops` 最多 40 项，传入最新 `expected_revision`；逐项检查成功与失败。遇冲突先重读、比较差异再合并，保留无关改动，不盲目重放已经成功的操作。
5. **审计与审阅**：运行 `audit_site`，报告实际保存内容、版本、阻断错误和警告。草稿默认保密；仅在获准时私下向授权审阅人提供工具实际返回的签名预览链接，标明「私密预览，未发布」。否则提供文字审阅或本地预览，但不能把它说成 Qname 草稿。
6. **发布**：先说明当前托管、自定义域名和费用安排。仅在托管有效、具备发布权限、审计无阻断错误且用户已审阅并单独明确批准该版本时发布。临发布前用 `get_site` 复核版本；版本有变须重新审计、审阅和确认。只有发布成功后才原样交付该次返回的 `url`，不可用预留地址、本地文件或预览链接代替。未成功则保留草稿并说明原因。

## 权限与数据边界

- 不索取账号密码、令牌、验证码或支付信息；不把令牌放进聊天、截图、网址或 `site.json`。
- 不把用户文件、私密预览或联系方式发送到未获授权的第三方；本地预览的图片引用是否需要联网由用户提供的图片地址决定。
- 只在用户批准的范围和版本内操作；素材、联系方式和发布范围变化都要重新确认。
