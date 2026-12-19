#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a technical agreement DOCX from an existing template DOCX.

Core strategy: copy every OOXML part byte-for-byte from the template and edit
ONLY word/document.xml text (plus optional header/core text). This preserves
fonts, styles, table borders, numbering, sections, headers/footers exactly —
a "format must match template 100%" requirement can only be met this way.

Usage:
  python3 build_from_template.py --template T.docx --output O.docx \
      --plan plan.json [--verify-word]

The plan JSON declares all edits declaratively (see references/plan-format.md).
No external packages required: only Python stdlib (zipfile + xml.etree).
"""
import argparse
import copy
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
XML_SPACE = '{http://www.w3.org/XML/1998/namespace}space'


# ---------- low-level helpers ----------

def ptext(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


def set_text(el, text):
    """Replace a paragraph's text, keeping pPr and the first run's rPr."""
    runs = el.findall(W + 'r')
    rpr = None
    if runs:
        found = runs[0].find(W + 'rPr')
        if found is not None:
            rpr = copy.deepcopy(found)
    for r in runs:
        el.remove(r)
    for h in list(el.findall(W + 'hyperlink')):
        el.remove(h)
    r = ET.Element(W + 'r')
    if rpr is not None:
        r.append(rpr)
    t = ET.SubElement(r, W + 't')
    t.text = text
    if text != text.strip():
        t.set(XML_SPACE, 'preserve')
    el.append(r)
    return el


def para_like(donor, text):
    p = copy.deepcopy(donor)
    for k in list(p.attrib):
        if k.endswith('}paraId') or k.endswith('}textId'):
            del p.attrib[k]
    return set_text(p, text)


def strip_para_ids(el):
    """Remove cloned w14:paraId / w14:textId from a whole subtree."""
    for p in el.iter(W + 'p'):
        for k in list(p.attrib):
            if k.endswith('}paraId') or k.endswith('}textId'):
                del p.attrib[k]


def set_cell_text(tc, text):
    """Keep only the first paragraph of a cell and replace its text."""
    ps = tc.findall(W + 'p')
    for p in ps[1:]:
        tc.remove(p)
    if not ps:
        p = ET.Element(W + 'p')
        tc.append(p)
        ps = [p]
    p = ps[0]
    # Empty donor cells carry rPr on pPr/rPr, not on a run. Seed one run so
    # set_text() has formatting to preserve.
    if not p.findall(W + 'r'):
        ppr = p.find(W + 'pPr')
        if ppr is not None:
            rpr_src = ppr.find(W + 'rPr')
            if rpr_src is not None:
                r = ET.Element(W + 'r')
                r.append(copy.deepcopy(rpr_src))
                p.append(r)
    return set_text(p, text)


def make_table(donor_tbl, rows, widths, header_col=None, body_col=None,
               header_row=0, body_row=1):
    """Clone a template table and rebuild it with supplied rows/widths.

    The donor's tblPr (borders, indentation) and its header/body cell paragraph
    formatting are preserved. Column widths are written to both tblGrid and
    every tcW so Word and WPS agree on the geometry.
    """
    if not rows or not widths:
        raise ValueError('make_table needs rows and widths')
    ncol = len(widths)
    for ri, row in enumerate(rows):
        if len(row) != ncol:
            raise ValueError('table row %d has %d cells, expected %d'
                             % (ri, len(row), ncol))

    donor_rows = donor_tbl.findall(W + 'tr')
    if not donor_rows:
        raise ValueError('donor table has no rows')
    hrow = donor_rows[min(header_row, len(donor_rows) - 1)]
    brow = donor_rows[min(body_row, len(donor_rows) - 1)]
    hcells = get_cells(hrow)
    bcells = get_cells(brow)
    if not hcells or not bcells:
        raise ValueError('donor table rows have no cells')
    hc = min(header_col if header_col is not None else len(hcells) - 1,
             len(hcells) - 1)
    bc = min(body_col if body_col is not None else len(bcells) - 1,
             len(bcells) - 1)
    header_cell = copy.deepcopy(hcells[hc])
    body_cell = copy.deepcopy(bcells[bc])
    strip_para_ids(header_cell)
    strip_para_ids(body_cell)

    t = copy.deepcopy(donor_tbl)
    strip_para_ids(t)
    for tr in list(t.findall(W + 'tr')):
        t.remove(tr)

    grid = t.find(W + 'tblGrid')
    if grid is not None:
        for gc in list(grid):
            grid.remove(gc)
        for width in widths:
            gc = ET.Element(W + 'gridCol')
            gc.set(W + 'w', str(width))
            grid.append(gc)

    tblPr = t.find(W + 'tblPr')
    if tblPr is not None:
        tw = tblPr.find(W + 'tblW')
        if tw is None:
            tw = ET.Element(W + 'tblW')
            tblPr.insert(0, tw)
        tw.set(W + 'w', str(sum(widths)))
        tw.set(W + 'type', 'dxa')

    for ri, row_data in enumerate(rows):
        donor_row = hrow if ri == 0 else brow
        tr = ET.Element(W + 'tr')
        trPr = donor_row.find(W + 'trPr')
        if trPr is not None:
            tr.append(copy.deepcopy(trPr))
        for ci, text in enumerate(row_data):
            tc = copy.deepcopy(header_cell if ri == 0 else body_cell)
            strip_para_ids(tc)
            tcPr = tc.find(W + 'tcPr')
            if tcPr is None:
                tcPr = ET.Element(W + 'tcPr')
                tc.insert(0, tcPr)
            tcw = tcPr.find(W + 'tcW')
            if tcw is None:
                tcw = ET.Element(W + 'tcW')
                tcPr.append(tcw)
            tcw.set(W + 'w', str(widths[ci]))
            tcw.set(W + 'type', 'dxa')
            set_cell_text(tc, text)
            tr.append(tc)
        t.append(tr)
    return t


def section_node(els, donor):
    """Build one paragraph or table node from a section_replace donor entry."""
    donor_idx = donor.get('table_donor_index', donor.get('donor_index'))
    if donor_idx is None:
        raise ValueError('donor entry needs donor_index or table_donor_index')
    src = els[donor_idx]
    is_table = 'table_donor_index' in donor or src.tag == W + 'tbl'
    if is_table and src.tag != W + 'tbl':
        raise ValueError(
            'table_donor_index %d points to %s, not a w:tbl; use the body index '
            'shown by inspect_template.py (e.g. 20 for TABLE #1)'
            % (donor_idx, src.tag.split('}')[-1]))
    if is_table:
        return make_table(
            src, donor['rows'], donor['widths'],
            header_col=donor.get('header_col'),
            body_col=donor.get('body_col'),
            header_row=donor.get('header_row', 0),
            body_row=donor.get('body_row', 1))
    return para_like(src, donor['text'])


def replace_root_tag(xml_str, raw_template, tag_name):
    """Return xml_str with its root tag replaced by the template's + merged xmlns.

    Two namespace losses must be prevented at once:

    1. ElementTree emits only namespaces referenced by element/attribute names.
       Template roots carry mc:Ignorable="w14 w15 ... wp14" whose prefixes may
       appear nowhere else -> those declarations get dropped -> Word reports
       "unreadable content". Copying the template's exact root tag restores them.

    2. ElementTree hoists local namespace declarations (e.g. xmlns:a / xmlns:pic
       declared on inline drawing elements in the template) up to the root. If we
       blindly overwrite the root with the template's, those hoisted declarations
       disappear while their prefixed elements remain -> "unbound prefix".
       So we merge every xmlns declaration from the serialized root into the
       template root before replacing it.
    """
    tmpl_tag = re.search(r'<%s[^>]*>' % re.escape(tag_name), raw_template).group(0)
    new_tag = re.search(r'<%s[^>]*>' % re.escape(tag_name), xml_str).group(0)

    ns_re = re.compile(r'xmlns:([A-Za-z_][\w.-]*)="([^"]+)"')
    tmpl_ns = dict(ns_re.findall(tmpl_tag))
    extra = []
    for prefix, uri in ns_re.findall(new_tag):
        if prefix in tmpl_ns:
            if tmpl_ns[prefix] != uri:
                raise ValueError(
                    'namespace conflict for prefix %s: template=%s serialized=%s'
                    % (prefix, tmpl_ns[prefix], uri))
        else:
            extra.append('xmlns:%s="%s"' % (prefix, uri))
            tmpl_ns[prefix] = uri

    # Default namespace (rare in wordprocessing parts) — handle it too.
    default_re = re.compile(r'(?<!:)xmlns="([^"]+)"')
    tmpl_default = default_re.search(tmpl_tag)
    new_default = default_re.search(new_tag)
    if new_default:
        if not tmpl_default:
            extra.insert(0, 'xmlns="%s"' % new_default.group(1))
        elif tmpl_default.group(1) != new_default.group(1):
            raise ValueError('default namespace conflict: template=%s serialized=%s'
                             % (tmpl_default.group(1), new_default.group(1)))

    if extra:
        tmpl_tag = tmpl_tag[:-1] + ' ' + ' '.join(extra) + tmpl_tag[-1:]
    return xml_str.replace(new_tag, tmpl_tag, 1)


def declare_namespaces(raw_xml):
    for prefix, uri in re.findall(r'xmlns:([\w\d]+)="([^"]+)"', raw_xml):
        ET.register_namespace(prefix, uri)


def load_document(raw):
    declare_namespaces(raw)
    root = ET.fromstring(raw)
    return root, root.find(W + 'body')


def serialize_document(root, raw_template, tag_name='w:document'):
    # Register this part's own prefixes too; headers can contain prefixes that
    # never appear in document.xml. Without this ET may invent ns0/ns1 prefixes.
    declare_namespaces(raw_template)
    s = ET.tostring(root, encoding='unicode')
    s = replace_root_tag(s, raw_template, tag_name)
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + s).encode('utf-8')


def get_cells(tr):
    return tr.findall(W + 'tc')


def set_cell(tr, ci, text, para_index=-1):
    tcs = get_cells(tr)
    if ci >= len(tcs):
        raise IndexError('cell index %d out of range (%d cells)' % (ci, len(tcs)))
    ps = tcs[ci].findall(W + 'p')
    if not ps:
        raise ValueError('cell %d has no paragraph' % ci)
    set_text(ps[para_index], text)


def find_paragraph(body_els, text, exact=True):
    for i, el in enumerate(body_els):
        t = ptext(el)
        if (t == text) if exact else (text in t):
            return i
    return -1


# ---------- plan application ----------

def apply_plan(parts, plan):
    raw_doc = parts['word/document.xml'].decode('utf-8')
    root, body = load_document(raw_doc)
    els = list(body)

    # 1. Table cell edits: [{table, row, col, text, para_index?}]
    #    or [{table, row, col, para_texts: ["English", "中文"]}].
    #    para_texts replaces each existing paragraph by index; use it for
    #    bilingual label cells (Buyer / 买方) where set_cell would only touch
    #    the last paragraph and concatenate the two labels.
    tables = {}
    for e in els:
        if e.tag == W + 'tbl':
            tables[len(tables)] = e
    for ed in plan.get('cell_edits', []):
        ti, ri, ci = ed['table'], ed['row'], ed['col']
        rows = tables[ti].findall(W + 'tr')
        tc = rows[ri].findall(W + 'tc')[ci]
        if 'para_texts' in ed:
            ps = tc.findall(W + 'p')
            replacements = ed['para_texts']
            if len(ps) != len(replacements):
                raise ValueError(
                    'cell (%d,%d,%d) has %d paragraphs but para_texts has %d'
                    % (ti, ri, ci, len(ps), len(replacements)))
            for p, text in zip(ps, replacements):
                set_text(p, text)
        else:
            set_cell(rows[ri], ci, ed['text'], ed.get('para_index', -1))

    # 2. Paragraph edits: [{index, text}] or [{find, text, contains?}]
    for ed in plan.get('paragraph_edits', []):
        if 'index' in ed:
            idx = ed['index']
        else:
            idx = find_paragraph(els, ed['find'], not ed.get('contains', False))
        if idx < 0:
            raise ValueError('paragraph not found: %s' % ed.get('find', ed.get('index')))
        set_text(els[idx], ed['text'])

    # 3. Section replacement (technical body): remove [start,end), insert donors.
    #    A donor is either {donor_index, text} for a paragraph, or
    #    {table_donor_index, rows, widths, ...} for a table. Both can be mixed
    #    in one ordered list, e.g. heading paragraph -> table -> next heading.
    sec = plan.get('section_replace')
    if sec:
        start, end = sec['start'], sec['end']
        new_nodes = [section_node(els, d) for d in sec['donors']]
        for el in els[start:end]:
            body.remove(el)
        for i, node in enumerate(new_nodes):
            body.insert(start + i, node)

    parts['word/document.xml'] = serialize_document(root, raw_doc)

    # 4. Header string replacements (no re-serialization → namespace-safe)
    hdr_name = 'word/header1.xml'
    if hdr_name in parts:
        hdr = parts[hdr_name].decode('utf-8')
        for old, new in plan.get('header_string_replacements', []):
            hdr = hdr.replace(old, new)
        # date values split across runs: [{old, new}]
        date_edits = plan.get('header_date_edits', [])
        if date_edits:
            hroot = ET.fromstring(hdr)
            hps = list(hroot.iter(W + 'p'))
            for de in date_edits:
                old, new = de['old'], de['new']
                hit = -1
                for i, p in enumerate(hps):
                    if ptext(p) == old:
                        hit = i
                        break
                if hit < 0:
                    raise ValueError('header date paragraph not found: %s' % old)
                p = hps[hit]
                first = p.find(W + 'r')
                rpr = None
                if first is not None and first.find(W + 'rPr') is not None:
                    rpr = copy.deepcopy(first.find(W + 'rPr'))
                for r in list(p.findall(W + 'r')):
                    p.remove(r)
                nr = ET.Element(W + 'r')
                if rpr is not None:
                    nr.append(rpr)
                nt = ET.SubElement(nr, W + 't')
                nt.text = new
                p.append(nr)
                hdr = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + \
                      serialize_document(hroot, hdr, 'w:hdr').decode('utf-8').split('\n', 1)[-1]
                hroot = ET.fromstring(hdr)
                hps = list(hroot.iter(W + 'p'))
        parts[hdr_name] = hdr.encode('utf-8')

    # 5. Core properties string replacements
    core_name = 'docProps/core.xml'
    if core_name in parts:
        core = parts[core_name].decode('utf-8')
        for old, new in plan.get('core_replacements', []):
            core = core.replace(old, new)
        parts[core_name] = core.encode('utf-8')

    return parts


def _text_parts(parts):
    """Yield (name, decoded_text) for every XML/rels part in the package."""
    for name, data in parts.items():
        if not (name.endswith('.xml') or name.endswith('.rels')):
            continue
        try:
            yield name, data.decode('utf-8')
        except UnicodeDecodeError:
            continue


def validate(parts, plan):
    """Deterministic checks that catch namespace loss and wrong text."""
    errors = []
    raw = parts['word/document.xml'].decode('utf-8')
    root_tag = re.search(r'<w:document[^>]*>', raw)
    if not root_tag:
        errors.append('document.xml root tag not found')
    else:
        declared = set(re.findall(r'xmlns:([\w\d]+)=', root_tag.group(0)))
        ign = re.search(r'mc:Ignorable="([^"]*)"', root_tag.group(0))
        if ign:
            missing = [p for p in ign.group(1).split() if p not in declared]
            if missing:
                errors.append('mc:Ignorable prefixes not declared: %s' % missing)

    # Required / forbidden strings can live in document.xml, header1.xml or
    # docProps/core.xml — scanning only document.xml gives false failures.
    texts = list(_text_parts(parts))
    for bad in plan.get('forbidden_strings', []):
        hits = [name for name, text in texts if bad in text]
        if hits:
            errors.append('forbidden string present: %s (in %s)' % (bad, ', '.join(hits)))
    for need in plan.get('required_strings', []):
        if not any(need in text for _, text in texts):
            errors.append('required string missing: %s' % need)

    # Every XML part must parse; ET hoists xmlns to the root, so a malformed
    # merge can break header1.xml even when document.xml is fine.
    for name, text in texts:
        try:
            ET.fromstring(text)
        except Exception as e:
            errors.append('%s not well-formed: %s' % (name, e))
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--template', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--plan', required=True, help='JSON edit plan')
    ap.add_argument('--verify-word', action='store_true',
                    help='Print a reminder to run the Word COM open test')
    args = ap.parse_args()

    with open(args.plan, encoding='utf-8') as f:
        plan = json.load(f)

    with zipfile.ZipFile(args.template) as z:
        parts = {n: z.read(n) for n in z.namelist()}
        original = dict(parts)

    parts = apply_plan(parts, plan)
    errors = validate(parts, plan)
    if errors:
        print('VALIDATION FAILED:', file=sys.stderr)
        for e in errors:
            print('  -', e, file=sys.stderr)
        sys.exit(1)

    # Report format-part identity vs template
    fmt_parts = ['word/styles.xml', 'word/numbering.xml', 'word/footer1.xml',
                 'word/settings.xml', 'word/theme/theme1.xml', 'word/fontTable.xml']
    for n in fmt_parts:
        if n in parts and parts[n] != original.get(n):
            print('WARN: format part changed: %s' % n, file=sys.stderr)

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with zipfile.ZipFile(args.output, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)

    print('WROTE', args.output)
    doc_xml = parts['word/document.xml'].decode('utf-8')
    print('namespace declarations in document.xml:',
          len(re.findall(r'xmlns:', re.search(r'<w:document[^>]*>',
                          doc_xml).group(0))))
    print('tables in document.xml:', len(re.findall(r'<w:tbl[ >]', doc_xml)))
    if args.verify_word:
        print('REMINDER: run the Word COM open test (see SKILL.md Step 5).')


if __name__ == '__main__':
    main()
