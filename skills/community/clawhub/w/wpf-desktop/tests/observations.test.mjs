import test from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

const valid = JSON.parse(readFileSync(join(import.meta.dirname, '../references/observations.json'),'utf8'));
const faults = {
  smoke: {"windows":{"Main":[0,0]}},
  pill: {"width":24},
  layout: {"keyboardStops":["other"]},
  anchor: {"resized":[-730,40,-430,340]},
  snap: {"dwm":[-800,10,-500,310]},
  chrome: {"restoreHit":"HTCLIENT"},
  tray: {"settled":[-800,10,-500,210]},
  trayId: {"smoke":"A"},
  locale: {"formatted":"1.5"},
  theme: {"popup":"dark"},
  reopen: {"reopened":"a"},
  panel: {"opacity":[1,0,1]},
  activation: {"afterSwitch":1},
  instance: {"forwarded":2},
  index: {"pending":"empty"},
  exception: {"logged":["Dispatcher"]},
  doubleClick: {"owner":"other"},
  command: {"raised":1},
  focus: {"tsv":"index\tid0\ta\n1\tb\n"},
  hotkey: {"flags":1},
  hook: {"with":["S"]},
  shell: {"freed":0},
  launch: {"retained":["a"]},
  transfer: {"reloaded":{"x":2}},
  confirmation: {"history":{"x":2}},
  cancel: {"after":{"x":2}},
  scan: {"complete":true},
  filter: {"probes":["a","a","b"]},
  export: {"removedAt":25},
  replace: {"memory":"h2"},
  save: {"reopened":{"x":2}},
  conflict: {"disk":{"x":1}},
  editor: {"saved":"old"},
  rows: {"execution":["b","a"]},
  recycle: {"invoked":"b"},
  host: {"applicationIds":["a","b"]},
  warning: {"owner":"b"},
  retrySave: {"reopened":{"x":3}},
  recovery: {"second":{"x":1}},
  shelf: {"processes":0},
  drop: {"actual":{"a":"digest"}},
  shots: {"cap":200},
  clock: {"durations":[7,9]},
  comparison: {"beforeFailures":0},
  portable: {"config":"C:\\prefs.json"},
  helper: {"childData":"D:\\User"},
  overlayInit: {"harness":["createOverlay","disableGhosting"]},
  dpi: {"capDip":800},
  wrap: {"hint":[0,0,250,100]},
  nonmodal: {"writes":1},
  mutex: {"releasedBy":"worker"},
  prelayout: {"prepared":"b"},
  icon: {"destroyed":0},
  timing: {"sampled":8},
  probe: {"observedControl":"TextBlock"},
};

test('WPF checks target observations and reports each broken scenario', t => {
  const cwd = mkdtempSync(join(tmpdir(), 'WPF observations '));
  t.after(() => rmSync(cwd, {force:true, recursive:true}));
  function check(data, status, ...args) {
    writeFileSync(join(cwd, 'run.json'), JSON.stringify(data));
    const r = spawnSync(process.execPath, [join(import.meta.dirname,'../scripts/check-observations.mjs'),
      'run.json', ...args], {cwd, encoding:'utf8', timeout:10000});
    assert.equal(r.status, status, r.error?.message || r.stderr + r.stdout);
    return r.stderr;
  }
  assert.deepEqual([...new Set(valid.map(s => s.kind))], Object.keys(faults));
  check(valid, 0, '--require', Object.keys(faults).join(','));
  const errors = check(valid.map(s => ({...s,...faults[s.kind]})), 1);
  for (const {id} of valid) assert.ok(errors.includes(' ' + id + ':'), id);
  const recovery = valid.find(r=>r.kind==='recovery');
  const legacy = {kind:'recovery',id:'in-process',expected:{x:2},first:{x:2},second:{x:2},pending:0};
  assert.match(check([legacy],0),/LEGACY.*runId/);
  check([{...legacy,pending:1}],1);
  check([{...legacy,phase:'afterCommit'}],2);
  check([legacy],2,'--require','recovery');
  for (const patch of [{termination:'exception'}, {restartedInstance:recovery.workerInstance}, {phase:'unknown'}, {pending:1}])
    check([{...recovery,...patch}],1);
  const phases = valid.filter(r=>r.kind==='recovery');
  const previous = phases.map(({runId,workerInstance,restartedInstance,...r})=>r);
  assert.match(check(previous,0),/LEGACY/);
  check(previous,2,'--require','recovery');
  check([{...previous[0],termination:'exception'}],1);
  check([...phases,legacy],2,'--require','recovery');
  for (const field of ['runId','workerInstance','restartedInstance'])
    assert.match(check(phases.map(r=>({...r,[field]:recovery[field]})),2,'--require','recovery'),/reused/);
  check(phases.map(r=>({...recovery,phase:r.phase})),2,'--require','recovery');
  check(phases.map(r=>({...r,workerPid:12,restartedPid:12})),0,'--require','recovery');
  const other = phases.map(r=>({...r,id:'history',expected:{undo:1},first:{undo:1},second:{undo:1}}));
  check([...phases,...other],0,'--require','recovery');
  const rotated = other.map((r,i)=>({...r,phase:phases[(i+1)%3].phase}));
  assert.match(check([...phases,...rotated],2,'--require','recovery'),/conflict/);
  for (const change of [{workerPid:95},{restartedPid:97},{workerInstance:'new-process'},
    {restartedInstance:'new-restart'},{runId:'renamed'}])
    assert.match(check([recovery,{...other[0],...change}],2),/conflict/);
  const chain = phases.map((row,i)=>i === 0 ? row : {...row,
    workerInstance:phases[i-1].restartedInstance,workerPid:phases[i-1].restartedPid});
  check(chain,0,'--require','recovery');
  check([...chain].reverse(),0,'--require','recovery');
  const loop = {...chain[2],restartedInstance:chain[0].workerInstance,restartedPid:chain[0].workerPid};
  assert.match(check([loop,...chain.slice(0,2)],2,'--require','recovery'),/cycle/);
  const reverse = other.map(r=>({...r,runId:'back-'+r.runId,workerInstance:r.restartedInstance,
    workerPid:r.restartedPid,restartedInstance:r.workerInstance,restartedPid:r.workerPid}));
  assert.match(check([...phases,...reverse],2,'--require','recovery'),/cycle/);
  const merge = {...other[1],restartedInstance:recovery.restartedInstance,restartedPid:recovery.restartedPid};
  assert.match(check([recovery,merge],2),/reused/);
  const next = {...other[1],workerInstance:recovery.restartedInstance,workerPid:recovery.restartedPid};
  check([recovery,next],0);
  assert.match(check([recovery,{...next,workerPid:99}],2),/conflicting PID/);
  check([{...recovery,workerInstance:undefined}],2);
  check([{...recovery,restartedPid:0}],1);
  for (const item of phases)
    check(phases.filter(r=>r!==item),2,'--require','recovery');
  check([{...recovery,id:'other'},...phases.slice(1)],2,'--require','recovery');
  check([{...valid[0], events:undefined}], 2);
  check([valid[0]], 2, '--require', 'focus');
  check([], 2);
  check([{kind:'unknown'}], 2);
});
