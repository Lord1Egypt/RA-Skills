# HTML / HTTP 协议坑位手册 — 解析网页数据时真正会咬人的细节

## 目录

- 1. 编码：三源仲裁，GBK 必须归一到 GB18030
- 2. 表格：colspan/rowspan 是矩阵错位之源
- 3. lxml 的三个隐蔽陷阱
- 4. HTML→Markdown：拼接方式是铁律
- 5. 正文抽取：容器分数天然高，必须"下沉"
- 6. 链接：懒加载属性与协议相对地址
- 7. 分页四形态（识别 ≠ 可执行）
- 8. 选择器稳定性阶梯（自动化脚本的寿命取决于此)
- 9. 框架指纹与"数据岛"：渲染前先找捷径
- 10. HTTP 层侦察要点（probe_http）
- 11. iframe：数据不在主文档里
- 12. 表单侦察（C4 交互的输入）
- 附：写新解析逻辑的自检清单


> 本文是 `html_extract.py` / `probe_site.py` 实现过程中实测踩坑的固化。
> 每条都标注了"病"（症状）与"治"（本 skill 的处理方式），写新解析逻辑前先过一遍。

---

## 1. 编码：三源仲裁，GBK 必须归一到 GB18030

**病**：中文老系统乱码的头号来源。编码信息有三个出处且可能互相矛盾：
1. HTTP 头 `Content-Type: text/html; charset=gbk`
2. HTML `<meta charset="utf-8">` 或 `<meta http-equiv="Content-Type" content="...charset=gb2312">`
3. 都没有 → 只能统计探测

**治**（`detect_encoding`）：
- 优先级：HTTP 头 > meta > 探测。但 HTTP 头写 `ISO-8859-1` 时不可信
  （很多服务器不管什么内容都默认回它），此时以 meta 为准。
- **头与 meta 冲突时要报 `encoding_conflict`**（probe_site 会写进 warnings），
  而不是默默选一个。
- `GBK` / `GB2312` / `CP936` 一律归一到 **GB18030**（超集，gb2312 解不了的生僻字
  和繁体都能解）。
- 解码用 `errors="replace"` 兜底，绝不让解码异常打断抓取；乱码宁可见到 `` 
  也不要崩。
- **正则匹配到 bytes 时先 decode**：`str(b'gbk')` 是 `"b'gbk'"` 不是 `"gbk"`
  ——这个 bug 实测踩过（`normalize_encoding` 收到 bytes 组时）。

## 2. 表格：colspan/rowspan 是矩阵错位之源

**病**：`pandas.read_html` / 朴素的"每行取 td 文本"遇到合并单元格直接错列——
一个 `colspan=3` 会让后面所有单元格左移。多级表头（两行 th）会让列名对不上。

**治**（`extract_tables._expand_grid`）：
- 维护 `occupied` 占位矩阵：`rowspan=r, colspan=c` 的单元格把 `(r×c)` 个格子
  全部填上同一文本，后续单元格自动右移避让。
- 多级表头 `_merge_headers`：自上而下取每列非空值，用 `>` 连接
  （如"基本信息>姓名"），连续重复去重。
- 没有语义表头（无 thead 且首行不是全 th）时，**把首行当表头**——老系统大量如此。
- 列数补齐：按最大宽度补空串，保证矩阵规整。
- 布局表格噪声靠打分过滤（`_score_table`：规模 0.35 / 文本密度 0.25 / 有 th 0.20 /
  非嵌套 0.10 / 非表单内 0.10），页脚"版权所有"那种 1×2 表格自然沉底。

**浏览器渲染后的表格**同理：`browser_engine.table_rows()` 在页面 JS 里做了
同一套 occupied 展开，SPA 页面必须用它（渲染后 DOM 才准）。

## 3. lxml 的三个隐蔽陷阱

1. **`tostring(method="text")` 默认带 tail**。
   `<code>dpkg</code> 与 apt` 取 code 的 text 会把尾巴" 与 apt"一起带上。
   治：`LET.tostring(el, method="text", with_tail=False)`（code 与 pre 两处都要）。
2. **元素文本分散在 `.text` 与子元素的 `.tail` 里**。
   `<li>依赖缺失：使用 <em>X</em>补齐</li>` 只取 `li.text` 会丢"补齐"。
   治：遍历子节点时同时 emit `child.tail`。
3. **cssselect 是独立包**。`lxml` 装了不代表 `.cssselect()` 能用，还要
   `pip install cssselect`。`env_setup.sh` 已把它列入必装依赖。

