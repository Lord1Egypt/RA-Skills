# -*- coding: utf-8 -*-
"""docx_layer — docx 读写层（v5.58.0 重构三期·拆分二期）。

职责单一：docx 文本抽取（_extract_docx，域代码/修订剥除+乱码守卫）、
最小 OOXML 重建（write_docx 重建模式）、布局保全回写（_docx_rewrite_preserving，
表格/图片/样式字节级保留）。hxt_core 保留同名薄再导出——api 契约零变化。
依赖 errors.fail（错误出口），无 hxt_core 反向依赖。
"""
import html as _html
import os
import re
import shutil
import sys
import zipfile
from xml.sax.saxutils import escape

from errors import fail

def _docx_text_from_xml(xml):
    """document.xml 文本抽取（v1.3.0 口径正本，v5.51.0 抽出共享）：
    域代码/删除文本剥除 → 段落/软换行/制表转换行 → 剥标签还原实体 →
    连续空行压缩。布局保全回写用它做对齐口径校验——回写映射与抽取
    必须同源同语义。"""
    import html as _html
    xml = re.sub(r"<w:instrText\b.*?</w:instrText>", "", xml, flags=re.S)
    xml = re.sub(r"<w:delText\b.*?</w:delText>", "", xml, flags=re.S)
    xml = re.sub(r"<w:p\b", "\n<w:p ", xml)
    xml = re.sub(r"<w:br\b|<w:cr\b", "\n<w:br ", xml)
    xml = re.sub(r"<w:tab\b", "\t<w:tab ", xml)
    text = _html.unescape(re.sub(r"<[^>]+>", "", xml))
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    return text


def _extract_docx(path):
    """docx 纯文本抽取（v1.3.0，纯标准库）：zipfile 读 word/document.xml，
    段落边界转换行，剥全部 XML 标签后还原实体。PDF 无零依赖可靠抽取，
    不做假承诺——请先导出为文本。"""
    import zipfile, html as _html
    try:
        with zipfile.ZipFile(path) as z:
            # zip 炸弹守卫：max_mb 量的是压缩包，必须另查未压缩尺寸
            info = z.getinfo("word/document.xml")
            if info.file_size > 20 * 1024 * 1024:
                raise ValueError(
                    "docx 正文解压后超过 20MB——请删除嵌入媒体后另存，或拆分文档")
            xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    except KeyError as e:
        raise ValueError(
            "输入 .docx 缺少正文部件（%s）——可能只是改了扩展名，请另存为真正的 .docx" % e)
    except RuntimeError as e:
        raise ValueError(
            "输入 .docx 受密码保护——请解除密码后另存（%s）" % e)
    except zipfile.BadZipFile as e:
        raise ValueError(
            "输入 .docx 无法解析（文件损坏或实际不是 docx 格式）——"
            "请另存为 .docx，或转存为 UTF-8 纯文本（%s）" % e)
    text = _docx_text_from_xml(xml)
    # 乱码守卫与纯文本路径同款（docx 内嵌非 UTF-8 XML 的最坏失败态）
    if text.count(chr(0xFFFD)) / max(1, len(text)) > 0.02:
        raise ValueError(
            "这个 .docx 的内嵌文本疑似非 UTF-8（常见于旧版转换或第三方工具生成）——"
            "直接继续会得到乱码。处置：用 Word/WPS 打开另存为常规 .docx，"
            "或导出 UTF-8 纯文本")
    return text


# ── docx 回写（v4.4.0，纯标准库）：最小 OOXML 三部件，文本行→段落 ──
# 诚实边界：只做纯段落回写，不重建表格/图片/编号/样式——复杂格式稿件请把
# 文本产物人工合并回原文档，或直接使用 .txt 输出。与 _extract_docx（v1.3.0）
# 合起来构成 Word 工作流闭环：docx 直读 → 清理/统一 → -o 改稿.docx 回 Word。
_DOCX_CT = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '</Types>')
_DOCX_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '</Relationships>')
_DOCX_DOC_HEAD = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:body>')
_DOCX_DOC_TAIL = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr>'
                  '</w:body></w:document>')


_XML_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _docx_paragraph(line):
    from xml.sax.saxutils import escape
    # XML 1.0 只认 \t \n \r 三控制字符；\x1a 等 DOS 残留畅通到此处会产出
    # Word 拒开的损坏文件（escape 只管 & < >，不管字符合法性）——剥除
    line = _XML_ILLEGAL.sub("", line)
    if not line:
        return "<w:p/>"
    return ('<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>'
            % escape(line))


