import {readFileSync} from 'node:fs';
import {win32} from 'node:path';
import {isDeepStrictEqual as same} from 'node:util';

const text = v => typeof v === 'string';
const id = v => text(v) && v.trim().length > 0;
const count = v => Number.isSafeInteger(v) && v >= 0;
const positive = v => Number.isFinite(v) && v > 0;
const flag = v => typeof v === 'boolean';
const list = v => Array.isArray(v) && v.every(id);
const nonempty = v => list(v) && v.length > 0;
const snapshot = v => v !== null && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length > 0;
const rect = v => Array.isArray(v) && v.length === 4 && v.every(Number.isFinite) && v[2] > v[0] && v[3] > v[1];
const inside = (a, b) => a[0] >= b[0] && a[1] >= b[1] && a[2] <= b[2] && a[3] <= b[3];
const size = a => [a[2] - a[0], a[3] - a[1]];
const windowsPath = value => id(value) && /^(?:[a-z]:[\\/]|\\\\[^\\]+\\[^\\]+)/i.test(value);
const near = (a, b) => a.every((v,i) => Math.abs(v - b[i]) <= 1);
const ordered = (events, ...required) => required.every((event,i) =>
  events.indexOf(event) > (i ? events.indexOf(required[i-1]) : -1));

const rules = new Map();
function rule(kind, fields, matches, message) {
  rules.set(kind, {fields, matches, message});
}

rule('smoke', {expected:nonempty, windows:snapshot, events:nonempty, registrations:count, forwarded:count},
  s => same(Object.keys(s.windows).sort(), [...s.expected].sort()) &&
    Object.values(s.windows).every(v => Array.isArray(v) && v.length === 2 && v.every(positive)) &&
    ordered(s.events,'isolate','services','layout','marker','exit') &&
    !s.events.some(e => ['mutex','production','startupUri'].includes(e)) && !s.registrations && !s.forwarded,
  'require isolated startup, exact window set and positive layouts before marker');
rule('pill', {width:positive, height:positive, radius:positive, borderAlign:id, textAlign:id},
  s => 2*s.radius <= s.height && 2*s.radius < s.width && s.borderAlign === 'Center' && s.textAlign === 'Center',
  'pill radius exceeds geometry or mixed-height row is not centered');
rule('layout', {area:rect,title:rect,action:rect,keyboardStops:nonempty,actionId:id,dpi:positive},
  s => inside(s.title,s.area) && inside(s.action,s.area) && s.keyboardStops.includes(s.actionId),
  'title and action must fit the work area and action must be keyboard reachable');
rule('anchor', {initial:rect,moved:rect,resized:rect,expected:rect,area:rect},
  s => !near(s.initial,s.moved) && near(size(s.initial),size(s.moved)) &&
    !near(size(s.moved),size(s.resized)) && near(s.resized,s.expected) &&
    [s.initial,s.moved,s.resized].every(r => inside(r,s.area)),
  'require actual displacement, size change and reanchoring inside one monitor');
rule('snap', {dwm:rect,zone:rect}, s => near(s.dwm,s.zone), 'visible frame does not match snap zone');
rule('chrome', {maxHit:id,restoreHit:id,dragHit:id,clicks:count,keyInvokes:count},
  s => s.maxHit === 'HTMAXBUTTON' && s.restoreHit === 'HTMAXBUTTON' && s.dragHit === 'HTCAPTION' &&
    s.clicks === 1 && s.keyInvokes === 1, 'check non-client hit tests and single activation');
rule('tray', {first:rect,settled:rect,area:rect,theme:id,paint:id,rtl:flag,submenuRtl:flag,timeoutMs:positive,crossThreadReads:count},
  s => inside(s.first,s.area) && same(s.first,s.settled) && s.theme === s.paint &&
    s.rtl === s.submenuRtl && !s.crossThreadReads, 'tray bounds, palette snapshot, dispatcher access or RTL mismatch');
