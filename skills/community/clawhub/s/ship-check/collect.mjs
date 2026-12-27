import {readFileSync, realpathSync, statSync} from 'node:fs';
import {relative, resolve, isAbsolute, sep} from 'node:path';
import {parseArgs} from 'node:util';
import {execFileSync} from 'node:child_process';
import {check, reportMode} from './check-report.mjs';

const read = path => readFileSync(path, 'utf8').replace(/^\uFEFF/, '');

function walkthrough(body, mode) {
  const data = {mode, tasks:[], walkthrough:[], items:[], discarded:0};
  for (const raw of body.split(/\r?\n/)) {
    const line = raw.trim().replace(/^[-*]\s+/, '');
    if (!line || line.startsWith('#')) continue;
    const [label,...values] = line.split(/\s*·\s*/);
    const row = names => {
      const keys = names.split(' ');
      if (keys.length !== values.length || values.some(value=>!value.trim()))
        throw Error(label+' needs '+names);
      return Object.fromEntries(keys.map((name,i)=>[name,values[i]]));
    };
    if (['入口','用户','回归'].includes(label)) {
      const key = {入口:'entry',用户:'audience',回归:'regression'}[label];
      if (Object.hasOwn(data,key)) throw Error('repeated '+label);
      data[key] = row(key)[key];
    } else if (label === '任务') data.tasks.push(row('task').task);
    else if (label === '证伪') { row('reason'); data.discarded++; }
    else if (label === '走查') {
      const extra = values[1] === '未验证' ? ' attempt blocker retry' : values[1] === '绕过验证' ? ' uncovered' : '';
      data.walkthrough.push(row('action evidence'+extra));
    } else if (mode === 'ux' && label === '问题') {
      data.items.push(row('location steps expected actual impact priority evidence fix'+(values[6] === '绕过验证' ? ' uncovered' : '')));
    } else if (mode === 'product' && /^S\d+$/.test(label)) {
      const keys = values[0] === '❌' ? 'verdict problem reason' :
        'verdict priority type location expected actual impact change unchanged verify size confidence'+
        (values[0] === '🟡' ? ' tradeoff recommendation' : '');
      data.items.push({id:label,...row(keys)});
    } else throw Error('unexpected '+mode+' row: '+label);
  }
  data.confirmed = data.items.length;
  if (mode === 'ux') data.fixed = data.items.filter(item=>item.fix !== '仅建议').length;
  else data.counts = ['✅','🟡','❌'].map(v=>data.items.filter(item=>item.verdict===v).length);
  return data;
}

