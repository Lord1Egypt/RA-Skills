"""Render authored low-relief states, without simulating wood or tool forces.

Geometry stays in the authored 120 x 160 mm coordinate system. State stages
may span any number of steps; material depth comes from each authored state.
"""
from html import escape
import json
import math
from pathlib import Path
import sys


def _number(value):
    return f'{value:g}'


def _phase(data, stage):
    maximum = max(s['stage'] for s in data['states'])
    return 8 * stage / maximum if maximum else 0



def _operation_progress(data, stage, region_id):
    """Reveal a region only after one of its authored operations has happened."""
    states = {s['id']: s for s in data['states']}
    current = next((s for s in data['states'] if s['stage'] == stage), {})
    if region_id in current.get('completed_region_ids', []):
        return 1
    operations = [states[step['after_state_id']]['stage'] for step in data['steps']
                  if region_id in step['region_ids']]
    return sum(after <= stage for after in operations) / len(operations) if operations else 0


def _grain():
    # Continuous, fine, lengthwise fibres. Deterministic geometry avoids image
    # noise and keeps the same fibres registered across every state and region.
    paths = []
    for i in range(137):
        x = i * .91 - 2
        bend = .45 + .65 * math.sin(i * 1.71)
        tone = '#82552d' if i % 4 else '#fff0cd'
        opacity = .12 if i % 4 else .25
        width = .11 + (i % 3) * .045
        paths.append(f'<path d="M{x:.2f} -2 C{x+bend:.2f} 35 {x-bend:.2f} 65 {x+.2:.2f} 84 S{x+bend:.2f} 133 {x-.1:.2f} 162" fill="none" stroke="{tone}" stroke-opacity="{opacity}" stroke-width="{width:.2f}"/>')
    return ''.join(paths)