rule('trayId', {normal:id,restart:id,otherPath:id,smoke:id,residentCalls:count},
  s => s.normal === s.restart && new Set([s.normal,s.otherPath,s.smoke]).size === 3 && s.residentCalls === 1,
  'unstable or shared tray identity, or resident icon lost after smoke');
rule('locale', {expectedFormat:id,formatted:id,rtl:flag,flow:id,language:id,expectedLanguage:id},
  s => s.expectedFormat === s.formatted && s.language === s.expectedLanguage &&
    s.flow === (s.rtl ? 'RightToLeft':'LeftToRight'), 'format, language or direction mismatch');
rule('theme', {preference:id,afterPreference:id,expected:id,current:id,newWindow:id,popup:id,subscriptionsAfterExit:count},
  s => s.preference === s.afterPreference && [s.current,s.newWindow,s.popup].every(v => v === s.expected) &&
    !s.subscriptionsAfterExit, 'system transition lost preference, theme or subscription cleanup');
rule('reopen', {closed:id,reopened:id,prior:id,restored:id,visible:flag,live:count},
  s => s.closed !== s.reopened && ['Normal','Maximized'].includes(s.prior) && s.prior === s.restored &&
    s.visible && s.live === 1, 'reused closed window, duplicate instance or failed minimize restore');
rule('panel', {events:nonempty,opacity:v => Array.isArray(v) && v.length > 0 && v.every(n => n >= 0 && n <= 1 && Number.isFinite(n))},
  s => ordered(s.events,'guard','show','input','switch','hide') &&
    s.opacity.at(-1) === 1 && s.opacity.every((v,i) => !i || v >= s.opacity[i-1]),
  'guarded panel hid too early or lost opacity before switching');
rule('activation', {attempts:count,limit:count,afterSwitch:count,afterClose:count,topmostBefore:flag,topmostAfter:flag},
  s => s.attempts > 0 && s.attempts <= s.limit && !s.afterSwitch && !s.afterClose && s.topmostBefore === s.topmostAfter,
  'activation retry exceeded bounds or changed persistent topmost state');
rule('instance', {forwarded:count,duplicateInitializations:count,takeoverInitializations:count,events:nonempty},
  s => s.forwarded === 1 && !s.duplicateInitializations && s.takeoverInitializations === 1 &&
    ordered(s.events,'oldExit','takeover'), 'duplicate startup or incorrect handover');
rule('index', {pending:id,failure:id,uiWaits:count,hookWaits:count},
  s => s.pending === 'loading' && s.failure === 'error' && !s.uiWaits && !s.hookWaits,
  'index hid an error, returned an early miss or blocked an input thread');
rule('exception', {logged:nonempty,unrecoverableHandled:count,recoverablePrompts:count},
  s => ['Dispatcher','AppDomain','TaskScheduler'].every(x => s.logged.includes(x)) &&
    !s.unrecoverableHandled && s.recoverablePrompts > 0, 'exception paths missing or unrecoverable exception suppressed');
rule('doubleClick', {button:id,selected:id,row:text,list:id,owner:text,submissions:count},
  s => s.submissions === Number(s.button === 'Left' && s.selected === s.row && s.list === s.owner),
  'only a left double click on the selected row of this list may submit');
rule('command', {mouse:count,keyboard:count,uia:count,raised:count,wrongSource:count,repeated:count,allowed:flag,enabled:flag},
  s => [s.mouse,s.keyboard,s.uia].every(n => n === 1) && !s.raised && !s.wrongSource && !s.repeated && s.allowed === s.enabled,
  'control-only command count or restored availability mismatch');
rule('focus', {expected:nonempty,tsv:id}, s => {
  const [header,...lines] = s.tsv.replace(/\r?\n$/, '').split(/\r?\n/);
  return header === 'index\tid' && lines.length === s.expected.length &&
    lines.every((line,i) => line === i + '\t' + s.expected[i]);
}, 'expected separate TSV header and observed keyboard sequence');
rule('hotkey', {flags:count,systemKey:id,recorded:id,target:id,calls:list,afterCancel:id,afterFailure:id,original:id,closed:flag},
  s => (s.flags & 0x4000) !== 0 && s.systemKey === s.recorded && same(s.calls,[s.target]) &&
    s.afterCancel === s.original && s.afterFailure === s.original && !s.closed,
  'check MOD_NOREPEAT, SystemKey, held-key target and rollback');