## 4. HTML→Markdown：拼接方式是铁律

**病**：用 `"\n".join(out)` 拼接翻译结果，行内元素（code/em/strong/a）会被拆成
独立行——`` 验证 `dpkg` 与 `` 变成三行。实测踩过。

**治**（`html_to_markdown`）：
- **铁律：`"".join(out)`** 字符流拼接；块级元素（p/div/li/h1-6/pre/table）
  自己负责在前后 emit `\n\n`；行内元素只 emit 标记不 emit 换行。
- 行内文本用 `inline_text()` 保留首尾空格，否则中英文粘连（`验证\`dpkg\`与`）。
- 最后做行内多空格归一化，但**不跨行合并**。
- 表格转 GFM（`| a | b |` + `| --- |`），pre 转围栏代码块（带语言 class 时
  取 `language-xxx` 的 xxx）。

## 5. 正文抽取：容器分数天然高，必须"下沉"

**病**：按"文本长度 × (1-链接密度)"打分，`body`/大容器永远第一——它们包含所有
内容。选出来的"正文"是整页。

**治**（`extract_main_content._descend_to_core`）：
- 选出最高分节点后继续**下沉**：若某后代分数 ≥ 父的 72%、文本覆盖率 ≥ 55%、
  链接密度不上升，则下沉到该后代，最多 4 层。
- 样板惩罚（`_boiler_penalty`）：nav/breadcrumb/footer/sidebar/版权/备案号
  这些区域的文本按权重扣掉。
- 实测效果：`article#content` 稳定胜出 `body`，面包屑与侧栏推荐被剔除。

## 6. 链接：懒加载属性与协议相对地址

- **href 不一定是 `href`**：懒加载站用 `data-href` / `data-url` / `data-src` /
  `data-link` / `data-original` / `data-target`。`_LAZY_HREF_ATTRS` 全查。
- **协议相对地址** `//cdn.x/a.js` 要补全 scheme（跟 base_url 走）。
- `href="#"` / `javascript:void(0)` 的"下一页"是**点击型分页**，标记
  `needs_click=True`——C2 通道翻不了这种页，要升级 C3/C4。
- 同域判定用 `urlparse(...).netloc`，别用字符串 startswith（会误判
  `x.test.other.invalid`）。

## 7. 分页四形态（识别 ≠ 可执行）

`detect_paginator` 的原则：返回**可直接执行的方案**，不是"有分页"这种废话。

| 形态 | 返回 | 可执行动作 |
|---|---|---|
| `url_param` | `{param, template, values_seen, max_page}` | 模板替换 `{page}` 直接 GET，最省 |
| `rel_next` | `{selector, next_url, is_link_tag}` | 跟链爬；注意 `<link rel=next>` 不可点，要区分 |
| `js_click` | `{selector, text, candidates}` | 必须 C3/C4 点它 |
| `infinite_scroll` | `{hint, strategy}` | 必须 C3 + 滚动策略 |

同时抽 `total_hint`（"共 256 条"）与 `max_page`（"1/20 页"），用来预估总量、
设翻页上限防死循环。**已访问 URL 集合**是防死循环的最后防线（服务端翻页参数
写错时会一直返回同一页）。

## 8. 选择器稳定性阶梯（自动化脚本的寿命取决于此)

从稳到脆，能用上面的绝不用下面的（`suggest_selectors` 打分）：

```
#id / [data-testid]        98/96   改版也不动
[aria-label] / role        86      无障碍属性，较稳
精确文本（get_by_text）     80      文案改了才坏
稳定 class                 58      .data-table .pager 这类语义 class
nth-of-type 结构路径        34      加一列/一行就坏
xpath                      12      最脆，最后手段
```

**hash 类名识别**（`_is_fragile_class`）：`css-1x2y3z` / `jsx-123456` /
`sc-bdVaJa` 这类构建产物 class **每次构建都变**，绝不可写进脚本。判定法：
已知前缀（css-/jsx-/sc-/x-…）+ hex 串 + 长数字串 + 按 `[-_\s]` 分段后
无可读英文单词 → 脆弱。**注意别误伤** `btn-primary` / `text-center` /
`col-md-6`（分段后都是可读单词，是稳定的）——这个误判实测踩过并修复。

即使最终用了稳定 class，若元素同时挂着 hash class，也要报告 `class_hash`
诊断项提醒用户"这个站的样式是构建产物，别依赖 class"。

## 9. 框架指纹与"数据岛"：渲染前先找捷径