def _board(data, stage, uid, finished=False):
    design = data['design']
    shape = escape(design['silhouette_path'], quote=True)
    phase = _phase(data, stage)
    state = next((s for s in data['states'] if s['stage'] == stage), {})
    completed = state.get('completed_region_ids', [])
    region = next(r for r in design['regions'] if r['id'] == 'background')
    target = region['target_depth_mm']
    depth = state.get('background_depth_mm', 0)
    ratio = min(1, depth / target) if target else 0
    if finished:
        phase, ratio, depth = 8, 1, target
    # Coverage and depth are separate: the first clearing pass may cover only
    # part of the field, while subsequent authored passes lower that field.
    clearing = min(1, max(0, (phase - 3) / 2))
    if depth > 0:
        clearing = max(clearing, .35)
    if ratio >= .999 or 'background' in completed or finished:
        clearing = 1
    prefix = f'{uid}-'
    grain = _grain()
    inner = escape(region['path'], quote=True)
    edge = .23 + min(depth, 6) * .27
    defs = f'''<defs>
<linearGradient id="{prefix}wood" x1="0" y1="0" x2="1" y2=".18"><stop stop-color="#cda16b"/><stop offset=".25" stop-color="#e6c393"/><stop offset=".58" stop-color="#e0b884"/><stop offset="1" stop-color="#cfa36d"/></linearGradient>
<linearGradient id="{prefix}field" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#a47a4d"/><stop offset=".32" stop-color="#c69b66"/><stop offset=".78" stop-color="#ba8d58"/><stop offset="1" stop-color="#a57747"/></linearGradient>
<linearGradient id="{prefix}relief" x1="0" y1="0" x2=".8" y2="1"><stop stop-color="#f0d7af"/><stop offset=".34" stop-color="#e8c695"/><stop offset=".69" stop-color="#dfb77f"/><stop offset="1" stop-color="#d4a46b"/></linearGradient>
<linearGradient id="{prefix}metal" x1="0" y1="0" x2="1" y2="0"><stop stop-color="#6e797c"/><stop offset=".5" stop-color="#b9c0bd"/><stop offset="1" stop-color="#7a8483"/></linearGradient>
<clipPath id="{prefix}board"><rect width="120" height="160" rx="1.5"/></clipPath>
<clipPath id="{prefix}subject"><path d="{shape}"/></clipPath>
<clipPath id="{prefix}field-clip"><path d="{inner}" clip-rule="evenodd"/></clipPath>
<clipPath id="{prefix}cleared"><rect x="8" y="8" width="104" height="{144*clearing:.2f}"/></clipPath>
</defs>'''
    base = defs
    # A narrow side face and soft offset shadow make the board readable without
    # changing the printable plan geometry or claiming a physical simulation.
    base += '<rect x=".9" y="1.9" width="120" height="160" rx="1.8" fill="#4a3520" opacity=".12"/>'
    base += '<rect x=".4" y=".9" width="120" height="160" rx="1.6" fill="#a77c4d"/>'
    base += f'<g clip-path="url(#{prefix}board)"><rect width="120" height="160" fill="url(#{prefix}wood)"/>{grain}'
    if clearing > 0:
        base += f'<g clip-path="url(#{prefix}cleared)"><g clip-path="url(#{prefix}field-clip)"><rect x="8" y="8" width="104" height="144" fill="url(#{prefix}field)" opacity="{.38+.62*ratio:.2f}"/>{grain}'
        if depth > 2:
            base += f'<rect x="8" y="8" width="104" height="144" fill="#5e3d24" opacity="{min(.16, (depth-2)*.06):.3f}"/>'
        # Sparse thin facets distinguish partial clearing from the refined field.
        if phase < 7:
            count = int(7 + 22 * clearing)
            base += ''.join(f'<path d="M{10+(j%3)*.9} {12+j*4.8:.2f} Q58 {13+j*4.8:.2f} 110 {12.3+j*4.8:.2f}" fill="none" stroke="#765032" stroke-opacity="{.12*(1-phase/10):.3f}" stroke-width=".18"/>' for j in range(count))
        base += '</g></g>'
        base += f'<rect x="8" y="8" width="104" height="144" rx=".5" fill="none" stroke="#a0784b" stroke-opacity="{.2+.2*ratio:.2f}" stroke-width=".35"/>'
    if stage >= 2 or finished:
        if stage == 2 and not finished:
            pencil_paths = [design['silhouette_path'], *design['detail_paths']]
            pencil_paths += [r['path'] for r in design['regions'] if r['action'] == 'remove' and r['id'] != 'background']
            base += '<g data-operation="pencil-transfer" fill="none" stroke="#67685d" stroke-width=".3" stroke-dasharray="1.3 1">'
            base += ''.join(f'<path d="{escape(p, quote=True)}"/>' for p in pencil_paths)
            base += '</g>'
        else:
            # Down-right dark wall + up-left light lip, then registered grain.
            # All use the very same silhouette; no generated replacement motif.
            if clearing:
                base += f'<path d="{shape}" transform="translate({edge:.2f} {edge*1.2:.2f})" fill="#785332" opacity="{.18+.32*ratio:.2f}"/>'
                base += f'<path d="{shape}" fill="url(#{prefix}relief)" stroke="#ac7d49" stroke-width=".3"/>'
                base += f'<g clip-path="url(#{prefix}subject)">{grain}</g>'
                base += f'<path d="{shape}" transform="translate(-.14 -.19)" fill="none" stroke="#f9e6c3" stroke-opacity="{.35+phase/20:.2f}" stroke-width="{.22+.035*phase:.2f}"/>'
            base += f'<path d="{shape}" fill="none" stroke="#765131" stroke-opacity=".68" stroke-width="{.25 if phase>=6 else .37}"/>'
    # Additional authored remove regions form shallow planes on the subject.
    # They stay inside the silhouette and use their actual target depths.
    planes = [r for r in design['regions'] if r['action'] == 'remove' and r['id'] != 'background']
    if planes:
        base += f'<g clip-path="url(#{prefix}subject)">'
        for index, plane in enumerate(planes):
            progress = _operation_progress(data, stage, plane['id'])
            if plane['id'] in completed or finished:
                progress = 1
            if progress <= 0:
                continue
            plane_path = escape(plane['path'], quote=True)
            shade = min(.52, plane['target_depth_mm'] / max(target, .1) * .65) * progress
            base += f'<path data-operation="plane" data-region="{escape(plane["id"], quote=True)}" d="{plane_path}" fill="#986739" fill-opacity="{shade:.3f}" stroke="#f3d5a3" stroke-opacity="{progress*.55:.3f}" stroke-width=".35"/>'
            base += f'<path d="{plane_path}" transform="translate(.16 .2)" fill="none" stroke="#7c542f" stroke-opacity="{progress*.4:.3f}" stroke-width=".25"/>'
        base += '</g>'
    detail_progress = _operation_progress(data, stage, 'detail')
    if 'detail' in completed or finished:
        detail_progress = 1
    details = design['detail_paths']
    for i, path in enumerate(details):
        # Reveal successive authored lines; partial passes use opacity because
        # librsvg does not consistently normalize dash lengths with pathLength.
        fraction = min(1, max(0, detail_progress * len(details) - i))
        if fraction <= 0:
            continue
        attrs = 'stroke-linecap="round" stroke-linejoin="round"'
        if fraction < .999:
            attrs += f' opacity="{fraction:.3f}"'
        p = escape(path, quote=True)
        base += f'<path d="{p}" transform="translate(.18 .24)" fill="none" stroke="#f8e0b5" stroke-width=".54" {attrs}/>'
        base += f'<path data-operation="engrave" data-region="detail" d="{p}" fill="none" stroke="#8c6038" stroke-width=".38" {attrs}/>'
        base += f'<path d="{p}" transform="translate(-.06 -.08)" fill="none" stroke="#67482d" stroke-opacity=".45" stroke-width=".13" {attrs}/>'
    if phase >= 7.8:
        base += '<rect width="120" height="160" fill="#f4d9a7" opacity=".055"/>'
    base += '</g><rect x=".2" y=".2" width="119.6" height="159.6" rx="1.4" fill="none" stroke="#f4dab2" stroke-width=".4"/>'
    if not finished and stage > 0:
        # Clearly identifiable padded screw clamps, only in operation panels.
        for tx, ty, rotate in [(-3, 25, 0), (123, 135, 180)]:
            base += f'<g transform="translate({tx} {ty}) rotate({rotate})"><path d="M-5 -10 H2 V-6 H-1 V7 H4 V11 H-5 Z" fill="url(#{prefix}metal)" stroke="#596360" stroke-width=".45"/><rect x="0" y="5" width="6" height="3.5" rx=".6" fill="#7b6a54"/><path d="M3 -9 V4 M.8 -5 H5.2 M.8 -3 H5.2 M.8 -1 H5.2" stroke="#cbd0c9" stroke-width=".5"/><path d="M-1 -10 H7" stroke="#606d6b" stroke-width="1.4" stroke-linecap="round"/></g>'
    return base