rule('hook', {without:nonempty,with:list,installed:count,uninstalled:count,injected:count,swallowed:count},
  s => same(s.without,s.with) && s.installed > 0 && s.installed === s.uninstalled && !s.injected && !s.swallowed,
  'observation hook altered input, was absent or leaked');
rule('shell', {allocated:count,freed:count,uiQueries:count,apartment:id,timeoutMs:positive,timeoutTitle:text},
  s => s.allocated > 0 && s.allocated === s.freed && !s.uiQueries && s.apartment === 'STA' && s.timeoutTitle === '',
  'check PIDL cleanup, STA and timed-out title');
rule('launch', {selected:id,launched:id,expected:snapshot,actual:snapshot,distinct:nonempty,retained:nonempty},
  s => s.selected === s.launched && same(s.expected,s.actual) && s.distinct.every(k => s.retained.includes(k)),
  'lost distinct launch behavior or changed target, arguments or working directory');
rule('transfer', {events:nonempty,original:snapshot,reloaded:snapshot},
  s => ordered(s.events,'save','readback','disableFailed','rollback','reload') && same(s.original,s.reloaded),
  'disable failed without verified save or rollback');
rule('confirmation', {approved:flag,frozen:snapshot,shown:snapshot,history:snapshot,writes:v => snapshot(v) || same(v,{})},
  s => same(s.shown,s.frozen) && same(s.writes,s.approved && same(s.history,s.frozen) ? s.frozen : {}),
  'confirmation scope changed, stale history used or wrong bytes written');
rule('cancel', {before:snapshot,after:snapshot,successes:count,exit:count,visible:flag},
  s => same(s.before,s.after) && !s.successes && !s.exit && !s.visible, 'cancel changed data, logged success or left helper open');
rule('scan', {kept:nonempty,expected:nonempty,failures:snapshot,complete:flag,visited:nonempty},
  s => s.expected.every(k => s.kept.includes(k)) && Object.values(s.failures).every(id) &&
    !s.complete && new Set(s.visited).size === s.visited.length, 'incomplete scan lost rows, reasons or repeated a directory');
rule('filter', {directories:nonempty,probes:nonempty,uiProbes:count},
  s => !s.uiProbes && same([...new Set(s.directories)].sort(),[...s.probes].sort()), 'probe each directory once off the UI thread');
rule('export', {readyAt:count,removedAt:count,deliveredAt:count},
  s => s.deliveredAt <= s.readyAt && s.readyAt <= s.removedAt, 'removed path before transfer completion or retention expiry');
rule('replace', {attempts:count,limit:count,prior:id,memory:id,disk:id,temporaryFiles:count,stage:id,hresult:id},
  s => s.attempts > 0 && s.attempts <= s.limit && s.prior === s.disk && s.prior === s.memory && !s.temporaryFiles,
  'failed replacement exceeded retry limit, leaked temp files or lost last commit');
rule('save', {prior:snapshot,edit:snapshot,reopened:snapshot,otherView:snapshot,initialWrites:count},
  s => !s.initialWrites && same({...s.prior,...s.edit},s.reopened) && same(s.reopened,s.otherView),
  'initialization wrote data or saved and displayed values differ');
rule('conflict', {draft:snapshot,visible:snapshot,newer:snapshot,disk:snapshot,pending:count,dispatcherErrors:count,warning:id,details:id},
  s => same(s.visible,s.draft) && same(s.newer,s.disk) && !s.pending && !s.dispatcherErrors,
  'lost draft or newer disk state, leaked callback or dispatcher exception');
