import {readFileSync} from 'node:fs';
import {isDeepStrictEqual as equal} from 'node:util';

const text = value => typeof value === 'string';
const key = value => text(value) && value.trim().length > 0;
const flag = value => typeof value === 'boolean';
const count = value => Number.isSafeInteger(value) && value >= 0;
const ids = value => Array.isArray(value) && value.every(key) && new Set(value).size === value.length;
const snapshot = value => value !== null && typeof value === 'object' && !Array.isArray(value) && Object.keys(value).length > 0;
const preview = s => snapshot(s) && (Object.hasOwn(s,'content') || Object.hasOwn(s,'image')) &&
  (s.error === null || text(s.error)) && flag(s.busy) && flag(s.enabled) && (s.focus === null || text(s.focus));
const outcomes = ['success','failure','finally','closed'];
const rect = value => Array.isArray(value) && value.length === 4 && value.every(Number.isFinite) &&
  value[0] < value[2] && value[1] < value[3];
const contains = ([l, t, r, b], [x, y, right, bottom]) => x >= l && y >= t && right <= r && bottom <= b;
const list = value => ids(value) && value.length > 0;
const nullable = validate => value => value === null || validate(value);
const oneOf = (...choices) => value => choices.includes(value);
const sameIds = (a, b) => equal(new Set(a), new Set(b));
const finite = Number.isFinite;
const measures = value => Array.isArray(value) && value.length > 0 && value.every(finite);
const results = value => snapshot(value) && Object.values(value).every(oneOf('success', 'skipped', 'failed', 'unknown', 'rolledBack'));

