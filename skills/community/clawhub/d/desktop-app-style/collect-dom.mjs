import {parseArgs} from 'node:util';
import {pathToFileURL} from 'node:url';
import {existsSync, readFileSync} from 'node:fs';
import {setTimeout as delay} from 'node:timers/promises';
import {browser} from './chromium.mjs';

// This function runs inside the isolated test page. Pass selectors as data only.
function measure(kind, o) {
  const all = selector => [...document.querySelectorAll(selector)];
  const one = selector => {
    const found = all(selector);
    if (found.length !== 1) throw Error('Expected exactly one ' + selector);
    return found[0];
  };
  const rect = el => {
    const {left,top,right,bottom} = el.getBoundingClientRect();
    return [left,top,right,bottom];
  };
  const visible = el => el.checkVisibility({opacityProperty:true,visibilityProperty:true}) && el.getClientRects().length;
  const target = () => one(o.target);
  const optional = selector => all(selector).find(visible);
  const number = value => {
    if (value == null || !String(value).trim() || !Number.isFinite(Number(value))) throw Error('Missing numeric measurement');
    return Number(value);
  };
  const focus = () => document.activeElement?.id || '';
  const measures = {
    async validation() {
      const form = one(o.target || 'form');
      const inputs = () => [...form.elements].filter(el =>
        el.matches('input:not([type=hidden],[type=submit],[type=reset],[type=button]),textarea,select') && !el.disabled);
      const controls = inputs();
      const fields = controls.map(el=>el.id);
      const invalid = controls.filter(el=>el.matches(':invalid')).map(el=>el.id);
      if (!invalid.length || fields.includes('') || new Set(fields).size !== fields.length)
        throw Error('Expected invalid native form with unique field IDs');
      const labels = controls.filter(el=>[...el.labels].some(label=>label.innerText.trim())).map(el=>el.id);
      const snapshot = () => inputs().map(el => [el.id,el.value,el.checked,
        el.selectedOptions && [...el.selectedOptions].map(item=>item.value)]);
      const initial = JSON.stringify(snapshot());
      let commits = 0;
      form.addEventListener('submit',event=>{ commits++; event.preventDefault(); },true);
      form.requestSubmit();
      await new Promise(resolve=>setTimeout(resolve,Number(o.wait || 150)));
      if (!form.isConnected) throw Error('Form removed during measurement');
      // Only emit equality, never field values.
      return {fields,invalid,labels,focus:focus(),commits,before:{same:true},after:{same:JSON.stringify(snapshot())===initial}};
    },
    window() {
      const title = one(o.title || 'h1'), primary = one(o.primary || '[data-primary],button[type=submit]');
      if (!visible(title) || !visible(primary)) throw Error('Invisible title or action');
      return {workArea:[0,0,innerWidth,innerHeight],title:rect(title),primary:rect(primary)};
    },
    repository() {
      const a = one(o.target || 'a[href^="https://github.com/"]');
      const icon = [...a.querySelectorAll('svg,img')].find(el => visible(el) && (el.tagName !== 'IMG' || el.naturalWidth));
      return {repo:o.repo,href:a.href,icon:icon?.tagName || ''};
    },
    progress() {
      const el = one(o.target || 'progress,[role=progressbar]');
      const done = number(el.getAttribute('value') ?? el.getAttribute('aria-valuenow'));
      const total = el.getAttribute('max') ?? el.getAttribute('aria-valuemax');
      const label = one(o.percent || 'output').innerText.trim();
      const m = /^(-?\d+(?:\.\d+)?)\s*%$/.exec(label);
      if (label && !m) throw Error('Expected percentage output');
      return {done,total:total == null ? null : number(total),percent:m ? number(m[1]) : null};
    },
    number() {
      const el = one(o.target || 'input[type=number]');
      const saved = one(o.saved || 'output').innerText.trim();
      return {min:number(el.getAttribute('min')),max:number(el.getAttribute('max')),step:number(el.step || 1),
        unit:o.unit,inputUnit:el.dataset.unit ?? '',value:el.value === '' ? null : number(el.value),saved:saved === '' ? null : number(saved)};
    },
    highlight() {
      const el = target(), marks = el.querySelectorAll('mark');
      if (marks.length !== 1) throw Error('Expected one mark');
      const source = el.dataset.source, range = o['match-start'] !== undefined;
      const start = range ? Number(o['match-start']) : source.indexOf(o.query);
      if (!o.query || start < 0 || !source.startsWith(o.query,start)) throw Error('Expected literal query in data-source');
      const prefix = document.createRange();
      prefix.selectNodeContents(el);
      prefix.setEndBefore(marks[0]);
      return {mode:range ? 'range' : 'first',source,rendered:el.textContent,match:[start,start+o.query.length],marked:marks[0].textContent,
        markedStart:prefix.toString().length,
        insertedElements:el.querySelectorAll('*:not(mark)').length,query:o.query,current:one(o.search || 'input[type=search]').value};
    },
    duration() {
      const css = getComputedStyle(target());
      const ms = [css.transitionDuration,css.animationDuration].flatMap(d => d.split(',').map(s => parseFloat(s)*1000));
      return Math.ceil(Math.max(...ms));
    },
    contrast() {
      const el = target();
      if (!visible(el) || !el.innerText.trim()) throw Error('Expected visible text');
      const hex = color => {
        if (!/^rgb\(\d+, \d+, \d+\)$/.test(color)) throw Error('Expected opaque sRGB');
        return '#' + color.match(/\d+/g).map(n => (+n).toString(16).padStart(2,'0')).join('');
      };
      let background;
      for (let p = el; p; p = p.parentElement) {
        const c = getComputedStyle(p);
        if (c.opacity !== '1' || c.filter !== 'none' || c.mixBlendMode !== 'normal' || c.backgroundImage !== 'none')
          throw Error('Complex compositing requires pixel measurements');
        if (!background && c.backgroundColor !== 'rgba(0, 0, 0, 0)') background = hex(c.backgroundColor);
      }
      if (!background) throw Error('No opaque CSS background. Measure composited pixels in the target window.');
      return {role:o.role || 'text',foreground:hex(getComputedStyle(el).webkitTextFillColor),background};
    },
    resetScroll() {
      const el = target();
      el.focus({preventScroll:true});
      if (document.activeElement !== el) throw Error('Expected a focusable scroll surface');
      el.scrollTo({top:0,behavior:'instant'});
      return el.scrollTop;
    },
    offset() { return target().scrollTop; },
    content() { return rect(one(o.content)); },
    point() {
      const el = target();
      if (!visible(el)) throw Error('Invisible target');
      const [x,y,r,b] = rect(el);
      return {x:(x+r)/2,y:(y+b)/2};
    },
    tooltip() { return optional(o.tooltip || '[role=tooltip]')?.innerText || ''; },
    focus() { target().focus(); return focus(); },
    open() { return !!optional(o.overlay); },
    overlay() {
      const trigger = target().id;
      const nodes = all(o.overlay).flatMap(el => [el,...el.querySelectorAll('*')]);
      const afterEscape = focus();
      const hitTestable = nodes.some(el => {
        const [x,y,r,b] = rect(el);
        return el.contains(document.elementFromPoint((x+r)/2,(y+b)/2));
      });
      const focusable = nodes.some(el => { el.focus(); return document.activeElement === el; });
      return {trigger,afterEscape,hitTestable,focusable};
    },
    dialog() {
      const dialog = one(o.dialog || 'dialog[open]');
      const tabOrder = [...dialog.querySelectorAll('button,input,textarea,select,a[href],[tabindex]')]
        .filter(el => visible(el) && el.tabIndex >= 0 && !el.matches(':disabled,[inert] *'));
      if (tabOrder.some(el => el.tabIndex > 0)) throw Error('Positive tabindex requires a custom order');
      return {destructive:all(o.destructive).map(el => el.id),focus:focus(),tabOrder:tabOrder.map(el => el.id),
        layers:measures.layers(),workArea:[0,0,innerWidth,innerHeight],bounds:rect(dialog),action:rect(one(o.primary))};
    },
    layers() { return all(o.layers || 'dialog[open]').filter(visible).map(el => el.id); },
    active() { return focus(); },
    focusId() { document.getElementById(o.id).focus(); return focus(); },
  };
  return measures[kind]();
}