rule('editor', {displayed:id,fallback:id,saved:id,executed:id,binding:snapshot,parentCancel:snapshot,diskCancel:snapshot},
  s => s.displayed !== s.fallback && s.saved === s.displayed && s.executed === s.displayed &&
    same(s.binding,s.parentCancel) && same(s.binding,s.diskCancel), 'target changed or cancel lost dynamic binding');
rule('rows', {expected:nonempty,reloaded:nonempty,execution:nonempty,parents:snapshot,reloadedParents:snapshot},
  s => same(s.expected,s.reloaded) && same(s.expected,s.execution) && same(s.parents,s.reloadedParents),
  'row order, parent links or execution order changed');
rule('recycle', {before:snapshot,after:snapshot,shortcut:id,invoked:id},
  s => same(s.before,s.after) && s.shortcut === s.invoked, 'recycled row or shortcut targets changed');
rule('host', {apartment:id,applicationIds:nonempty,dispatcherThreads:nonempty,events:nonempty},
  s => s.apartment === 'STA' && new Set(s.applicationIds).size === 1 && new Set(s.dispatcherThreads).size === 1 &&
    ordered(s.events,'pump','construct','interact','close','stop'), 'keep one live STA application and dispatcher');
rule('warning', {owner:id,editor:id,events:nonempty,errors:count,pending:count},
  s => s.owner === s.editor && ordered(s.events,'queue','save','dialog','close','return') &&
    !s.errors && !s.pending, 'modal callback escaped, leaked or closed the wrong dialog');
rule('retrySave', {draft:snapshot,afterFailure:snapshot,reopened:snapshot},
  s => same(s.draft,s.afterFailure) && same(s.draft,s.reopened), 'save failure or retry lost the draft');
const phases = ['beforeCommit','afterCommit','afterReceipt'];
const crashFields = {phase:id,termination:id,workerPid:count,restartedPid:count};
const instanceFields = {runId:id,workerInstance:id,restartedInstance:id};
rule('recovery', {expected:snapshot,first:snapshot,second:snapshot,pending:count},
  s => same(s.first,s.expected) && same(s.first,s.second) && !s.pending &&
    (!s.phase || (phases.includes(s.phase) && s.termination === 'kill' && s.workerPid > 0 && s.restartedPid > 0 &&
      (s.runId ? s.workerInstance !== s.restartedInstance : s.workerPid !== s.restartedPid))),
  'expected a terminated worker, independent restart and idempotent recovery');

function checkRecovery(s, label, strict, {recovered, executions, successor, predecessor, pids}) {
  const has = fields => Object.keys(fields).some(k=>Object.hasOwn(s,k));
  const current = has(instanceFields);
  const fields = current ? {...crashFields,...instanceFields} : has(crashFields) ? crashFields : {};
  for (const [key,valid] of Object.entries(fields))
    if (!valid(s[key])) throw Error(label + ': invalid ' + key);
  if (!current) {
    const hint = 'LEGACY ' + label + ': recollect runId, workerInstance and restartedInstance for each kill';
    if (strict) throw Error(hint);
    console.warn(hint);
    return;
  }
  if (!recovered.has(s.id)) recovered.set(s.id,{runs:new Set(),observed:new Set()});
  const {runs,observed} = recovered.get(s.id);
  if (runs.has(s.runId)) throw Error(label + ': reused recovery run');
  runs.add(s.runId);
  observed.add(s.phase);
  const {workerInstance:from,restartedInstance:to} = s;
  if (from === to) return; // The row rule reports this as a failed restart.
  const facts = [s.phase,s.termination,from,s.workerPid,to,s.restartedPid];
  if (executions.has(s.runId)) {
    if (!same(executions.get(s.runId),facts))
      throw Error(label + ': conflicting facts for reused recovery run ' + s.runId);
    return; // Another scenario observing the same execution.
  }
  if (successor.has(from) || predecessor.has(to))
    throw Error(label + ': conflicting runs reused a worker or restart');
  for (const [instance,pid] of [[from,s.workerPid],[to,s.restartedPid]]) {
    if (pids.has(instance) && pids.get(instance) !== pid) throw Error(label + ': conflicting PID for ' + instance);
    pids.set(instance,pid);
  }
  executions.set(s.runId,facts);
  successor.set(from,to);
  predecessor.set(to,from);
}