export function reportsFromMarkdown(body) {
  const reports = [];
  let findings = [], fence, expected = false;
  for (const line of body.split(/\r?\n/)) {
    if (fence) {
      if (!fence.close.test(line)) { fence.lines.push(line); continue; }
      if (fence.explicit || fence.json) {
        let data;
        try { data = JSON.parse(fence.lines.join('\n')); }
        catch { if (fence.explicit) throw Error('invalid ship-check JSON'); }
        if (fence.explicit || (data && typeof data === 'object' && 'confirmed' in data && 'items' in data)) {
          reports.push({data,mode:reportMode(data,fence.mode)});
        }
      }
      fence = undefined;
      continue;
    }
    const block = line.match(/^ {0,3}(\x60{3,}|~{3,})\s*(.*?)\s*$/);
    if (block) {
      const match = block[2].match(/^ship-check(?:[ :]+(\S+))?$/i);
      fence = {close:new RegExp('^ {0,3}'+block[1][0]+'{'+block[1].length+',}\\s*$'),
        json:/^json$/i.test(block[2]),explicit:!!match,mode:match?.[1],lines:[]};
      continue;
    }
    if (/^ {0,3}#{1,6}\s+(ship[- ]check|发版前体检)\s*#*\s*$/i.test(line)) expected = true;
    const plain = line.replace(/^\s*[-+*]\s+/, '').replace(/\x60|\*\*/g, '').trim();
    if (/^.+:\d+\s*·/.test(plain)) {
      const [location,input,effect,...fix] = plain.split(/\s*·\s*/);
      findings.push({location,input,effect,fix:fix.join(' · ')});
    }
    const summary = plain.match(/本轮新确认\s*(\d+)\s*[、,，]\s*证伪丢弃\s*(\d+)\s*[、,，]\s*累计\s*(\d+)/);
    if (summary) {
      const [,confirmed,discarded,cumulative] = summary.map(Number);
      reports.push({mode:'code',data:{items:findings,confirmed,discarded,cumulative}});
      findings = [];
    }
  }
  if (fence?.explicit) throw Error('unclosed ship-check report');
  if (expected && !reports.length) throw Error('Ship check heading requires a structured report');
  if (findings.length && (expected || reports.length)) throw Error('missing code audit round summary');
  for (const {data,mode} of reports) check(data,mode);
  return reports;
}

function sourceLines(root, items) {
  for (const {location} of items) {
    const match = location?.match(/^(.+):([1-9]\d*)$/);
    if (!match) continue;
    const path = realpathSync(resolve(root,match[1]));
    const name = relative(root,path);
    if (isAbsolute(name) || name === '..' || name.startsWith('..'+sep) || !statSync(path).isFile())
      throw Error('outside project: '+location);
    const lines = read(path).split(/\r?\n/);
    if (!lines.at(-1)) lines.pop();
    if (Number(match[2]) > lines.length) throw Error('missing source line: '+location);
  }
}

function rounds(files, root, complete, notes) {
  const results = [];
  const totals = new Map();
  const seen = new Set();
  for (const file of files) {
    const {dev, ino} = statSync(file, {bigint:true});
    const id = dev + ':' + ino;
    if (seen.has(id)) throw Error('duplicate report file: ' + file);
    seen.add(id);
    const body = read(file);
    let reports;
    if (notes) {
      const data = walkthrough(body,notes);
      data.cumulative = (totals.get(notes)?.cumulative ?? 0)+data.confirmed;
      check(data);
      reports = [{data,mode:notes}];
    } else if (/\.json$/i.test(file)) {
      const data = JSON.parse(body);
      check(data);
      reports = [{data,mode:reportMode(data)}];
    } else reports = reportsFromMarkdown(body);
    if (!reports.length) throw Error('no report in '+file);
    for (const {data,mode} of reports) {
      if (root) sourceLines(root,data.items);
      const prior = totals.get(mode);
      const cumulative = (prior?.cumulative ?? 0) + data.items.length;
      if ((prior || complete) && data.cumulative !== undefined && data.cumulative !== cumulative)
        throw Error('incorrect cumulative for '+mode);
      const blocked = mode !== 'code' && !data.walkthrough?.some(step => step.evidence !== '未验证');
      const clean = data.items.length || blocked ? 0 : (prior?.clean ?? 0)+1;
      if (complete && prior?.clean >= 2) throw Error('extra round after convergence');
      const result = {mode,confirmed:data.items.length,discarded:data.discarded,cumulative:data.cumulative ?? cumulative,clean};
      if (mode === 'ux') result.fixed = data.fixed;
      if (mode === 'product') result.counts = data.counts;
      totals.set(mode,result);
      results.push(result);
    }
  }
  if (complete) for (const {mode,clean} of totals.values()) {
    if (clean < 2) throw Error(mode+' needs two consecutive clean rounds');
  }
  return results;
}

function inventory(root) {
  const git = (...args) => execFileSync('git',['-C',root,...args],{encoding:'utf8',maxBuffer:32*1024*1024});
  const names = (...args) => git(...args).split('\0').filter(Boolean);
  const files = names('ls-files','--cached','--others','--exclude-standard','-z');
  if (!files.length) throw Error('empty project inventory');
  return {files,changed:names('diff','--name-only','--no-ext-diff','-z','HEAD','--'),
    untracked:names('ls-files','--others','--exclude-standard','-z'),
    tests:files.filter(name=>/(^|\/)(tests?|__tests__)\/|\.(test|spec)\.[^/]+$|_test\.go$|(^|\/)test_[^/]+\.py$/i.test(name))};
}

function regression(path) {
  const tap = read(path);
  const result = {};
  for (const field of ['tests','pass','fail','cancelled','skipped','todo']) {
    const values = [...tap.matchAll(new RegExp('^# '+field+' (\\d+)\\r?$','gm'))];
    if (values.length !== 1) throw Error('expected one Node TAP summary for '+field);
    result[field] = Number(values[0][1]);
  }
  const {tests,pass,fail,cancelled,skipped,todo} = result;
  if (!/^TAP version 13\r?$/m.test(tap) || !/^1\.\.[1-9]\d*\r?$/m.test(tap) ||
      !/^ok \d+/m.test(tap) || !pass || fail || cancelled || tests !== pass+skipped+todo)
    throw Error('empty, failed or inconsistent test run');
  return result;
}

if (import.meta.main) {
  try {
    const {values:o,positionals:files} = parseArgs({allowPositionals:true,options:{
      root:{type:'string'},notes:{type:'string'},complete:{type:'boolean'},tap:{type:'string'},saved:{type:'string'},reopened:{type:'string'},inventory:{type:'boolean'}
    }});
    const root = o.root && realpathSync(o.root);
    if (o.notes !== undefined && (!['ux','product'].includes(o.notes) || !files.length)) throw Error('expected --notes ux|product FILE');
    if ((!files.length && (o.complete || !(o.inventory || o.tap || o.saved))) || !!o.saved !== !!o.reopened)
      throw Error('Supply reports or --inventory, --tap FILE, --saved FILE --reopened FILE');
    const output = {};
    if (o.inventory) output.inventory = inventory(root || process.cwd());
    if (files.length) output.rounds = rounds(files,root,o.complete,o.notes);
    if (o.tap) output.regression = regression(o.tap);
    if (o.saved) {
      const a = statSync(o.saved,{bigint:true}), b = statSync(o.reopened,{bigint:true});
      if (!a.isFile() || !b.isFile() || !a.size || (a.dev===b.dev && a.ino===b.ino) ||
          !readFileSync(o.saved).equals(readFileSync(o.reopened))) throw Error('expected identical independent nonempty snapshots');
      output.retainedBytes = Number(a.size);
    }
    console.log(JSON.stringify(output,null,2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
