"""Validate a Woodcut tutorial package. Requires jsonschema>=4.18 (see requirements.txt)."""
import json
import sys
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
from jsonschema import Draft202012Validator, FormatChecker

def validate(path):
    path=Path(path).resolve()
    errors=[]
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        schema=json.loads((Path(__file__).resolve().parents[1]/'references/tutorial.schema.json').read_text(encoding='utf-8'))
    except (OSError,ValueError) as exc:
        return [str(exc)]
    errors += [f"{'/'.join(map(str,e.absolute_path))}: {e.message}" for e in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(data)]
    if errors: return errors
    def index(items,label):
        result={x['id']:x for x in items}
        if len(result)!=len(items): errors.append(f'{label}: duplicate id')
        return result
    assets=index(data['assets'],'assets')
    states=index(data['states'],'states')
    tools=index(data['tools'],'tools')
    regions=index(data['design']['regions'],'regions')
    index(data['steps'],'steps')
    for a in assets.values():
        name=a['path']
        p=PurePosixPath(name)
        target=(path.parent/name).resolve()
        if '\\' in name or ':' in name or p.is_absolute() or '..' in p.parts or not target.is_relative_to(path.parent):
            errors.append(f"{a['id']}: unsafe asset path"); continue
        if a['status']!='ready':
            if data['quality']['status']=='ready': errors.append(f"{a['id']}: ready tutorial has unfinished asset")
            continue
        if not target.is_file(): errors.append(f"{a['id']}: missing asset {name}"); continue
        if a['format']=='svg':
            try:
                root=ET.parse(target).getroot()
                if not root.tag.endswith('svg'): raise ValueError('not an svg')
                box=[float(v) for v in root.attrib['viewBox'].replace(',',' ').split()]
                if box[2:]!=[a['width'],a['height']]: errors.append(f"{a['id']}: incorrect svg dimensions")
                if any(el.tag.split('}')[-1] in ('script','foreignObject') for el in root.iter()): errors.append(f"{a['id']}: active SVG content")
            except (ValueError,KeyError,ET.ParseError) as exc: errors.append(f"{a['id']}: invalid SVG {exc}")
        else:
            try:
                from PIL import Image
                with Image.open(target) as im:
                    im.verify()
                with Image.open(target) as im:
                    if im.size!=(a['width'],a['height']): errors.append(f"{a['id']}: incorrect image dimensions")
            except (OSError,ImportError) as exc: errors.append(f"{a['id']}: image validation unavailable or failed: {exc}")
    def references(ids,table,label):
        for key in ids:
            if key not in table: errors.append(f'{label}: unknown reference {key}')
    references([data['design']['template_asset_id']],assets,'template')
    if data['design']['template_asset_id'] in assets and assets[data['design']['template_asset_id']]['role']!='template': errors.append('template asset role mismatch')
    for state in states.values(): references(state['completed_region_ids'],regions,state['id'])
    if data['craft']['estimated_minutes'] != sum(step['duration_minutes'] for step in data['steps']):
        errors.append('estimated_minutes: must equal sum of step duration_minutes')
    # These values share one original-board depth datum only in low relief.
    # Reserve thickness and weak-connection widths remain design-specific review.
    low_relief=data['craft']['technique']=='low-relief'
    thickness=data['craft']['board_mm']['thickness']
    if low_relief:
        for region in regions.values():
            if region['target_depth_mm']>=thickness:
                errors.append(f"{region['id']}: region depth exceeds board")
        for state in states.values():
            if state['background_depth_mm']>=thickness:
                errors.append(f"{state['id']}: state depth exceeds board")
    image_owners={}
    image_path_owners={}
    previous=None
    for number,step in enumerate(data['steps'],1):
        if step['order']!=number: errors.append(f"{step['id']}: incorrect order")
        references([step['before_state_id'],step['after_state_id']],states,step['id'])
        references(step['image_ids'],assets,step['id'])
        references(step['tool_ids'],tools,step['id'])
        references(step['region_ids'],regions,step['id'])
        if step['before_state_id']==step['after_state_id']: errors.append(f"{step['id']}: unchanged state reference")
        if previous and step['before_state_id']!=previous: errors.append(f"{step['id']}: state discontinuity")
        previous=step['after_state_id']
        if low_relief and step['depth_mm'] is not None and step['depth_mm']>=thickness: errors.append(f"{step['id']}: depth exceeds board")
        before=states.get(step['before_state_id'])
        after=states.get(step['after_state_id'])
        if low_relief and before and after and after['background_depth_mm']<before['background_depth_mm']:
            errors.append(f"{step['id']}: background depth decreases")
        if len(set(step['image_ids']))!=len(step['image_ids']):
            errors.append(f"{step['id']}: duplicate image reference")
        for key in step['image_ids']:
            if key not in assets: continue
            if assets[key]['role']!='step': errors.append(f'{key}: expected step image')
            if key in image_owners and image_owners[key]!=step['id']:
                errors.append(f"{key}: step image shared by {image_owners[key]} and {step['id']}")
            image_owners[key]=step['id']
            asset_path=str((path.parent/assets[key]['path']).resolve())
            if asset_path in image_path_owners and image_path_owners[asset_path]!=step['id']:
                errors.append(f"{key}: step image file reused across steps")
            image_path_owners[asset_path]=step['id']
    for asset in assets.values():
        if asset['role']=='step' and asset['id'] not in image_owners:
            errors.append(f"{asset['id']}: unreferenced step image")
    q=data['quality']
    if q['physical_trial']=='passed' and not q['physical_trial_record']: errors.append('physical trial requires evidence record')
    if q['status']=='ready' and (q['missing_items'] or q['visual_review']!='passed'): errors.append('ready requires complete assets and visual review')
    return errors

if __name__=='__main__':
    if len(sys.argv)!=2:
        print('Usage: python validate_tutorial.py <tutorial.json>'); sys.exit(2)
    issues=validate(sys.argv[1])
    for issue in issues: print('ERROR:',issue)
    if not issues: print('PASS: schema, assets, dimensions, IDs, step image coverage, duration totals and state chain/depths')
    sys.exit(1 if issues else 0)