// Every process has at most one predecessor and one successor. Only cycles lack a root.
function checkChains({successor,predecessor}) {
  let remaining = successor.size;
  for (const start of successor.keys()) {
    if (predecessor.has(start)) continue;
    for (let p=start; successor.has(p); p=successor.get(p)) remaining--;
  }
  if (remaining) throw Error('cycle in recovery process history');
}

rule('shelf', {visible:flag,processes:count,rows:count},
  s => !s.visible && s.processes === 1 && !s.rows, 'empty shelf should hide without exit or retained rows');
rule('drop', {expected:snapshot,actual:snapshot},
  s => same(s.expected,s.actual), 'file tree, hashes, source state or business records differ after drop');
rule('shots', {layoutIds:list,imageIds:list,window:id,file:id,condition:id,expectedTheme:id,theme:id,preview:flag,cap:v => v === null || positive(v),minHeight:v => v === 0 || positive(v)},
  s => same(s.layoutIds,s.imageIds) && s.theme === s.expectedTheme && s.file.includes(s.window) && s.file.includes(s.condition) &&
    (s.preview ? s.cap !== null && s.cap >= s.minHeight : s.cap === null), 'wrong scene, record set, theme or height limit');
rule('clock', {stamps:v => Array.isArray(v) && v.length >= 2 && v.every(Number.isFinite),durations:v => Array.isArray(v) && v.every(Number.isFinite)},
  s => s.durations.length === s.stamps.length - 1 &&
    s.durations.every((d,i) => d >= 0 && Math.abs(s.stamps[i+1] - s.stamps[i] - d) < 1e-6),
  'serial timings must use differences of consecutive monotonic timestamps');
rule('comparison', {before:count,beforeFailures:count,after:count,afterFailures:count,environment:id},
  s => s.beforeFailures > 0 && s.beforeFailures <= s.before && s.after > 0 && s.afterFailures <= s.after,
  'invalid counts or no reproduction in control group, cannot claim a fix');
rule('portable', {exe:windowsPath,config:windowsPath,startupExe:windowsPath}, s => {
  const folder = win32.dirname(s.exe);
  return folder !== win32.parse(folder).root && !win32.relative(folder,win32.dirname(s.config)) &&
    !win32.relative(s.exe,s.startupExe);
}, 'portable sibling configuration or startup target resolved to the wrong location');
rule('helper', {parentData:windowsPath,childData:windowsPath,events:nonempty,exit:count,extraArguments:list},
  s => !win32.relative(s.parentData,s.childData) && !s.extraArguments.length && !s.exit &&
    ordered(s.events,'validate','paths','services','pump','confirm','exit'),
  'helper did not isolate arguments and data before initialization or failed to exit');
rule('overlayInit', {production:nonempty,harness:nonempty,registrations:count},
  s => [s.production,s.harness].every(events => ordered(events,'disableGhosting','createOverlay')) && !s.registrations,
  'opt-in ghosting policy must precede overlay creation in both hosts');
rule('dpi', {awareness:id,workPixels:positive,dpi:positive,capDip:positive,designMax:positive},
  s => s.awareness === 'PerMonitorV2' && Math.abs(Math.min(s.workPixels*96/s.dpi,s.designMax)-s.capDip) <= 96/s.dpi,
  'incorrect HWND awareness or work area cap in DIPs');
rule('wrap', {viewport:rect,button:rect,hint:rect,available:positive,trim:flag,minWidth:count},
  s => inside(s.button,s.viewport) && inside(s.hint,s.viewport) &&
    (s.button[2] <= s.hint[0] || s.hint[2] <= s.button[0] || s.button[3] <= s.hint[1] || s.hint[3] <= s.button[1]) &&
    (!s.trim || s.minWidth <= s.available), 'overlap, clipping or trimming outside the available width');