const rules = new Map([
  ['retryTrace', {
    fields: {sentAt: finite, checkedAt: nullable(finite), retriedAt: nullable(finite), outcome: oneOf('failed','unknown','success'),
      originalKey: nullable(key), retryKey: nullable(key)},
    check(s, fail) {
      if (s.retriedAt === null) return;
      if (s.checkedAt === null || s.checkedAt < s.sentAt || s.checkedAt > s.retriedAt || s.outcome !== 'failed')
        fail('retried before checking ambiguous outcome');
      if (s.originalKey !== s.retryKey) fail('changed idempotency key');
    },
  }],
  ['keyboard', {
    fields: {trigger: key, opened: text, next: key, arrowFocus: text, enterTarget: text, composingCalls: count, afterEscape: text},
    check(s, fail) {
      if (!key(s.opened) || s.next !== s.arrowFocus || s.next !== s.enterTarget || s.composingCalls || s.afterEscape !== s.trigger)
        fail('keyboard opening, navigation, activation or focus restoration failed');
    },
  }],
  ['status', {
    fields: {state: snapshot, atOpen: snapshot, inWindow: snapshot, focused: key, afterRefresh: text, before: rect, after: rect},
    check(s, fail) {
      if (!equal(s.state, s.atOpen) || !equal(s.state, s.inWindow)) fail('stale status or missing main window details');
      if (s.focused !== s.afterRefresh || !equal(s.before,s.after)) fail('status refresh moved focus or layout');
    },
  }],
  ['fallbackFocus', {
    fields: {removed: key, adjacent: ids, parent: key, focus: text},
    check(s, fail) {
      if (s.focus === s.removed || ![...s.adjacent, s.parent].includes(s.focus)) fail('lost focus after removing trigger');
    },
  }],
  ['motion', {
    fields: {normal: count, reduced: count, limit: count},
    check(s, fail) {
      if (s.reduced > s.limit || s.reduced > s.normal) fail('motion exceeds reduced-motion policy');
    },
  }],
  ['review', {
    fields: {host: text, steps: ids, expected: text, observed: text, unverified: ids, requested: flag, screenshots: ids},
    check(s, fail) {
      if (!key(s.host) || !s.steps.length || !key(s.expected) || !key(s.observed)) fail('incomplete review record');
      if (!s.requested && s.screenshots.length) fail('unrequested screenshots');
    },
  }],
  ['repository', {
    fields: {repo: v => key(v) && /^[\w.-]+\/[\w.-]+$/.test(v), href: text, name: text, icon: text},
    check(s, fail) {
      if (!s.icon.trim() || !s.name.trim()) fail('missing repository icon or accessible name');
      if (s.href.replace(/\/$/, '').toLowerCase() !== 'https://github.com/' + s.repo.toLowerCase())
        fail('wrong repository homepage');
    },
  }],
  ['path', {
    fields: {full: key, visible: text, expanded: text, copied: text},
    check(s, fail) {
      const file = s.full.split(/[\\/]/).at(-1);
      if (!file || !s.visible.includes(file)) fail('truncated filename');
      if (s.expanded !== s.full || s.copied !== s.full) fail('full path unavailable or copied incorrectly');
    },
  }],
  ['card', {
    fields: {childCalls: count, parentCalls: count},
    check(s, fail) {
      if (s.childCalls !== 1 || s.parentCalls) fail('nested action must fire only the child once');
    },
  }],
  ['theme', {
    fields: {tokens: snapshot, menu: snapshot, dialog: snapshot, controls: snapshot, selected: key, focused: text},
    check(s, fail) {
      for (const surface of ['menu', 'dialog', 'controls']) {
        for (const [token, value] of Object.entries(s[surface])) {
          if (!Object.hasOwn(s.tokens, token) || !equal(s.tokens[token], value)) fail(surface + ' mismatched token ' + token);
        }
      }
      if (!key(s.focused) || s.focused === s.selected) fail('no distinct keyboard focus on selected row');
    },
  }],
  ['scroll', {
    fields: {before: rect, after: rect, start: finite, wheel: finite, touch: finite, keyboard: finite},
    check(s, fail) {
      if (!equal(s.before, s.after)) fail('scroll indicator shifted content');
      for (const method of ['wheel', 'touch', 'keyboard'])
        if (s[method] === s.start) fail(method + ' did not scroll');
    },
  }],
  ['chrome', {
    fields: {host: oneOf('electron','tauri','wpf'), surface: text, interactive: text, blankMove: finite, controlMove: finite, actions: count},
    check(s, fail) {
      const modes = {electron: ['drag','no-drag'], tauri: ['drag','no-drag'], wpf: ['nonclient','client']};
      if (!equal([s.surface,s.interactive], modes[s.host])) fail('incorrect drag or hit-test regions');
      if (!s.blankMove || s.controlMove || s.actions !== 1) fail('window dragging interferes with interaction');
    },
  }],
  ['navigation', {
    fields: {page: key, collapsedPage: text, name: text, filter: text, returnedFilter: text, anchor: key, returnedAnchor: text, focus: key, returnedFocus: text},
    check(s, fail) {
      if (!key(s.name) || s.page !== s.collapsedPage) fail('collapsed navigation lost name or selection');
      if (s.filter !== s.returnedFilter || s.anchor !== s.returnedAnchor || s.focus !== s.returnedFocus) fail('return lost navigation state');
    },
  }],
  ['tray', {
    fields: {original: key, restored: text, visible: flag, minimized: flag, residentTasksAfterExit: count},
    check(s, fail) {
      if (s.original !== s.restored || !s.visible || s.minimized) fail('tray did not restore existing window');
      if (s.residentTasksAfterExit) fail('exit left resident tasks running');
    },
  }],
  ['activation', {
    fields: {original: ids, current: ids, permitted: flag, mouse: ids, keyboard: ids, assistive: ids, enabled: flag, after: flag},
    check(s, fail) {
      const available = s.permitted && s.original.length > 0 && s.original.every(id => s.current.includes(id));
      for (const method of ['mouse','keyboard','assistive'])
        if (!sameIds(s[method], available ? s.original : [])) fail(method + ' targeted stale or unauthorized items');
      if (s.enabled !== available || s.after !== available) fail('availability disagrees with current context');
    },
  }],
  ['shortcut', {
    fields: {original: text, entered: text, result: oneOf('cancel','clear','conflict','failure','success'), calls: count, bound: text, menu: text, conflict: text},
    check(s, fail) {
      const expected = s.result === 'clear' ? '' : s.result === 'success' ? s.entered : s.original;
      if (s.calls || s.bound !== expected || s.menu !== expected) fail('recording triggered command or lost binding/menu sync');
      if (s.result === 'conflict' && !key(s.conflict)) fail('missing conflict feedback');
    },
  }],
  ['validation', {
    fields: {fields: list, labels: ids, invalid: list, focus: text, before: snapshot, after: snapshot, commits: count},
    check(s, fail) {
      const first = s.fields.find(id => s.invalid.includes(id));
      if (!s.invalid.every(id => s.fields.includes(id))) throw Error('unknown invalid field');
      if (!sameIds(s.fields, s.labels)) fail('missing field label associations');
      if (s.focus !== first || !equal(s.before, s.after) || s.commits) fail('invalid form changed values, focused the wrong field or committed');
    },
  }],
  ['number', {
    fields: {min: finite, max: finite, step: v => finite(v) && v > 0, unit: text, inputUnit: text, value: nullable(finite), saved: nullable(finite)},
    check(s, fail) {
      if (s.min > s.max) throw Error('reversed numeric bounds');
      const n = (s.value - s.min) / s.step;
      const valid = s.value !== null && s.unit === s.inputUnit && s.value >= s.min && s.value <= s.max &&
        Math.abs(n - Math.round(n)) <= Number.EPSILON * 8 * Math.max(1, Math.abs(n));
      if (s.saved !== (valid ? s.value : null)) fail('incorrect numeric range, unit, step or value');
    },
  }],
  ['draft', {
    fields: {stored: snapshot, initial: snapshot, draft: snapshot, returned: snapshot, shared: ids, active: ids, validated: ids, writes: count},
    check(s, fail) {
      if (!equal(s.stored, s.initial) || !equal(s.draft, s.returned) || s.writes) fail('mode switch changed draft or persisted unexpectedly');
      if (!sameIds([...s.shared, ...s.active], s.validated)) fail('validation scope differs from shared and active fields');
    },
  }],
  ['conflict', {
    fields: {original: snapshot, edits: snapshot, latest: snapshot, resolved: ids, written: ids},
    check(s, fail) {
      for (const field of s.written) {
        if (!Object.hasOwn(s.edits, field)) fail('wrote unedited field ' + field);
        if (!equal(s.original[field], s.latest[field]) && !s.resolved.includes(field)) fail('unresolved external edit ' + field);
      }
    },
  }],
  ['systemToggle', {
    fields: {requested: flag, readback: nullable(flag), readAt: nullable(finite), successAt: nullable(finite)},
    check(s, fail) {
      if (s.successAt !== null && (s.readAt === null || s.successAt < s.readAt || s.readback !== s.requested))
        fail('reported success before matching system readback');
    },
  }],
  ['list', {
    fields: {before: list, after: list, selected: ids, restored: ids, focus: key, newFocus: text, anchor: key, newAnchor: text, syncReads: count},
    check(s, fail) {
      if (![...s.selected, s.focus, s.anchor].every(id => s.before.includes(id) && s.after.includes(id))) throw Error('test retained items only');
      if (!sameIds(s.selected, s.restored) || s.focus !== s.newFocus || s.anchor !== s.newAnchor) fail('refresh lost stable IDs');
      if (s.syncReads) fail('synchronous disk access during row evaluation');
    },
  }],
  ['request', {
    fields: {previous: count, next: count, cancelled: ids, oldTask: key, currentTask: key, oldImage: text, oldError: text},
    check(s, fail) {
      if (s.next <= s.previous || !s.cancelled.includes(s.oldTask) || s.cancelled.includes(s.currentTask)) fail('request ordering or cancellation scope');
      if (s.oldImage || s.oldError) fail('recycled row retained stale image or error');
    },
  }],
  ['highlight', {
    fields: {source: key, rendered: text, match: v => Array.isArray(v) && v.length === 2 && v.every(count), marked: text, markedStart: count, insertedElements: count, query: text, current: text},
    check(s, fail, legacy) {
      const [start, end] = s.match;
      const boundaries = new Set([...new Intl.Segmenter().segment(s.source)].map(part => part.index));
      boundaries.add(s.source.length);
      if (s.mode !== undefined && !['first','range'].includes(s.mode)) throw Error('unknown highlight mode');
      if (start >= end || !boundaries.has(start) || !boundaries.has(end) || s.source.slice(start,end) !== s.marked)
        return fail('highlight differs from original match');
      if (s.rendered !== s.source || s.insertedElements || s.query !== s.current)
        return fail('unsafe rendering or changed query');
      if (s.markedStart === undefined) return; // Oldest format, already classified as legacy.
      if (!key(s.query) || s.markedStart !== start) return fail('highlight differs from original match');
      if (s.marked === s.query && (s.mode === 'range' || s.source.indexOf(s.query) === start)) return;
      // Before mode existed, callers could choose a later or canonically equivalent match.
      if (s.mode === undefined && s.marked.normalize() === s.query.normalize())
        return legacy('recollect with explicit highlight mode and literal query');
      fail('highlight differs from original match');
    },
  }],
  ['cancelDrag', {
    fields: {reason: oneOf('escape','ambiguous','forbidden','belowThreshold'), before: list, after: ids, writes: count},
    check(s, fail) {
      if (s.writes || !equal(s.before,s.after)) fail('invalid or cancelled drag changed order');
    },
  }],
  ['emptyState', {
    fields: {librarySize: count, matches: count, error: text, visible: oneOf('empty','noMatch','failed'), actions: ids},
    check(s, fail) {
      const expected = s.error ? 'failed' : s.librarySize === 0 ? 'empty' : 'noMatch';
      if (!s.error && s.matches) throw Error('expected an empty result set');
      if (s.visible !== expected || !s.actions.includes({failed:'retry', empty:'firstStep', noMatch:'clear'}[expected])) fail('wrong empty/error state or recovery action');
    },
  }],
  ['progress', {
    fields: {done: count, total: nullable(count), percent: nullable(finite)},
    check(s, fail) {
      if (s.percent !== null && (!s.total || s.done > s.total || s.percent < 0 || s.percent > 100 ||
          Math.abs(s.percent - s.done / s.total * 100) > 0.5)) fail('percentage lacks a reliable denominator or disagrees with counts');
    },
  }],
  ['batch', {
    fields: {receipt: results, displayed: results, retried: ids, unresolved: ids, reconcile: ids},
    check(s, fail) {
      if (!equal(s.receipt,s.displayed)) fail('displayed result differs from receipt');
      if (s.retried.some(id => s.receipt[id] !== 'failed' || s.unresolved.includes(id))) fail('unsafe retry');
      const unknown = Object.keys(s.receipt).filter(id => s.receipt[id] === 'unknown');
      if (!sameIds(s.unresolved, unknown) || !unknown.every(id => s.reconcile.includes(id))) fail('unaccounted unknown outcome');
    },
  }],
  ['dialog', {
    fields: {destructive: list, focus: key, tabOrder: list, fromLast: text, fromFirst: text, layers: list, afterEscape: ids, workArea: rect, bounds: rect, action: rect},
    check(s, fail) {
      if (s.destructive.includes(s.focus) || !s.tabOrder.includes(s.focus)) fail('unsafe default focus');
      if (s.fromLast !== s.tabOrder[0] || s.fromFirst !== s.tabOrder.at(-1)) fail('keyboard focus escaped dialog');
      if (!equal(s.layers.slice(0,-1), s.afterEscape)) fail('Escape must close one layer');
      if (!contains(s.workArea,s.bounds) || !contains(s.bounds,s.action)) fail('dialog or action outside reachable area');
    },
  }],
  ['transition', {
    fields: {beforeReverse: measures, afterReverse: measures, requested: key, final: text, focusBefore: key, focusAfter: text},
    check(s, fail) {
      if (!equal(s.beforeReverse,s.afterReverse) || s.requested !== s.final) fail('transition jumped or stale completion changed state');
      if (s.focusBefore !== s.focusAfter) fail('asynchronous completion stole focus');
    },
  }],
  ['icon', {
    fields: {name: text, hover: text, focus: text, overTooltip: flag, afterEscape: flag},
    check(s, fail) {
      if (!key(s.name)) fail('missing accessible name');
      if (!key(s.hover)) fail('missing tooltip on hover');
      if (!key(s.focus)) fail('missing tooltip on keyboard focus');
      if (!s.overTooltip) fail('tooltip disappears when the pointer enters it');
      if (s.afterEscape) fail('tooltip remains visible after Escape');
    },
  }],
  ['command', {
    fields: {menu: flag, button: flag, shortcut: flag},
    check(s, fail) {
      if (s.menu !== s.button || s.menu !== s.shortcut)
        fail(`inconsistent availability: menu=${s.menu} button=${s.button} shortcut=${s.shortcut}`);
    },
  }],
  ['contextMenu', {
    fields: {selected: ids, clicked: key, targets: ids},
    check(s, fail) {
      const expected = s.selected.includes(s.clicked) ? s.selected : [s.clicked];
      if (!equal(new Set(expected), new Set(s.targets))) fail('context command targeted the wrong selection');
    },
  }],
  ['submission', {
    fields: {whileComposing: count, viaAuxiliaryButton: count, whilePending: count},
    check(s, fail) {
      if (s.whileComposing || s.viaAuxiliaryButton) fail('unintended form submission');
      if (s.whilePending !== 1) fail('expected one submission across repeated activation');
    },
  }],
  ['settings', {
    fields: {initialWrites: count, edits: snapshot, afterRead: snapshot, afterFailure: snapshot, latest: snapshot, reopened: snapshot},
    check(s, fail) {
      if (s.initialWrites) fail('initialization or readback wrote settings');
      for (const field of Object.keys(s.edits)) {
        if (!equal(s.afterRead[field], s.edits[field])) fail(`late read overwrote ${field}`);
        if (!equal(s.afterFailure[field], s.edits[field])) fail(`failed save lost ${field}`);
      }
      if (!equal(s.reopened, {...s.latest, ...s.edits})) fail('reopened settings differ from merged values');
    },
  }],
  ['staleResult', {
    fields: {outcome: oneOf(...outcomes), before: preview, after: preview},
    check(s, fail) {
      if (!equal(s.before, s.after)) fail('stale request changed current state');
    },
  }],
  ['reorder', {
    fields: {before: ids, selected: ids, moved: ids, keyboard: ids, afterFailure: ids, selectedAfterFailure: ids},
    check(s, fail) {
      const selected = new Set(s.selected);
      if (!selected.size || !s.selected.every(id => s.before.includes(id))) throw Error('select existing rows for reorder');
      if (!equal(new Set(s.before), new Set(s.moved)) || equal(s.before, s.moved)) fail('move must reorder the same rows');
      if (!equal(s.before.filter(id => selected.has(id)), s.moved.filter(id => selected.has(id)))) fail('relative selection order changed');
      if (!equal(s.keyboard, s.moved)) fail('keyboard and drag results differ');
      if (!equal(s.afterFailure, s.before) || !equal(new Set(s.selectedAfterFailure), selected)) fail('failed reorder lost order or selection');
    },
  }],
  ['retry', {
    fields: {failed: ids, retried: ids},
    check(s, fail) {
      const failed = new Set(s.failed);
      if (s.retried.some(id => !failed.has(id))) fail('retried an item without a confirmed failure');
    },
  }],
  ['overlay', {
    fields: {trigger: key, afterEscape: text, hitTestable: flag, focusable: flag},
    check(s, fail) {
      if (s.afterEscape !== s.trigger) fail('focus did not return to the trigger');
      if (s.hitTestable || s.focusable) fail('hidden overlay remains interactive');
    },
  }],
  ['window', {
    fields: {workArea: rect, title: rect, primary: rect},
    check(s, fail) {
      if (!contains(s.workArea, s.title)) fail('title outside work area');
      if (!contains(s.workArea, s.primary)) fail('primary action outside work area');
    },
  }],
]);

