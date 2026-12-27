import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';

const icon = {kind: 'icon', id: '刷新', name: '刷新', hover: '刷新列表', focus: '刷新列表', overTooltip: true, afterEscape: false};
const command = {kind: 'command', id: 'delete', menu: false, button: false, shortcut: false};

function run(t, data, status, ...args) {
  const dir = mkdtempSync(join(tmpdir(), 'control observations '));
  t.after(() => rmSync(dir, {recursive: true, force: true}));
  const file = join(dir, 'controls.json');
  writeFileSync(file, '\uFEFF' + JSON.stringify(data));
  const result = spawnSync(process.execPath, [join(import.meta.dirname, '../check-controls.mjs'), file, ...args], {encoding: 'utf8'});
  assert.equal(result.status, status, result.error?.message || result.stderr);
  return args.includes('--summary-json') ? JSON.parse(result.stdout) : result.stderr;
}

test('desktop controls accept named icons and consistently enabled or disabled commands', t => {
  run(t, [icon, command, {...command, id: 'save', menu: true, button: true, shortcut: true}], 0);
  run(t, [icon, command], 0, '--require', 'icon,command');
  assert.match(run(t, [icon], 2, '--require', 'command'), /missing required/);
  assert.match(run(t, [icon], 2, '--require', 'bogus'), /unknown required/);
});

const observations = JSON.parse(readFileSync(join(import.meta.dirname, '../references/observations.json'), 'utf8'));
test('targeted commands stay disabled without an original selection', t => {
  const empty = {...observations.find(s => s.kind === 'activation'), original: [], permitted: true};
  run(t, [empty], 0, '--require', 'activation');
  assert.match(run(t, [{...empty, enabled: true, after: true}], 1), /availability/);
});

test('every extended observation rejects each mutated field and identifies the failing sample', t => {
  run(t, observations, 0, '--require', observations.map(s => s.kind).join(','));
  const mutations = {
    retryTrace: {checkedAt:null, retriedAt:2, outcome:'unknown', retryKey:'changed'},
    keyboard: {opened:'', arrowFocus:'item1', enterTarget:'item1', composingCalls:1, afterEscape:''},
    status: {atOpen:{count:4}, inWindow:{count:3}, afterRefresh:'button', after:[0,0,10,20]},
    fallbackFocus: {focus:'row1'},
    motion: {reduced:250},
    review: {"host":"","steps":[],"screenshots":["shot"]},
    repository: {"name":"","icon":"","href":"https://github.com/org/other"},
    path: {"visible":"a…","expanded":"","copied":"a.txt"},
    card: {"childCalls":2,"parentCalls":1},
    theme: {"menu":{"fg":"#000"},"controls":{"other":1},"dialog":{"fg":"#888"},"focused":"blue"},
    scroll: {"after":[0,0,18,20],"wheel":0,"touch":0,"keyboard":0},
    chrome: {"interactive":"drag","controlMove":12,"blankMove":0,"actions":0},
    navigation: {"collapsedPage":"","name":"","returnedFilter":"","returnedAnchor":"","returnedFocus":""},
    tray: {"restored":"w2","visible":false,"minimized":true,"residentTasksAfterExit":1},
    activation: {"mouse":["b"],"keyboard":["a"],"assistive":["b"],"enabled":true,"after":true},
    shortcut: {"calls":1,"bound":"Ctrl+C","menu":"","conflict":""},
    validation: {"labels":["name"],"focus":"name","after":{"age":""},"commits":1},
    number: {"inputUnit":"ft","value":1.1,"saved":0.2},
    draft: {"initial":{"a":0},"returned":{"a":1},"validated":["c"],"writes":1},
    conflict: {"written":["a","b"]},
    systemToggle: {"readback":false,"readAt":3,"successAt":0},
    list: {"restored":["b"],"newFocus":"b","newAnchor":"a","syncReads":1},
    request: {"next":1,"cancelled":["other"],"oldImage":"old","oldError":"old"},
    highlight: {"markedStart":1,"rendered":"ab","match":[0,1],"marked":"aX","insertedElements":1,"current":""},
    cancelDrag: {"after":["b","a"],"writes":1},
    emptyState: {"visible":"empty","actions":[]},
    progress: {"total":null,"percent":90},
    batch: {"displayed":{"a":"failed"},"retried":["a","c"],"reconcile":[]},
    dialog: {"focus":"delete","fromLast":"x","fromFirst":"x","afterEscape":[],"bounds":[0,0,120,120],"action":[0,0,90,90]},
    transition: {"afterReverse":[1],"final":"open","focusAfter":"old"},
  };
  const cases = observations.flatMap(s => Object.entries(mutations[s.kind]).map(([field, value]) =>
    ({...s, id: s.id + '.' + field, [field]: value})));
  const stderr = run(t, cases, 1);
  for (const [i, record] of cases.entries()) assert.ok(stderr.includes('[' + i + '] ' + record.id + ' '), record.id);
});