rule('nonmodal', {draftBefore:snapshot,reopened:snapshot,events:nonempty,writes:count},
  s => same(s.draftBefore,s.reopened) && !s.writes && ordered(s.events,'innerEscape','dismissInner','outerEscape','dismissWindow'),
  'non-modal cancel did not dismiss layers in order or discard the draft');
rule('mutex', {owner:id,releasedBy:id,events:nonempty},
  s => s.owner === s.releasedBy && ordered(s.events,'abandoned','recover','access','cleanup','release'),
  'abandoned mutex recovery or ownership violation');
rule('prelayout', {window:id,prepared:id,contentSize:rect,events:nonempty,sideEffects:count},
  s => s.window === s.prepared && !s.sideEffects && ordered(s.events,'measure','arrange','firstShow'),
  'prelayout measured the wrong instance or ran after first show');
rule('icon', {thread:id,apartment:id,acquired:count,destroyed:count,frozen:flag,lateWrites:count,queries:count},
  s => s.thread !== 'UI' && ['STA','MTA'].includes(s.apartment) && s.acquired > 0 && s.acquired === s.destroyed &&
    s.frozen && !s.lateWrites && s.queries === 2, 'expected miss, success, cache hit and safe handle lifetime');
rule('timing', {opened:count,query:count,bind:count,layout:count,sampled:count,items:count,containers:count,
  refreshes:count,scrollBefore:count,scrollAfter:count},
  s => s.opened <= s.query && s.query <= s.bind && s.bind <= s.layout && s.layout <= s.sampled &&
    s.containers <= s.items && s.scrollBefore === s.scrollAfter,
  'invalid stage order or container counting changed the viewport');
rule('probe', {pid:count,observedPid:count,control:id,observedControl:id,visible:flag,boundsApi:id},
  s => s.pid > 0 && s.pid === s.observedPid && s.control === s.observedControl && s.visible &&
    s.boundsApi === 'DWMWA_EXTENDED_FRAME_BOUNDS', 'wrong process, UIA control or visible DWM frame');

if (process.argv.length === 3 && process.argv[2] === '--list-kinds') {
  console.log([...rules.keys()].sort().join(','));
} else try {
  const [file, option, kinds] = process.argv.slice(2);
  if (!file || (process.argv.length !== 3 && !(process.argv.length === 5 && option === '--require' && kinds)))
    throw Error('Usage: node check-observations.mjs <records.json> [--require kind,kind]');
  const samples = JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
  if (!Array.isArray(samples) || !samples.length) throw Error('expected nonempty observation array');
  const missing = new Set(kinds?.split(',') ?? []);
  for (const kind of missing) if (!rules.has(kind)) throw Error('unknown required kind ' + kind);
  const requireRecovery = missing.has('recovery');
  const recovery = {recovered:new Map(), executions:new Map(), successor:new Map(), predecessor:new Map(), pids:new Map()};
  for (const [i,s] of samples.entries()) {
    const spec = rules.get(s?.kind);
    if (!spec || !id(s.id)) throw Error(`[${i}] expected known kind and scenario id`);
    const label = `[${i}] ${s.kind} ${s.id}`;
    for (const [key,valid] of Object.entries(spec.fields))
      if (!valid(s[key])) throw Error(label + ': invalid ' + key);
    if (s.kind === 'recovery') checkRecovery(s,label,requireRecovery,recovery);
    if (!spec.matches(s)) {
      console.error(label + ': ' + spec.message);
      process.exitCode = 1;
    }
    missing.delete(s.kind);
  }
  checkChains(recovery);
  if (requireRecovery) for (const [scenario,{observed}] of recovery.recovered)
    for (const phase of phases)
      if (!observed.has(phase)) throw Error(scenario + ' missing recovery phase ' + phase);
  if (missing.size) throw Error('missing observations: ' + [...missing].join(', '));
  if (!process.exitCode) console.log('Checked ' + samples.length + ' WPF observations');
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
