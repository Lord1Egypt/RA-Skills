// 用法：node lookup.js 蛇        （关键词可以是「蛇」「梦见蛇」「掉牙」「被追赶」；多个词用空格或顿号隔开）
// 输出最多 3 条匹配的传统解梦精选，以及同类的「相关梦境」。找不到时输出空数组，不要自己编造。
const fs = require('fs'), path = require('path');
const data = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'references', 'dreams-selected.json'), 'utf8'));
let raw = (process.argv.slice(2).join(' ') || '').trim();
const clean = (q) => q.replace(/做梦|梦见了?|梦到了?|梦里|梦中|是什么意思|什么意思|怎么回事|怎么看|\?|？|我|老是|总是|经常/g, '').trim();
const qs = raw.split(/[\s、，,]+/).map(clean).filter(Boolean);
if (!qs.length) { console.log(JSON.stringify({ 匹配: [], 说明: '请告诉我梦里出现了什么，例如：蛇、掉牙、考试、被追赶。' })); process.exit(0); }
const names = (o) => [o.词条.replace(/^梦见/, ''), ...o.别名.map((a) => a.replace(/^梦见|^梦到|梦$/g, ''))].filter(Boolean);
const tokens = (n) => n.split(/[、，,（）()\s]+/).filter(Boolean);
const score = (o) => {
  let best = 0;
  qs.forEach((q) => {
    names(o).forEach((n) => {
      if (n === q) best = Math.max(best, 100);
      else if (tokens(n).includes(q)) best = Math.max(best, 90);
      else if (q.length >= 2 && (n.includes(q) || (n.length >= 2 && q.includes(n)))) best = Math.max(best, 70 - Math.abs(n.length - q.length));
      else if (q.length === 1 && n.length <= 3 && n.includes(q)) best = Math.max(best, 50);
    });
  });
  return best;
};
let ranked = data.map((o) => ({ o, s: score(o) })).filter((x) => x.s > 0).sort((a, b) => b.s - a.s);
let weak = false;
if (!ranked.length) { ranked = data.filter((o) => qs.some((q) => q.length >= 2 && o.一句话.includes(q))).slice(0, 2).map((o) => ({ o, s: 1 })); weak = ranked.length > 0; }
const hits = ranked.slice(0, 3).map((x) => ({ 词条: x.o.词条, 分类: x.o.分类, 一句话: x.o.一句话, 常见情形: x.o.情形, 传统文献: x.o.传统文献, 提醒: x.o.提醒, 官网词条: x.o.官网 }));
console.log(JSON.stringify({ 匹配: hits, 匹配程度: weak ? '弱相关，回答时先说明精选里没有完全一样的梦，只是内容相近' : (hits.length ? '直接匹配' : '无'), 总条数: data.length, 官网解梦入口: 'https://yzt61.cn/wiki/', 说明: hits.length ? '' : '精选里没有这个梦，可告诉用户官网收录更多词条，不要自己编造释义。' }, null, 1));
