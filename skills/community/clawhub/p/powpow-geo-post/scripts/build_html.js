#!/usr/bin/env node
'use strict';
/*
 * build_html.js — 把结构化稿件组装成 PowPow 编辑器格式的 HTML。
 * 用法: node build_html.js spec.json
 * spec: { "out": "post.html", "blocks": [...], "capsules": { "名称": [lng, lat] } }
 * block: { "t": "h1|h2|p|quote|img", "text": "…【胶囊名】…", "path": "图片.png" }
 */
const fs = require('fs');
const path = require('path');

const specPath = process.argv[2];
if (!specPath) {
  console.error('usage: node build_html.js spec.json');
  process.exit(1);
}
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));

const PIN = "data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2024%2024'%20fill='none'%20stroke='%23B22222'%20stroke-width='2'%20stroke-linecap='round'%20stroke-linejoin='round'%3E%3Cpath%20d='M21%2010c0%207-9%2013-9%2013s-9-6-9-13a9%209%200%200%201%2018%200z'/%3E%3Ccircle%20cx='12'%20cy='10'%20r='3'/%3E%3C/svg%3E";
const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
const esc = (s) => String(s).replace(/[&<>"']/g, (m) => ESC[m]);

function locSpan(name, lng, lat) {
  return '<span data-type="location" data-lng="' + lng + '" data-lat="' + lat +
    '" class="inline-flex items-center gap-1 px-2 py-0.5 bg-[#B22222]/5 text-[#B22222] rounded-lg text-sm cursor-pointer hover:bg-[#B22222]/10 transition-colors" name="' + esc(name) + '" lng="' + lng + '" lat="' + lat + '">' +
    '<span style="display:inline-block;width:14px;height:14px;flex-shrink:0;background-image:url(&quot;' + PIN + '&quot;);background-repeat:no-repeat;background-position:center;background-size:contain;"></span>' +
    '<span class="location-name">' + esc(name) + '</span></span>';
}

const caps = spec.capsules || {};
let imgN = 0;
const manifest = { version: 1, localImages: [] };

const html = (spec.blocks || []).map(function (b) {
  const t = b.t || 'p';
  if (t === 'img') {
    imgN += 1;
    const key = 'powpow-local://' + imgN;
    manifest.localImages.push({ key: key, path: path.resolve(b.path) });
    return '<p><img src="' + key + '" alt="' + esc(b.alt || path.basename(b.path || '')) + '" class="w-full rounded-lg my-3"></p>';
  }
  if (t === 'h1' || t === 'h2') {
    return '<' + t + '>' + esc(b.text) + '</' + t + '>';
  }
  let s = String(b.text || '');
  s = s.replace(/【([^】]+)】/g, function (m, name) {
    const c = caps[name];
    if (!c) throw new Error('unknown capsule: ' + name);
    return locSpan(name, c[0], c[1]);
  });
  if (t === 'quote') return '<p><strong>' + s + '</strong></p>';
  return '<p>' + s + '</p>';
}).join('\n');

const outFile = spec.out || 'post.html';
fs.writeFileSync(outFile, html, 'utf8');
fs.writeFileSync(outFile + '.manifest.json', JSON.stringify(manifest, null, 2), 'utf8');
console.log('wrote ' + outFile + ' | chars ' + html.length + ' | images ' + imgN + ' | capsules ' + (html.match(/data-type="location"/g) || []).length);