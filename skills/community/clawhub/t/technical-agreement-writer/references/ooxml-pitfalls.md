# OOXML 模板改写：必踩坑与规避

## 1. 格式必须完全一致 → 只能改模板，不能重新生成
用户说"格式跟参考模板完全保持一致"时，不要走 HTML→DOCX 重新排版（封面、页眉、表格样式都会变）。
正确做法：复制模板 DOCX 的全部 OOXML 部件，只改 `word/document.xml` 的文字。

## 2. ElementTree 会丢/挪命名空间 → Word 报"无法读取的内容"或 XML unbound prefix
- 现象 A：Word 打开弹"发现无法读取的内容，是否恢复"。
  根因：模板根元素有 `mc:Ignorable="w14 w15 w16se w16cid w16 w16cex w16sdtdh wp14"`，
  这些前缀只在 mc:Ignorable 里出现。ET 序列化只保留被元素/属性名引用的命名空间
  （32 个 → 4 个），声明被丢弃，Word 严格校验判定损坏。
- 现象 B：ET 报 `unbound prefix`，例如 `line 2, column 84883`。
  根因更隐蔽：模板把 `xmlns:a` / `xmlns:pic` 声明在图片元素局部；ET 序列化时会把它们
  **提升到根标签**。若此时用模板根标签整体覆盖，就会丢掉 `a`/`pic`，而元素还在。
- 正确规避：**以模板根标签为底，再补回 ET 序列化的根标签里多出来的 xmlns**，
  不能简单 replace：
  ```python
  tmpl_tag = re.search(r'<w:document[^>]*>', raw_template).group(0)
  new_tag  = re.search(r'<w:document[^>]*>', serialized).group(0)
  for prefix, uri in re.findall(r'xmlns:([\w.-]+)="([^"]+)"', new_tag):
      if prefix not in dict(re.findall(r'xmlns:([\w.-]+)="([^"]+)"', tmpl_tag)):
          tmpl_tag = tmpl_tag[:-1] + ' xmlns:%s="%s">' % (prefix, uri)
  serialized = serialized.replace(new_tag, tmpl_tag, 1)
  ```
  页眉同理，标签名是 `w:hdr`。脚本 `build_from_template.py` 已封装为 `replace_root_tag()`。
- 校验：`mc:Ignorable` 中每个前缀都必须已声明；所有 XML 部件都要能被 ET 解析。
  冒烟测试经验值：模板根 32 个声明，补回后 35 个（多出 `a`、`pic` 等）。

## 3. 文本被拆成多个 run
一个可见字符串常跨多个 `<w:t>`（日期 `2020-01-01` 拆成 `20|2|0|-|01|-|01`）。
- 不要用裸字符串 replace 找日期。
- 用 ET 找到整段，保留首个 run 的 `rPr`，删除所有 run，重建单个 run + `w:t`。
- 普通署名（如 `>张三<`）若恰好在单个 run 内，字符串替换最快且零风险。

## 4. 克隆段落必须去掉 paraId / textId
`w14:paraId` / `w14:textId` 重复会导致 Word 报错。克隆模板段落作样式供体后：
```python
for k in list(p.attrib):
    if k.endswith('}paraId') or k.endswith('}textId'):
        del p.attrib[k]
```
`w14:textId="77777777"` 大量重复是模板自带默认值（同一值 200+ 次），不是损坏原因，无需处理。

## 5. 空表格单元格的文字在最后一个段落
`set_cell` 默认改 `ps[-1]`。若单元格含多个段落（如 `Name:` / 空 / 空格串），
要遍历找到含目标关键字的段落再改，否则改到空格段落。

## 6. 区分"填写栏位"与"条款措辞"
用户说"卖方/乙方不填写"指填写栏位（Seller、签署页 Party B 签名位）留空。
正文里"卖方负责送货""卖方应提供…"是协议义务主体的角色措辞，必须保留，
否则条款失去责任方。拿不准时按"保留措辞、清空栏位"处理，并在交付时说明。
例外：用户明确要求「甲方口吻/约束乙方」时，角色措辞和立场都要改写，见 `party-a-voice.md`。