if (process.argv.length === 3 && process.argv[2] === '--list-kinds') {
  console.log([...rules.keys()].sort().join(','));
} else try {
  const [file, option, kinds] = process.argv.slice(2);
  const summary = process.argv.length === 4 && option === '--summary-json';
  if (!summary && process.argv.length !== 3 && !(process.argv.length === 5 && option === '--require'))
    throw Error('Usage: node check-controls.mjs <desktop-controls.json> [--require icon,command,... | --summary-json]');
  const required = new Set(kinds?.split(','));
  for (const kind of required) if (!rules.has(kind)) throw Error('unknown required kind ' + kind);
  const strict = new Set(required);
  const legacy = [];
  const seen = new Map();
  const samples = JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
  if (!Array.isArray(samples) || !samples.length) throw Error('Expected a non-empty array of control observations');
  for (const [index, sample] of samples.entries()) {
    const rule = rules.get(sample?.kind);
    if (!rule) throw Error(`[${index}] unknown kind, expected one of ${[...rules.keys()].join(', ')}`);
    if (!key(sample.id)) throw Error(`[${index}] needs a non-empty id`);
    const label = `[${index}] ${sample.id}`;
    const warnLegacy = reason => {
      const hint = 'LEGACY ' + label + ': ' + reason;
      if (strict.has(sample.kind)) throw Error(hint);
      legacy.push(hint);
      if (!summary) console.warn(hint);
    };
    let fields = rule.fields;
    const legacyStale = sample.kind === 'staleResult' && !Object.hasOwn(sample,'outcome');
    const legacyHit = sample.kind === 'highlight' && !Object.hasOwn(sample,'markedStart') && !Object.hasOwn(sample,'mode');
    if (legacyStale || legacyHit) {
      warnLegacy('recollect ' + (legacyStale ? 'outcome and full snapshots' : 'markedStart'));
      fields = legacyStale ? {before:snapshot,after:snapshot} : {...fields,markedStart:v=>v===undefined};
    }
    for (const [field, valid] of Object.entries(fields)) {
      if (!valid(sample[field])) throw Error(`${label} missing or invalid ${field}`);
    }
    if (strict.has('staleResult') && sample.kind === 'staleResult') {
      if (!seen.has(sample.id)) seen.set(sample.id,new Set());
      seen.get(sample.id).add(sample.outcome);
    }
    required.delete(sample.kind);
    rule.check(sample, message => {
      console.error(label, message);
      process.exitCode = 1;
    }, warnLegacy);
  }
  for (const [id,observed] of seen)
    for (const outcome of outcomes)
      if (!observed.has(outcome)) throw Error(id + ' missing staleResult outcome ' + outcome);
  if (required.size) throw Error('missing required observations: ' + [...required].join(', '));
  if (!process.exitCode) console.log(summary
    ? JSON.stringify({current:samples.length-legacy.length,legacy})
    : 'Checked ' + samples.length + ' control observations');
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