test('alternate outcomes and incomplete inputs', t => {
  const sample = (kind, fields) => ({...observations.find(s => s.kind === kind), ...fields});
  run(t, [
    sample('shortcut', {result:'clear', bound:'', menu:''}),
    sample('shortcut', {result:'success', bound:'Ctrl+C', menu:'Ctrl+C'}),
    sample('activation', {current:['a'], mouse:['a'], keyboard:['a'], assistive:['a'], enabled:true, after:true}),
    sample('activation', {current:['a'], permitted:false}),
    sample('chrome', {host:'wpf', surface:'nonclient', interactive:'client'}),
    sample('emptyState', {librarySize:0, visible:'empty', actions:['firstStep']}),
    sample('emptyState', {error:'offline', visible:'failed', actions:['retry']}),
    sample('progress', {percent:null, total:null}),
    sample('number', {value:0.35, saved:null}),
    sample('conflict', {resolved:['a'], written:['a']}),
  ], 0);
  for (const row of observations) {
    const field = Object.keys(row)[2];
    run(t, [{...row, [field]:undefined}], 2);
  }
});

test('desktop controls report each failing interaction with the control id', t => {
  const output = run(t, [
    {...icon, name: ' ', hover: '', focus: '', overTooltip: false, afterEscape: true},
    {...command, shortcut: true},
    {...command, id: 'save', button: true},
  ], 1);
  for (const reason of ['accessible name', 'hover', 'keyboard focus', 'pointer', 'Escape'])
    assert.match(output, new RegExp('刷新 .*' + reason));
  assert.match(output, /delete .*shortcut=true/);
  assert.match(output, /save .*button=true/);
});

test('desktop controls reject missing observations and invalid field types', t => {
  for (const data of [[], [null], [{...icon, id: ''}], [{...icon, focus: undefined}], [{...command, menu: 'false'}]])
    run(t, data, 2);
});

test('recorded interaction examples pass and observable regressions fail by scenario', t => {
  const valid = JSON.parse(readFileSync(join(import.meta.dirname, '../references/controls.json'), 'utf8'));
  run(t, valid, 0);
  const mutations = {
    'toolbar.refresh': {name: ''},
    'delete.no-selection': {menu: true},
    selected: {targets: ['b']},
    unselected: {targets: ['a']},
    save: {whileComposing: 1, viaAuxiliaryButton: 1, whilePending: 2},
    rename: {initialWrites: 1, afterRead: {name: 'A'}, afterFailure: {name: 'A'}, reopened: {name: ''}},
    preview: {after: {image: 'new', error: 'old request failed', busy: false, enabled:true, focus:'save'}},
    move: {moved: ['c','b','a'], afterFailure: ['c','a','b']},
    batch: {retried: ['a']},
    close: {afterEscape: 'body', focusable: true},
    restored: {title: [-900,-5,-200,38], primary: [-380,820,-260,999]},
  };
  const output = run(t, valid.map(s => ({...s, ...mutations[s.id]})), 1);
  for (const id of Object.keys(mutations)) assert.ok(output.includes('] ' + id + ' '), output);
  for (const reason of ['unintended', 'one submission', 'initialization', 'late read', 'failed save', 'merged',
    'relative selection', 'keyboard', 'failed reorder', 'focus did not return', 'hidden overlay', 'title', 'primary action'])
    assert.ok(output.includes(reason), output);
  for (const record of valid) {
    const field = Object.keys(record).find(k => !['kind', 'id'].includes(k));
    run(t, [{...record, [field]: null}], 2);
  }
});

