# coding: utf-8
"""校验图生图调用计划。只校验真实记录，不上传、不调用模型。"""
import argparse,json,sys
from pathlib import Path
from urllib.parse import urlparse

def validate(plan,root):
 errors=[];request=plan.get('request')or{};items=request.get('items')or[];meta=plan.get('items_meta')or[]
 if not 1<=len(items)<=9:errors.append('request.items必须有1—9项')
 if len(meta)!=len(items):errors.append('items_meta必须与items一一对应')
 index_path=root/'assets/cases/index.json'
 if not index_path.exists():return errors+['缺少随包案例资源索引']
 cases={c['id']:c for c in json.loads(index_path.read_text())['cases']}
 def ok_url(u):
  try:q=urlparse(u);return q.scheme in ('http','https')and bool(q.netloc)
  except:return False
 for i,it in enumerate(items):
  prefix=f'第{i+1}项：';imgs=it.get('images')
  if not isinstance(imgs,list)or not imgs or any(not isinstance(u,str)or not ok_url(u)for u in imgs):errors.append(prefix+'禁止文生图，images必须是非空的实际HTTP(S)参考图URL数组');continue
  if not it.get('prompt','').strip():errors.append(prefix+'缺少本次改动要求')
  if i>=len(meta):continue
  m=meta[i];c=cases.get(m.get('case_id'))
  if not c:errors.append(prefix+'case_id不在随包案例库');continue
  paths=m.get('reference_paths')or[];mappings=m.get('upload_mappings')or[]
  if len(paths)!=len(imgs)or len(mappings)!=len(imgs):errors.append(prefix+'参考文件、上传映射和images数量不一致');continue
  known={x['path']for x in c.get('images',[])if x.get('status')=='saved'}|{x['path']for x in c.get('frames',[])if x.get('status')=='saved'}
  if c.get('screenshot',{}).get('status')=='saved':known.add(c['screenshot']['path'])
  matched=False
  for k,(file,u,record)in enumerate(zip(paths,imgs,mappings)):
   fp=Path(file);fp=fp if fp.is_absolute()else root/fp
   if not fp.is_file():errors.append(prefix+'参考文件不存在：'+file);continue
   if fp.suffix.lower()not in ['.png','.jpg','.jpeg','.webp','.gif']:errors.append(prefix+'只能给images传图片；视频应提取关键帧')
   try:relative=fp.resolve().relative_to(root.resolve()).as_posix()
   except ValueError:relative=None
   if relative in known:matched=True
   if k==0 and relative not in known:errors.append(prefix+'第1张主参考必须是已选案例的真实页面图或关键帧')
   rp=Path(record.get('path',''));rp=rp if rp.is_absolute()else root/rp
   if rp.resolve()!=fp.resolve()or record.get('image_url')!=u:errors.append(prefix+f'第{k+1}个上传映射与实际参考不一致')
  # 2.1.2 原爆款图必须实际位于images[0]；食物图仅在其后追加。
  primary=m.get('primary_reference_path',m.get('layout_reference_path'))
  if primary and paths:
   pp=Path(primary);pp=pp if pp.is_absolute()else root/pp
   first=Path(paths[0]);first=first if first.is_absolute()else root/first
   if pp.resolve()!=first.resolve():errors.append(prefix+'记录的主参考路径必须与实际images第1张一致，不能只查看而不传入')
  food_required=m.get('requires_food_photo',m.get('case_id','').startswith('food-'))
  if not isinstance(food_required,bool):errors.append(prefix+'requires_food_photo必须是布尔值')
  source_path=plan.get('sources_path')
  sources=plan.get('sources',{})
  if source_path:
   sp=Path(source_path);sp=sp if sp.is_absolute()else root/sp
   try:sources=json.loads(sp.read_text(encoding='utf-8'))
   except Exception:errors.append(prefix+'无法读取sources_path');sources={}
  shops={s.get('id'):s for s in sources.get('shops',[])}
  food_records=[]
  for photo in sources.get('photos',[]):
   pp=Path(photo.get('path',''));pp=pp if pp.is_absolute()else root/pp
   for ref in paths[1:]:
    rp=Path(ref);rp=rp if rp.is_absolute()else root/rp
    if pp.resolve()==rp.resolve() and photo.get('role')=='food':food_records.append(photo)
  if food_required:
   if len(imgs)<2:errors.append(prefix+'食物页须在原爆款主参考之后追加真实食物次参考，不能只有主图')
   targets=m.get('food_targets')or[]
   if not targets:errors.append(prefix+'食物页必须记录food_targets店铺和餐品')
   for target in targets:
    shop=shops.get(target.get('shop_id'),{})
    name=shop.get('name','').strip();dish=target.get('dish','')
    if not name or '占位' in name or not shop.get('city')or not shop.get('area')or not dish or dish not in shop.get('dishes',[]):errors.append(prefix+'目标店铺/地区/餐品记录缺失或不匹配')
    if not any(ok_url(ev.get('note_url','')) and ev.get('quote') for ev in shop.get('evidence',[])):errors.append(prefix+'店名和餐品缺少详情原文依据')
    if not any(ph.get('shop_id')==target.get('shop_id')and ph.get('dish')==dish and ph.get('visually_verified')is True and ok_url(ph.get('note_url',''))and ok_url(ph.get('original_image_url',''))and ph.get('collected_at') for ph in food_records):errors.append(prefix+'实际images缺少目标店铺餐品的已查看真实照片及来源记录')
  elif not matched:errors.append(prefix+'至少有一张参考图必须属于已选案例的真实图集／关键帧／已标注截图')
 return errors
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('plan');ap.add_argument('--skill-root',default=str(Path(__file__).resolve().parents[1]));a=ap.parse_args()
 try:errors=validate(json.loads(Path(a.plan).read_text()),Path(a.skill_root))
 except Exception as e:errors=[str(e)]
 if errors:
  print('\n'.join(errors),file=sys.stderr);sys.exit(2)
 print('图生图计划结构校验通过：原爆款图位于images[0]，食物页追加目标餐品次参考，上传映射对应。来源真实性、URL可达和视觉质量仍须实际核验。')