def _scan_doc_paragraphs(xml):
    """线性扫描 document.xml，按嵌套深度记录每个 <w:p>…</w:p> 块的字节跨度。

    返回 [(start, end)]（1-based 半开区间按 python 切片习惯 = xml[start:end]）。
    手写深度扫描而非正则 findall：<w:p> 可嵌套于表格单元格与文本框
    （w:txbxContent），非贪婪正则会把外层段落截断到内层闭合标签——深度计数
    一次线性扫描天然正确。<w:p/> 自闭合段落按零长度正文处理。"""
    blocks = []
    depth = 0
    start = None
    for m in re.finditer(r"<(/?)w:p(?=[\s>/])[^>]*?(/>|>)", xml):
        closing, selfclose = m.group(1) == "/", m.group(2) == "/>"
        if selfclose and not closing:
            if depth == 0:
                blocks.append((m.start(), m.end()))
            continue
        if not closing:
            if depth == 0:
                start = m.start()
            depth += 1
        else:
            depth -= 1
            if depth == 0 and start is not None:
                blocks.append((start, m.end()))
                start = None
    return blocks


def _docx_para_text(para_xml):
    """单段纯文本（与 _extract_docx 同语义）：剥域代码/删除文本，w:br/w:cr→
    换行、w:tab→制表，剥标签后还原实体。"""
    import html as _html
    s = re.sub(r"<w:instrText\b.*?</w:instrText>", "", para_xml, flags=re.S)
    s = re.sub(r"<w:delText\b.*?</w:delText>", "", s, flags=re.S)
    s = re.sub(r"<w:br\b[^>]*/?>|<w:cr\b[^>]*/?>", "\n", s)
    s = re.sub(r"<w:tab\b[^>]*/?>", "\t", s)
    return _html.unescape(re.sub(r"<[^>]+>", "", s))


def _docx_rewrite_preserving(text, src_path, path):
    """布局保全回写（v5.51.0，纯标准库字符串手术）：

    以原 .docx 为容器，逐段落把新文本行替换进对应 <w:p> 块——表格/图片/
    样式/编号等全部 zip 成员**按字节原样保留**（document.xml 只做段内手术，
    其余部件一个字节都不碰）。对齐契约=行数守恒：新文本行数必须等于原文
    抽取行数（extractor 语义：w:p→换行、段内 w:br→换行），否则抛 ValueError
    由调用方回退最小重建模式（诚实边界：结构变动稿不假承诺）。

    段内替换规则：保留 pPr（段落属性）与首个 run 的 rPr（字体），正文统一
    重写为单 run（多行用 <w:br/> 连接）；空段落映射到空行时保持空段。
    """
    import zipfile, html as _html
    from xml.sax.saxutils import escape
    with zipfile.ZipFile(src_path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    blocks = _scan_doc_paragraphs(xml)
    old_lines = []
    para_of_line = []  # 行号 → (块序号, 块内行序号)
    for bi, (s, e) in enumerate(blocks):
        plines = _docx_para_text(xml[s:e]).split("\n")
        for li, ln in enumerate(plines):
            old_lines.append(ln)
            para_of_line.append((bi, li))
    new_lines = text.split("\n")
    if new_lines and new_lines[-1] == "" and text.endswith("\n"):
        new_lines = new_lines[:-1]  # 抽取器尾换行伪影（_docx_text_from_xml 恒补 \n）
    # 对齐口径强校验：块分解必须与抽取器分解逐行一致（防压缩/边界伪影错位——
    # 一旦错位，新文本行会落进错误的段落，图片/表格内容会被误改）
    if "\n".join(old_lines).strip() != _docx_text_from_xml(xml).strip() \
            or len(new_lines) != len(old_lines):
        raise ValueError(
            "行数不守恒或与抽取口径不一致（原文 %d 行 / 新文 %d 行）——段落结构有变动，"
            "布局保全模式不适用" % (len(old_lines), len(new_lines)))
    # 按块聚合新行（同块多行=段内软换行）
    from collections import defaultdict
    new_by_block = defaultdict(list)
    for (bi, li), nl in zip(para_of_line, new_lines):
        if len(new_by_block[bi]) != li:
            raise ValueError("段落行映射错位——原文抽取与块扫描不一致")
        new_by_block[bi].append(nl)

    def _build_para(para_xml, lines):
        nl = _XML_ILLEGAL.sub("", "\n".join(lines))
        # run 开标签用 (?=[\s>/]) 界定：与 <w:rPr>/<w:rFonts> 等 w:r 前缀Tag 区分
        _RUN_RX = re.compile(r"<w:r(?=[\s>/])")
        if re.search(r"<w:(drawing|pict|object)\b", para_xml):
            # 图形承载段永不改写（图片/形状安全）：新行必须与原文同为空行，
            # 否则视为错位，整体回退
            if nl.strip():
                raise ValueError("图形承载段收到了非空新文本——对齐错位，回退")
            return para_xml
        if para_xml.endswith("/>"):
            # 自闭合空段 <w:p/>：保持空段；有新文本则展开为完整段落
            if not nl.strip():
                return para_xml
            return (para_xml[:-2] + ">" + "<w:r><w:t xml:space=\"preserve\">%s</w:t></w:r>"
                    "</w:p>" % escape(nl))
        if not nl.strip():
            # 空段：保留头部（pPr 等），清空正文 run（空行占位语义不变）
            m0 = _RUN_RX.search(para_xml)
            return para_xml[:m0.start()] + "</w:p>" if m0 else para_xml
        m_rpr = re.search(r"<w:r(?=[\s>/])[^>]*>(<w:rPr>.*?</w:rPr>)?", para_xml, re.S)
        rpr = m_rpr.group(1) or "" if m_rpr else ""
        parts = []
        for k, seg in enumerate(nl.split("\n")):
            if k:
                parts.append("<w:br/>")
            parts.append('<w:t xml:space="preserve">%s</w:t>' % escape(seg))
        run = "<w:r>%s%s</w:r>" % (rpr, "".join(parts))
        m0 = _RUN_RX.search(para_xml)
        if m0:
            # 保留段头（w:p 开标签+pPr+书签等），首个 run 起全部替换
            return para_xml[:m0.start()] + run + "</w:p>"
        return para_xml[:-6] + run + "</w:p>" if para_xml.endswith("</w:p>") else para_xml + run

    out = []
    last = 0
    for bi, (s, e) in enumerate(blocks):
        out.append(xml[last:s])
        out.append(_build_para(xml[s:e], new_by_block.get(bi, [""])))
        last = e
    out.append(xml[last:])
    new_xml = "".join(out)

    # 容器复用：除 document.xml 外全部成员按原压缩形态复制
    import shutil
    tmp = path + ".tmp_docx"
    with zipfile.ZipFile(src_path) as zin, \
         zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                data = new_xml.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, path)
    return path


