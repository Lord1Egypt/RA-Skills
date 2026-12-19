// Accept only a flat SVG with one primitive. Keep the exported coordinate
// system and numeric precision intact. Unsupported XML stays file-only.
const MAX_HINT_BYTES=160;
const geometry={
  path:['d'],polygon:['points'],polyline:['points'],rect:['x','y','width','height','rx','ry'],
  circle:['cx','cy','r'],ellipse:['cx','cy','rx','ry'],line:['x1','y1','x2','y2']
};
const paint=['fill','stroke','stroke-width','stroke-linecap','stroke-linejoin','fill-rule'];
const number=/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i;
const numeric=s=>number.test(s)&&Number.isFinite(Number(s));
const list=s=>s.trim().split(/[\s,]+/);
function attrs(source,allowed){
  const result=Object.create(null);
  const attr=/\s+([\w-]+)\s*=\s*(?:"([^"<>&]*)"|'([^'<>&]*)')/y;
  let pos=0;
  while(pos<source.length){
    const match=attr.exec(source);
    if(!match)return source.slice(pos).trim()?null:result;
    const [,key,a,b]=match;
    if(!allowed.includes(key)||key in result)return null;
    result[key]=(a??b).trim().replace(/\s+/g,' ');
    pos=attr.lastIndex;
  }
  return result;
}
function valid(key,value){
  switch(key){
    case 'fill':case 'stroke':return /^(?:#[a-f\d]{3,4}|#[a-f\d]{6}|#[a-f\d]{8}|[a-z]+)$/i.test(value);
    case 'stroke-linejoin':return /^(?:round|bevel|miter)$/.test(value);
    case 'stroke-linecap':return /^(?:round|butt|square)$/.test(value);
    case 'fill-rule':return /^(?:evenodd|nonzero)$/.test(value);
    case 'points':{
      const nums=list(value);
      return nums.length>=4&&nums.length%2===0&&nums.every(numeric);
    }
    case 'd':return /^[Mm][\s,+.\d-][MmZzLlHhVvCcSsQqTtAaEe\s,+.\d-]*$/.test(value);
    default:return numeric(value);
  }
}
export function svgHint(data){
  if(data.length>4096)return;
  const match=/^\s*<svg\b([^<>]*)>\s*<(path|polygon|polyline|rect|circle|ellipse|line)\b([^<>]*?)(?:\/>|>\s*<\/\2>)\s*<\/svg>\s*$/.exec(data.toString('utf8'));
  if(!match)return;
  const [,outer,shape,inner]=match;
  const root=attrs(outer,['xmlns','width','height','viewBox',...paint]);
  const node=attrs(inner,[...geometry[shape],...paint]);
  if(!root?.viewBox||!node||root.xmlns&&root.xmlns!=='http://www.w3.org/2000/svg')return;
  const box=list(root.viewBox);
  if(box.length!==4||!box.every(numeric)||+box[2]<=0||+box[3]<=0)return;
  if(!geometry[shape].some(key=>key in node))return;
  if(shape==='rect'&&!(+node.width>0&&+node.height>0))return;
  if(shape==='circle'&&!(+node.r>0))return;
  if(shape==='ellipse'&&!(+node.rx>0&&+node.ry>0))return;
  const hint={viewBox:root.viewBox,shape};
  for(const key of [...geometry[shape],...paint]){
    const value=node[key]??(paint.includes(key)?root[key]:undefined);
    if(value===undefined)continue;
    if(!valid(key,value))return;
    hint[key]=value;
  }
  const suffix='svg='+JSON.stringify(hint);
  if(1+Buffer.byteLength(suffix)<=MAX_HINT_BYTES)return suffix;
}