async function collect(send, url, kinds, options) {
  const rows = [];
  const evaluate = async expression => {
    const r = await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || 'Page measurement failed');
    return r.result.value;
  };
  const read = (kind, extra) => evaluate('(' + measure + ')(' + JSON.stringify(kind) + ',' + JSON.stringify({...options,...extra}) + ')');
  const wait = () => delay(Number(options.wait || 150));
  const move = (point,type = 'mouseMoved') => send('Input.dispatchMouseEvent',{type,...point,...(type === 'mouseMoved' ? {} : {button:'left',clickCount:1})});
  const key = async (key,shift = false) => {
    for (const type of ['rawKeyDown','keyUp']) await send('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:key === 'Escape' ? 27 : 9,modifiers:shift ? 8 : 0});
    await wait();
  };
  const axName = async selector => {
    const {root} = await send('DOM.getDocument');
    const {nodeId} = await send('DOM.querySelector',{nodeId:root.nodeId,selector});
    const {nodes} = await send('Accessibility.getPartialAXTree',{nodeId,fetchRelatives:false});
    return nodes[0]?.name?.value ?? '';
  };
  const motion = value => send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value}]});
  const scenarios = new Map(['window','contrast','progress','number','highlight','validation'].map(kind => [kind,() => read(kind)]));
  scenarios.set('scroll',async () => {
    const start = await read('resetScroll');
    const before = await read('content');
    const point = await read('point');
    await move(point);
    await wait();
    const after = await read('content');
    await send('Input.dispatchMouseEvent',{type:'mouseWheel',...point,deltaX:0,deltaY:80});
    await delay(350);
    const wheel = await read('offset');
    await send('Emulation.setTouchEmulationEnabled',{enabled:true});
    try {
      if (await read('resetScroll') !== start) throw Error('Cannot reset scroll');
      await delay(100);
      for (let dy=0;dy<=60;dy+=10) {
        await send('Input.dispatchTouchEvent',{type:dy ? 'touchMove':'touchStart',touchPoints:[{x:point.x,y:point.y-dy}]});
        await delay(40);
      }
      await delay(100);
      await send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
      await delay(200);
    } finally { await send('Emulation.setTouchEmulationEnabled',{enabled:false}); }
    await delay(350);
    const touch = await read('offset');
    if (await read('resetScroll') !== start) throw Error('Cannot reset scroll');
    for (const type of ['rawKeyDown','keyUp']) await send('Input.dispatchKeyEvent',{type,key:'PageDown',code:'PageDown',windowsVirtualKeyCode:34});
    await delay(350);
    return {start,before,after,wheel,touch,keyboard:await read('offset')};
  });
  scenarios.set('motion',async () => {
    const normal = await read('duration');
    await motion('reduce');
    await wait();
    return {normal,reduced:await read('duration'),limit:Number(options.limit)};
  });
  scenarios.set('repository',async () => ({...await read('repository'),name:await axName(options.target || 'a[href^="https://github.com/"]')}));
  scenarios.set('overlay',async () => {
    if (await read('open')) throw Error('Expected closed overlay');
    const point = await read('point');
    for (const type of ['mouseMoved','mousePressed','mouseReleased']) await move(point,type);
    await wait();
    if (!await read('open')) throw Error('Overlay never opened');
    await key('Escape');
    return read('overlay');
  });
  scenarios.set('icon',async () => {
    const name = await axName(options.target);
    await move(await read('point')); await wait();
    const hover = await read('tooltip');
    if (hover) await move(await read('point',{target:options.tooltip || '[role=tooltip]'}));
    await wait();
    const overTooltip = !!await read('tooltip');
    await move({x:-1,y:-1}); await key('Escape');
    if (await read('tooltip')) throw Error('Cannot isolate keyboard tooltip');
    await key('Tab');
    await read('focus'); await wait();
    const focus = await read('tooltip');
    await key('Escape');
    return {name,hover,overTooltip,focus,afterEscape:!!await read('tooltip')};
  });
  scenarios.set('dialog',async () => {
    const d = await read('dialog');
    await read('focusId',{id:d.tabOrder.at(-1)});
    await key('Tab');
    d.fromLast = await read('active');
    await read('focusId',{id:d.tabOrder[0]});
    await key('Tab',true);
    d.fromFirst = await read('active');
    await key('Escape');
    return {...d,afterEscape:await read('layers')};
  });
  await send('Emulation.setDeviceMetricsOverride',{width:Number(options.width || 1024),height:Number(options.height || 768),deviceScaleFactor:1,mobile:false});
  for (const kind of kinds) {
    if (!scenarios.has(kind)) throw Error('Unknown scenario ' + kind);
    await motion('no-preference');
    const {errorText} = await send('Page.navigate',{url});
    if (errorText) throw Error(errorText);
    const ready = 'document.readyState==="complete" && location.href!=="about:blank" && ' +
      (options.ready ? '!!document.querySelector(' + JSON.stringify(options.ready) + ')' : 'true');
    for (let i=0; !await evaluate(ready); i++) {
      if (i > 100) throw Error('Page not ready');
      await delay(50);
    }
    await evaluate('document.fonts.ready.then(()=>true)');
    await wait();
    rows.push({kind,id:options.target || kind,...await scenarios.get(kind)()});
  }
  return rows;
}

