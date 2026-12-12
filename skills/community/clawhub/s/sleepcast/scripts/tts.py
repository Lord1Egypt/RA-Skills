import asyncio, edge_tts, re, os
t=open('script.txt',encoding='utf-8').read()
paras=[p.strip() for p in t.split('\n') if p.strip()]
# 合并成约800字一段
chunks=[]; cur=''
for p in paras:
    if len(cur)+len(p)>700:
        chunks.append(cur); cur=p
    else:
        cur+=('\n' if cur else '')+p
if cur: chunks.append(cur)
print('chunks',len(chunks),[len(c) for c in chunks],flush=True)
async def main():
    files=[]
    for i,c in enumerate(chunks):
        f=f'p{i:02d}.mp3'
        com=edge_tts.Communicate(c,'zh-CN-YunxiNeural',rate='-12%',volume='+0%')
        await com.save(f)
        files.append(f)
        print('ok',f,flush=True)
    open('list.txt','w').write('\n'.join(f"file '{f}'" for f in files))
asyncio.run(main())
print('ALLDONE')