**病**：见到 SPA 就开浏览器，贵且慢。

**治**（`detect_framework`）：
- 指纹规则表识别 next/nuxt/vue/react/angular/jquery/layui/element-ui 等。
- **数据岛**（`_ISLAND_PATTERNS`）：`<script id="__NEXT_DATA__" type="application/json">`、
  `window.__INITIAL_STATE__=`、`var rows=[...]` 内联数组——这些是**服务端注入的
  完整数据 JSON**，正则直取即可，**跳过整个浏览器渲染**（C2 变体，成本骤降）。
- 核心判据是**可见文本量**：< 300 字符 + ≥2 个外链脚本 → SPA 空壳，必须 C3。
  框架指纹只决定"倾向"，文本量定夺——Next.js 既可能 SSR 也可能纯客户端。
- **但空壳启发式会被数据表一票否决**：页面已有 score≥0.30 且 ≥2 行的数据表时，
  表格本身就是"数据已渲染"的最硬证据（比字符数可靠），不判空壳——短小精悍的
  列表页（表格占了大部分内容、总文本 <300 字符）实测被误判过，已在
  `probe_html` 与 `recommend_channel` 双层修复。

## 10. HTTP 层侦察要点（probe_http）

- **重定向链要看全**：`allow_redirects=True` 后检查 `resp.history`——
  302 到 `/login` 或 `/sso` 是"需要登录"的最强信号，比页面内容判断可靠。
- **登录页特征**三件套：URL 含 login/signin/sso/auth、页面有
  `input[type=password]`、标题/正文含登录关键词。
- **robots.txt** 由 `probe_site.py` 先用独立会话读取，不携带业务 Cookie。先查 web-use 组，其次查通配组，按最长规则匹配，等长时 Allow 优先。支持根路径、星号和末尾 `$`。检查目标及 HTTP 同源重定向。
- **暂停与恢复** 正常缺失（404、410）或 204 可继续。命中限制或 robots 返回重定向、拒绝、服务器错误等不确定状态时，侦察返回 `blocked=true`、退出码 3，停止浏览器侦察和通道推荐。仅当用户明确授权该站点受限路径后，才可加 `--robots-authorized` 重试。网络失败应先排查连接。跨源拦截不受该标志影响。
- **范围** 上述预检在侦察入口执行。独立生成的项目、浏览器子资源、点击及配方回放不自动继承规则。新增目标或变更路径前重新侦察并核对授权。
- **HTTP 来源** 会话只允许目标协议、主机及有效端口。跨源分页、重定向或下载会停止，需向用户核实新目标并建立独立会话。浏览器显式分页链接也校验来源，Cookie 按最初目标注入，浏览器自身的 Cookie 作用域遵循浏览器规则。
- **sitemap.xml**：存在时记录，可能是比翻页更优雅的全量入口。
- 侦察请求**绝不抛异常**：网络错误、SSL 错误、超时全部返回结构化
  `{"error": ...}`——侦察失败本身就是情报。

## 11. iframe：数据不在主文档里

页面含 iframe 时，主文档选择器永远找不到数据。`probe_html` 抽出全部
iframe 的 `src`（补全绝对地址）与选择器，并写进 warnings。处理：
- 静态 iframe → 先检查来源。仅在授权范围内读取，跨来源使用另行批准的独立会话。
- 动态 iframe → C3 里用 `page.frame_locator(...)` 或遍历 `page.frames`。

## 12. 表单侦察（C4 交互的输入）

`_probe_forms` 抽取：action（补全绝对地址）、method、全部字段
（name/type/placeholder/required，hidden 单独标记）、是否登录表单
（有 password 字段）、提交按钮选择器。报告隐藏 CSRF 等敏感字段值。登录过程交给用户，禁止从报告中恢复或复制凭证。

---

## 附：写新解析逻辑的自检清单

- [ ] 编码走三源仲裁了吗？冲突有报告吗？GBK 归一了吗？
- [ ] 表格展开 colspan/rowspan 了吗？多级表头合并了吗？
- [ ] 取元素文本时处理 tail 了吗？
- [ ] Markdown 拼接是 `"".join` 吗？行内元素没被拆行吗？
- [ ] 选择器用了 hash class 吗？（用了 = 定时炸弹）
- [ ] 分页有防死循环（已访问集合 + max_page）吗？
- [ ] 懒加载链接查了 data-* 属性吗？
- [ ] iframe 里的数据考虑了吗？
- [ ] 侦察函数会把异常吞成结构化结果吗？（侦察不许崩）