def panel(data, stage, x, label):
    state = next((s for s in data['states'] if s['stage'] == stage), {})
    depth = state.get('background_depth_mm', 0)
    base = _board(data, stage, f'p{x}s{stage}')
    base += f'<text x="0" y="174" font-size="4.5" fill="#675a46">背景深度 {_number(depth)} mm</text>'
    return f'<text x="{x}" y="75" font-size="20" fill="#514738">{escape(label)}</text><g transform="translate({x} 105) scale(2.4)">{base}</g>'


def render(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['craft']['technique'] != 'low-relief' or data['design']['view_box'] != [0, 0, 120, 160]:
        raise ValueError('This renderer supports authored 120 x 160 mm low-relief designs only; author custom diagrams for other designs.')
    dest = path.parent / 'assets'
    dest.mkdir(exist_ok=True)
    states = {s['id']: s for s in data['states']}
    for step in data['steps']:
        a, b = states[step['before_state_id']], states[step['after_state_id']]
        text = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 650" width="1100" height="650" role="img"><title>{escape(step["title"])}</title><rect width="1100" height="650" fill="#f5f0e7"/><g font-family="Microsoft YaHei, sans-serif">'
        text += panel(data, a['stage'], 125, '操作前') + panel(data, b['stage'], 685, '操作后')
        text += '<path d="M500 280 H590 M575 265 L590 280 L575 295" fill="none" stroke="#8f4535" stroke-width="3"/>'
        text += f'<text x="550" y="395" text-anchor="middle" font-size="16" fill="#8f4535">{escape(str(step["depth_mm"])+" mm" if step["depth_mm"] is not None else "准备 / 整理")}</text>'
        text += '<path d="M40 120 V250 M35 130 L40 120 L45 130" fill="none" stroke="#665b49" stroke-width="2"/><text x="23" y="285" font-size="15" fill="#665b49">木纹</text>'
        text += '<text x="60" y="575" font-size="16" fill="#655b4c">虚线：描图   细槽：刻线   浅色：保留区   深色：去料背景   夹具：固定工件</text>'
        text += '<text x="60" y="612" font-size="15" fill="#655b4c">俯视状态图，非刀路模拟；下刀起止、顺纹方向与安全约束请结合本步文字。</text></g></svg>'
        (dest / f'{step["id"]}.svg').write_text(text, encoding='utf-8')
    board = data['craft']['board_mm']
    target = next(r['target_depth_mm'] for r in data['design']['regions'] if r['id'] == 'background')
    # A4 actual-size line template; the authored geometry remains in mm.
    template = f'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297"><title>{escape(data["title"])} 1:1 模板</title><rect width="210" height="297" fill="white"/><g font-family="Microsoft YaHei,sans-serif" fill="#222"><text x="20" y="20" font-size="5">浅浮雕模板 · A4 · 实际大小 100%</text><text x="20" y="30" font-size="3.5">打印后先量底部校准线；不要选择适应页面。</text><g transform="translate(45 48)"><rect width="120" height="160" fill="none" stroke="#666" stroke-width=".3"/><path d="{escape(data["design"]["silhouette_path"], quote=True)}" fill="none" stroke="#111" stroke-width=".35"/>'
    template += ''.join(f'<path d="{escape(p, quote=True)}" fill="none" stroke="#555" stroke-width=".25"/>' for p in data['design']['detail_paths'])
    planes = [r for r in data['design']['regions'] if r['action'] == 'remove' and r['id'] != 'background']
    for index, plane in enumerate(planes):
        dash = f'{1.2 + index * .8:g} .8'
        template += f'<path data-region="{escape(plane["id"], quote=True)}" d="{escape(plane["path"], quote=True)}" fill="none" stroke="#666" stroke-width=".3" stroke-dasharray="{dash}"/>'
    template += '</g>'
    for index, plane in enumerate(planes):
        y = 216 + index * 7
        dash = f'{1.2 + index * .8:g} .8'
        template += f'<path d="M25 {y} H35" fill="none" stroke="#666" stroke-width=".3" stroke-dasharray="{dash}"/><text x="39" y="{y+1}" font-size="3.2">{escape(plane["name"])} · {_number(plane["target_depth_mm"])} mm</text>'
    template += f'<path d="M25 235 H45 M25 232 V238 M45 232 V238" stroke="#111" stroke-width=".3"/><text x="25" y="246" font-size="4">校准线 20 mm</text><text x="25" y="260" font-size="4">板材 {_number(board["width"])} × {_number(board["height"])} × {_number(board["thickness"])} mm；背景最大去料 {_number(target)} mm。</text><text x="25" y="270" font-size="3.5">木纹沿长边；夹具避开图案和刀路。保留板材边框。</text></g></svg>'
    template_asset = next(a for a in data['assets'] if a['id'] == data['design']['template_asset_id'])
    template_path = path.parent / template_asset['path']
    template_path.parent.mkdir(parents=True, exist_ok=True)
    template_path.write_text(template, encoding='utf-8')
    maximum = max(s['stage'] for s in data['states'])
    cover = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640" width="640" height="640" role="img"><title>几何成品示意</title><rect width="640" height="640" fill="#eee6d8"/>'
    cover += '<ellipse cx="326" cy="525" rx="154" ry="15" fill="#72573b" opacity=".08"/>'
    cover += '<g transform="translate(158 68) scale(2.7)">' + _board(data, maximum, 'cover', finished=True) + '</g>'
    cover += '<text x="320" y="566" text-anchor="middle" font-family="Microsoft YaHei, sans-serif" font-size="18" fill="#78664e">几何成品示意</text></svg>'
    (dest / 'cover.svg').write_text(cover, encoding='utf-8')


if __name__ == '__main__':
    render(sys.argv[1])
