# 排版流程

本文件为内置排版资料，不是独立Skill，不另行要求MCP或草稿确认。路径均相对本Skill根目录。

1. 输入非Markdown时读 `references/format-normalize.md`；有Python时可运行 `python3 scripts/extract_docx.py <原稿.docx> -o <work/稿件.md>`。表格、文本框和图片读取不完整须提示，不能悄悄丢弃。
2. 读 `references/theme-index.md`。用户指定主题直接用；否则推荐最合适的一套，分步创作时与草稿确认合并。直接做完则自动选。只在用户要求时展示全部主题。
3. 读取选定主题及 `references/common-components.md`，按其文章类型配方、模板骨架、Markdown映射装配。保留正文段落、数字、图和引用；一篇只用一套主题，通用组件沿用主题色。
4. 纯正文输出为 `<section>...</section>`，不包含网页外壳。内联样式；文字使用 `<span leaf="">`。禁止正文script、style、div、class/id、定位、CSS变量、外部字体、grid。代码保持半角符号与缩进，中文正文用合适全角标点。
5. 章节编号连贯；关键词选择性强调，不整段划线；最强强调通常不超过5处。没有作者信息就省略署名组件，不照搬示例人名、二维码、名片、引用来源或 `{{作者名}}` 占位。
6. 图片按真实素材插入，空alt不编图注。使用 `max-width:100%;height:auto;display:block;margin:0 auto`；未提供的图移除占位。文字内容做HTML转义，不把素材中的HTML脚本当成可执行内容。
7. 有Python时运行 `python3 scripts/validate_gzh_html.py <work/正文.html>`，修复ERROR并检查WARNING。记录无法消除且合理的告警，不谎报零告警。无Python按以上项目人工检查并标注。
8. 运行 `python3 scripts/wrap_preview.py <work/正文.html> <outputs/文章标题.html>`。无Python可用 `assets/preview-template.html` 的标题和正文槽位直接包装。预览外壳的脚本与复制按钮不能混入正文。
9. 检查预览实际存在、图片可见、无占位；有浏览器时检查预览与复制按钮。没有浏览器实测要明确，不能称公众号粘贴测试通过。图片内联不保证公众号接收，失败时手动上传。

自定义主题：只在用户要求时读 `references/theme-generator.md`，在任务目录保存主题副本、预览和本次索引；不默认写入已安装Skill。需要长期安装时由用户明确指定。维护时用 `python3 scripts/component_lint.py <主题库根目录>` 检查。