## 7. "整机型号不出现"要连部件近似型号一起查
用户要求去掉整机型号（如 `MODEL-XXXX-GJ`）时，扫描正则 `[A-Z]+-[\w-]+`，
配置表里外形近似的部件型号（`MODEL-XXXX`）也一并改掉，避免误认。

## 8. 编辑器缓存导致"改了没生效"
脚本覆盖磁盘文件后，预览面板可能仍显示旧内容。
排查顺序：① 全局扫描所有 OOXML 部件确认文件本身正确；
② `get_pool_status` 查同路径旧实例 → `close_file` 关掉 → 再 present_files 重载。
不要盲目重复改内容。

## 9. 验证三连（缺一不可）
1. 结构校验：`mc:Ignorable` 前缀全部已声明；ET 可解析；禁/必填字符串扫描。
2. 格式部件哈希：styles/numbering/header(未改时)/footer/settings/theme/fontTable 与模板一致。
3. Word 引擎实测：`Documents.Open(path, False, True, False)` 成功；
   读 `Sections(1).Headers(1).Range.Text` 验证页眉。
   PowerShell COM 脚本在本环境 cleanup 阶段可能被安全策略拦截，
   但 OPEN_OK 输出已足够判断，不必重试。

## 10. 双语标签单元格：set_cell 会把两段拼成一段
封面买方/卖方标签单元格常含两段（英文 `Buyer` + 中文 `买方`）。
`set_cell` 默认只改最后一段，若按整个标签替换会拼出 `BuyerParty A 甲方`。
用 `cell_edits` 的 `para_texts` 按段落索引分别替换：
```json
{"table": 0, "row": 2, "col": 0, "para_texts": ["Party A", "甲方"]}
```
脚本会先校验段落数与 `para_texts` 长度一致，不一致直接报错，避免静默错位。

## 11. 模板下标 ≠ 生成后下标
改写脚本按**模板** body 下标取 `els[...]`，但检查生成结果时看到的是替换后的下标。
本模板实测：双方签署表在模板是 154，生成后是 144。用生成后的 144 去取模板
`els[144]` 会取错表，改写静默失效。**定位一律用 `inspect_template.py <模板.docx>`。**

## 12. 把段落列表改成表格：克隆供体表，不要从零造表
用户说"技术参数/配置清单改为表格形式"时，不要自己拼 `w:tbl`——字体、边框、
单元格边距都会和模板不一致。正确做法见 `build_from_template.py` 的 `make_table()`：

- **选供体表**：用 `inspect_template.py` 找到模板里边框/字号合适的表（本模板用修订记录表
  `TABLE #1`：单线边框、Arial 10pt、表头加粗居中）。`table_donor_index` 要填 **body 下标 20**，
  不是表格序号 1——`cell_edits.table` 才用 `TABLE #n` 序号，两套编号别混。
- **样式来源列**：供体表第 3 列（描述列）的表头单元格是加粗+居中，正文单元格是普通左对齐，
  所以 `header_col=3, body_col=3`。用第 0 列可能拿到空单元格或特殊对齐。
- **空单元格的 rPr 在 `pPr/rPr` 上**，不在 run 上。直接 `set_text` 会丢字号；
  `set_cell_text()` 会先补一个带 rPr 的 run 再替换文字。
- **供体单元格可能有多段**（如英文标题 + 中文标题）。只保留第一段，否则表头变两行。
- **列宽要同时写 `tblGrid/gridCol` 和每个 `tcW`**，并把 `tblW` 改为固定值；
  只写一处时 Word 和 WPS 会算出不同列宽。本模板正文可用宽度约 9746 twips。
- **克隆后清 `w14:paraId` / `w14:textId`**，否则大量表格单元格携带重复 ID。
- **配置清单不要用正则切字段**：像 `04 双液动态阀10:1，10:1，1套，自主设计，出料混合`
  这种名称里带比例的行会被正则切错。源数据已知时，在 plan 里直接写解析好的二维数组最稳。
- 验证：表格数量、每张表的 rows×cols、Word COM 打开后 `doc.Tables.Count`。