def write_docx(text, path, src_path=None):
    """把纯文本写回 .docx（v4.4.0 最小 OOXML；v5.51.0 布局保全模式）。

    src_path 提供原 .docx 且**行数守恒**时走布局保全回写（表格/图片/样式
    字节级保留）；行数不守恒（段落结构变动）自动回退最小重建并打印说明——
    诚实边界：重建模式不保留表格图片，复杂格式稿件请人工合并或用 .txt。
    输出与输入同一文件时拒绝（docx 原地覆写=不可逆销毁原排版）。"""
    if not text or not text.strip():
        fail("输出内容为空——不生成空 .docx",
             hint="确认输入文件有正文；或改用 .txt 输出")
    if src_path and os.path.abspath(path) == os.path.abspath(src_path):
        fail("输出路径与输入文件相同（%s）——回写会不可逆覆盖原稿"
             % path,
             hint="换一个输出文件名；保留原稿才能按边界说明人工合并复杂格式")
    if src_path and src_path.lower().endswith(".docx") and os.path.exists(src_path):
        import zipfile as _zf
        try:
            _docx_rewrite_preserving(text, src_path, path)
            print("[docx] 布局保全回写完成（表格/图片/样式按原文档保留；行数守恒对齐）",
                  file=sys.stderr)
            return path
        except ValueError as e:
            print("[docx] %s——回退最小重建模式（表格/图片不保留，复杂格式请人工合并）"
                  % e, file=sys.stderr)
        except (_zf.BadZipFile, KeyError, RuntimeError, OSError) as e:
            print("[docx] 原文档无法作容器（%s）——回退最小重建模式" % e, file=sys.stderr)
    import zipfile
    body = (_DOCX_DOC_HEAD
            + "".join(_docx_paragraph(ln) for ln in text.splitlines())
            + _DOCX_DOC_TAIL)
    if len(body) > 18 * 1024 * 1024:
        print("[提示] .docx 正文解压后约 %dMB，超过读取端 20MB 守卫的余量——"
              "该产物可能无法用本工具回读；大稿件建议改用 .txt 输出"
              % (len(body) // (1024 * 1024)), file=sys.stderr)
    import zipfile
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _DOCX_CT)
        z.writestr("_rels/.rels", _DOCX_RELS)
        z.writestr("word/document.xml", body)
    return path