const required = {
  scroll:['target','content'], motion:['target','limit'], number:['unit'], highlight:['target','query'],
  icon:['target'], overlay:['target','overlay'], dialog:['primary','destructive'], contrast:['target'],
};
if (process.argv.length === 3 && process.argv[2] === '--help') {
  console.log([
    'Usage: node collect-dom.mjs <file-or-loopback-url> <kind,...> [options]',
    'Use unique selectors on a trusted test page. Collect contrast separately.',
    'Shared: --width --height --ready selector --wait ms. Optional --target overrides defaults.',
    ...Object.entries(required).map(([kind,keys]) => kind+' requires '+keys.map(k=>'--'+k).join(' ')),
    'window: --title --primary. progress: --percent. validation: form. repository: --repo owner/name.',
    'motion: limit in ms. number: --unit "" for unitless values, compare with data-unit, --saved selects persisted readback (default output).',
    'highlight: first literal in data-source or --match-start UTF-16 offset, one mark, --search selects the search input.',
    'scroll: focusable area and inner content. icon: --tooltip. overlay: closed initially, trigger needs id.',
    'dialog: --dialog and --layers in stacking order, focusable controls need ids. contrast: --role.',
  ].join('\n'));
} else try {
  const keys = 'target title primary width height wait ready repo limit percent unit saved query match-start search role tooltip overlay dialog layers destructive content';
  const {positionals:[file,kinds,...rest],values:o} = parseArgs({allowPositionals:true,options:Object.fromEntries(keys.split(' ').map(k => [k,{type:'string'}]))});
  if (!kinds || rest.length) throw Error('Usage: node collect-dom.mjs <file-or-loopback-url> <kind,...> [--target selector]');
  for (const kind of kinds.split(',')) {
    for (const option of required[kind] ?? [])
      if (o[option] === undefined || (option !== 'unit' && !o[option].trim()))
        throw Error(kind + ' requires --' + option);
  }
  function numeric(key, valid, expected) {
    if (o[key] !== undefined && (!o[key].trim() || !valid(Number(o[key]))))
      throw Error('Invalid --' + key + ', expected ' + expected);
  }
  numeric('wait', n=>Number.isFinite(n) && n >= 0 && n <= 2147483647, '0 to 2147483647 ms');
  for (const key of ['limit','match-start'])
    numeric(key, n=>Number.isSafeInteger(n) && n >= 0, 'a nonnegative integer');
  // CDP setDeviceMetricsOverride uses 0 to disable the override.
  for (const key of ['width','height'])
    numeric(key, n=>Number.isInteger(n) && n >= 1 && n <= 10000000, '1 to 10000000 whole pixels');
  if (kinds.split(',').includes('repository') && !o.repo && existsSync('package.json')) {
    const repo = JSON.parse(readFileSync('package.json','utf8')).repository;
    o.repo = (repo?.url || repo || '').match(/^(?:(?:git\+)?https:\/\/github\.com\/|git@github\.com:|github:)?([\w.-]+\/[\w.-]+?)(?:\.git)?\/?$/)?.[1];
  }
  const url = existsSync(file) ? pathToFileURL(file) : new URL(file);
  if (!existsSync(file) && (!['http:','https:'].includes(url.protocol) || !['127.0.0.1','localhost','[::1]'].includes(url.hostname)))
    throw Error('Expected local file or loopback URL');
  if (kinds.includes('contrast') && kinds !== 'contrast') throw Error('Collect contrast separately');
  console.log(JSON.stringify(await browser(send => collect(send,url.href,kinds.split(','),o))));
} catch (e) {
  console.error(e.message);
  process.exitCode = 2;
}
