#!/usr/bin/env node
// CLI wrapper: node planner-cli.js --days 10 --minutes 40 --weak right-of-way,parking [--signs 85] [--rules 65] [--json]
const P = require('./planner.js');
const a = process.argv.slice(2);
const get = (k, d) => { const i = a.indexOf(k); return i >= 0 ? a[i + 1] : d; };
if (a.includes('--help')) {
  console.log('Usage: node planner-cli.js --days N [--minutes N] [--weak id,id] [--signs PCT] [--rules PCT] [--start YYYY-MM-DD] [--json]\nTopics: ' + P.TOPICS.map(t => t.id).join(', '));
  process.exit(0);
}
const res = P.plan({
  days: get('--days', 10), minutesPerDay: get('--minutes', 40),
  weak: (get('--weak', '') || '').split(',').filter(Boolean),
  signsScore: get('--signs', null), rulesScore: get('--rules', null), startDate: get('--start', null),
});
console.log(a.includes('--json') ? JSON.stringify(res, null, 2) : P.toText(res));