test('legacy observations retain original checks but cannot supply required evidence', t => {
  const stale = {kind:'staleResult',id:'preview',before:{image:'new',error:null,busy:false},after:{image:'new',error:null,busy:false}};
  const {markedStart,...hit} = observations.find(r=>r.kind==='highlight');
  for (const row of [hit,stale]) {
    assert.match(run(t,[row],0),/LEGACY/);
    assert.match(run(t,[row],2,'--require',row.kind),/LEGACY/);
  }
  run(t,[{...stale,after:{image:'stale'}}],1);
  run(t,[{...hit,insertedElements:1}],1);
  run(t,[{...hit,markedStart:null}],2);
  run(t,[{...hit,markedStart},hit],2,'--require','highlight');
});

test('literal highlights use the first exact UTF-16 match unless explicitly given a range', t => {
  const row = {kind:'highlight',id:'hit',source:'abc abc',rendered:'abc abc',match:[4,7],
    query:'abc',current:'abc',marked:'abc',markedStart:4,insertedElements:0};

  run(t,[{...row,mode:'range'}],0,'--require','highlight');
  run(t,[{...row,mode:'unknown'}],2);
  run(t,[{...row,match:[0,3],markedStart:0}],0);
  const accent = {...row,source:'é',rendered:'é',match:[0,1],marked:'é',markedStart:0,query:'e\u0301',current:'e\u0301'};
  for (const old of [row,accent]) {
    assert.match(run(t,[old],0),/LEGACY.*mode/);
    assert.match(run(t,[old],2,'--require','highlight'),/mode/);
    run(t,[{...old,mode:'first'}],1);
    run(t,[{...old,markedStart:8}],1);
    run(t,[{...old,rendered:'changed'}],1);
  }
  run(t,[{...accent,mode:'range'}],1);
  const summary = run(t,[row,accent,{...row,mode:'range'}],0,'--summary-json');
  assert.equal(summary.current,1);
  assert.equal(summary.legacy.length,2);
  run(t,[{...accent,query:'é',current:'é'}],0);
});

test('a partial stale snapshot or wrong highlighted word cannot establish a pass', t => {
  const row = {kind:'staleResult',id:'preview',before:{image:'new'},after:{image:'new'}};
  run(t,[row],2,'--require','staleResult');
  const cases = JSON.parse(readFileSync(join(import.meta.dirname,'../references/controls.json'),'utf8'))
    .filter(r=>r.kind==='staleResult');
  run(t,cases,0,'--require','staleResult');
  for (const item of cases) {
    run(t,cases.filter(s=>s!==item),2,'--require','staleResult');
    run(t,[{...item,after:{...item.after,busy:!item.after.busy}}],1);
  }
  run(t,[{...cases[0],before:row.before,after:row.after}],2);
  const wrong = {kind:'highlight',id:'word',source:'cat dog',rendered:'cat dog',query:'dog',current:'dog',
    match:[0,3],markedStart:0,marked:'cat',insertedElements:0};
  run(t,[wrong],1,'--require','highlight');
  run(t,[{...wrong,match:[4,7],markedStart:4,marked:'dog'}],0);
});
