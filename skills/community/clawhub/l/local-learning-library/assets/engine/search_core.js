'use strict';
const normalizeSearch = value => value.normalize('NFKC').toLowerCase();
function queryFromLocation(search,hash) {
  if(hash.startsWith('#q=')){try{return decodeURIComponent(hash.slice(3));}catch{return '';}}
  return new URLSearchParams(search).get('q')||'';
}
function unpackIndex(data) {
  if (!data.length || !Array.isArray(data[0])) return data;
  return data.map(([title,source,path,blocks])=>({title,source,path,blocks:blocks.map(([id,text])=>({id,text}))}));
}
function findMatches(documents,terms) {
  const hits=[];
  for (const doc of documents) {
    const title=normalizeSearch(doc.title+' '+doc.source),best=[];
    for (const block of doc.blocks) {
      const text=normalizeSearch(block.text);
      if (!terms.every(term=>text.includes(term)||title.includes(term))) continue;
      const rank=terms.filter(term=>text.includes(term)).length*5+terms.filter(term=>title.includes(term)).length*2;
      best.push({doc,block,rank});best.sort((a,b)=>b.rank-a.rank);if(best.length>3)best.pop();
    }
    hits.push(...best);
  }
  return hits.sort((a,b)=>b.rank-a.rank);
}
function highlightSpans(text,terms) {
  let normalized='',starts=[],ends=[];
  const segments=typeof Intl.Segmenter==='function'
    ? new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(text)
    : [...text.matchAll(/[^\p{M}]\p{M}*|\p{M}+/gu)].map(m=>({segment:m[0],index:m.index}));
  for (const {segment,index} of segments) {
    const part=normalizeSearch(segment);normalized+=part;
    for(let i=0;i<part.length;i++){starts.push(index);ends.push(index+segment.length);}
  }
  const pieces=[];let cursor=0,original=0;
  while(cursor<normalized.length){
    let at=-1,length=0;
    for(const term of terms){if(!term)continue;const i=normalized.indexOf(term,cursor);if(i>=0&&(at<0||i<at)){at=i;length=term.length;}}
    if(at<0)break;
    const start=Math.max(original,starts[at]),end=ends[at+length-1];
    if(start>original)pieces.push({text:text.slice(original,start),match:false});
    if(end>original)pieces.push({text:text.slice(start,end),match:true});
    original=Math.max(original,end);cursor=at+length;
  }
  if(original<text.length)pieces.push({text:text.slice(original),match:false});
  return pieces;
}
