#!/usr/bin/env node
'use strict';
const fs=require('fs'),path=require('path'),assert=require('assert'),{spawnSync}=require('child_process');
const dir=fs.mkdtempSync(path.join(require('os').homedir(),'.spacing-qa-'));
const file=path.join(dir,'sample.html');
function run(script,...args){const r=spawnSync(process.execPath,[path.join(__dirname,script),...args],{encoding:'utf8',timeout:140000});if(r.error)throw r.error;return {status:r.status,log:r.stdout+r.stderr}}
try{
 const built=run('build.cjs',path.join(__dirname,'../examples/quick.json'),file);assert.equal(built.status,0,built.log);
 const src=fs.readFileSync(file,'utf8');
 function test(label,css,extra,expected,block=false){
  const h=src.replace('</style>',css+'</style>').replace('<div class="image-copy">','<div class="image-copy">'+extra);
  fs.writeFileSync(file,h);const r=run('check.cjs',file);
  assert.equal(r.status,block?1:0,r.log.slice(0,1200));
  for(const pattern of expected)assert(r.log.includes(pattern),r.log.slice(0,1200));
  if(!expected.length)assert.equal((r.log.match(/ERROR 0 WARNING 0/g)||[]).length,5,r.log);
  console.log('通过：'+label)
 }
 test('无异常示例','','',[]);
 test('留白、行距、空格、孤字、标签与图片偏移警告不阻断','.zoom-image{margin-top:14px}',
 '<div style="position:absolute;top:545px;left:20px"><div data-center-text style="padding:2px 20px 18px;font-size:16px;line-height:2.1">借阅  服务<br>点</div><div class="label-row" style="column-gap:2px"><b>时间</b><span>周一</span></div></div>',
 ['卡片贴边','上下留白不均','空格对齐','行距异常','疑似孤字','标签间隔过小','图片按钮额外边距']);
 test('图文重叠阻断验收','.image .zoom-image{transform:translateX(-430px)}','',['ERROR 3: 图文碰撞','排版检查未通过'],true);
}finally{fs.rmSync(file,{force:true});fs.rmdirSync(dir)}
