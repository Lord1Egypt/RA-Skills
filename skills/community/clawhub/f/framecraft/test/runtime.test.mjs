// Runtime tests in a simulated page (jsdom). Run: npm install && npm test
// jsdom has no layout or rendering, so these test timing and values, not pixels.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const require = createRequire(import.meta.url);
const { JSDOM } = require('jsdom');
const here = path.dirname(fileURLToPath(import.meta.url));
const RUNTIME = readFileSync(path.join(here, '..', 'engine', 'runtime.js'), 'utf8');

function page(html) {
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    pretendToBeVisual: true,
    beforeParse(window) { window.eval(RUNTIME); },
  });
  return dom.window;
}
const near = (a, b, eps = 1e-3) => assert.ok(Math.abs(a - b) <= eps, `${a} is not close to ${b}`);

test('time strings', () => {
  const w = page('<html data-fps="30"><body></body></html>');
  near(w.fc.parseTime('1.5s'), 1.5);
  near(w.fc.parseTime('500ms'), 0.5);
  near(w.fc.parseTime('45f'), 1.5);
  near(w.fc.parseTime('1:02.5'), 62.5);
  near(w.fc.parseTime(2), 2);
});

test('clips show only inside their window, relative to their parent clip', async () => {
  const w = page(`<html data-duration="6"><body>
    <div id="a" data-start="1" data-dur="2"><p id="b" data-start="0.5" data-dur="1">hi</p></div>
    <div id="c" data-start="4"></div></body></html>`);
  await w.fc.__ready();
  const off = (id) => w.document.getElementById(id).hasAttribute('data-fc-off');
  await w.fc.__seek(0.5); assert.equal(off('a'), true);
  await w.fc.__seek(1.2); assert.equal(off('a'), false); assert.equal(off('b'), true);
  await w.fc.__seek(1.6); assert.equal(off('b'), false);
  await w.fc.__seek(2.6); assert.equal(off('b'), true);
  await w.fc.__seek(3.0); assert.equal(off('a'), true);
  await w.fc.__seek(5.0); assert.equal(off('c'), false);
  assert.equal(await w.fc.__duration(), 6);
});

test('scenes play one after another and transitions overlap them', async () => {
  const w = page(`<html><body><main data-scenes data-transition="fade 0.5">
    <section id="s1" data-dur="3"></section><section id="s2" data-dur="3"></section>
    <section id="s3" data-dur="2" data-transition="cut"></section></main></body></html>`);
  await w.fc.__ready();
  const c2 = w.fc.clip('#s2'), c3 = w.fc.clip('#s3');
  assert.deepEqual([c2.start, c2.end, c3.start, c3.end], [2.5, 5.5, 5.5, 7.5]);
  near(w.fc.__duration(), 7.5);
  await w.fc.__seek(2.75);
  const s1 = w.document.getElementById('s1'), s2 = w.document.getElementById('s2');
  assert.equal(s1.hasAttribute('data-fc-off'), false);
  assert.equal(s2.hasAttribute('data-fc-off'), false);
  near(Number(s2.style.opacity), 0.5, 0.01); // inOutCubic at the midpoint
});

test('tweens: from-to, implicit from, hold before start, stagger, ease', async () => {
  const w = page(`<html data-duration="4"><body><div id="box"></div><i class="d"></i><i class="d"></i><i class="d"></i>
    <script>
      fc.tween('#box', { opacity: [0, 1], x: [100, 0] }, { at: 1, dur: 1, ease: 'linear' });
      fc.tween('#box', { x: 300 }, { at: 2, dur: 1, ease: 'linear' });
      fc.tween('.d', { y: [50, 0] }, { at: 0, dur: 1, ease: 'linear', stagger: 0.5 });
    </script></body></html>`);
  await w.fc.__ready();
  const box = w.document.getElementById('box');
  await w.fc.__seek(0.5);
  assert.equal(box.style.opacity, '0');
  assert.equal(box.style.getPropertyValue('translate'), '100px 0px');
  await w.fc.__seek(1.5);
  near(Number(box.style.opacity), 0.5);
  assert.equal(box.style.getPropertyValue('translate'), '50px 0px');
  await w.fc.__seek(2.5);
  assert.equal(box.style.getPropertyValue('translate'), '150px 0px'); // from the end of the first tween
  await w.fc.__seek(3.5);
  assert.equal(box.style.getPropertyValue('translate'), '300px 0px');
  await w.fc.__seek(0.75);
  const ds = w.document.querySelectorAll('.d');
  assert.equal(ds[0].style.getPropertyValue('translate'), '0px 12.5px');
  assert.equal(ds[1].style.getPropertyValue('translate'), '0px 37.5px');
  assert.equal(ds[2].style.getPropertyValue('translate'), '0px 50px');
});

test('timeline positions: sequence, +=, <', async () => {
  const w = page(`<html><body><section id="s" data-start="2" data-dur="5"><b id="a"></b><b id="b"></b><b id="c"></b></section>
    <script>
      fc.timeline('#s')
        .tween('#a', { x: [0, 10] }, { dur: 1, ease: 'linear' })
        .tween('#b', { x: [0, 10] }, { at: '+=0.5', dur: 1, ease: 'linear' })
        .tween('#c', { x: [0, 10] }, { at: '<', dur: 1, ease: 'linear' });
    </script></body></html>`);
  await w.fc.__ready();
  await w.fc.__seek(2 + 1.5 + 0.5); // a done, b and c half way (they start at 1.5 s in the scene)
  const tr = (id) => w.document.getElementById(id).style.getPropertyValue('translate');
  assert.equal(tr('a'), '10px 0px');
  assert.equal(tr('b'), '5px 0px');
  assert.equal(tr('c'), '5px 0px');
});

test('data-in presets with split words, data-out at the clip end', async () => {
  const w = page(`<html><body><div id="clip" data-start="1" data-dur="4">
    <h1 id="t" data-split="words" data-in="rise 1 0 linear" data-stagger="0.5">Hello big world</h1>
    <p id="p" data-out="fade 1 _ linear">bye</p></div></body></html>`);
  await w.fc.__ready();
  const words = w.document.querySelectorAll('#t .fc-word');
  assert.equal(words.length, 3);
  assert.equal(w.document.getElementById('t').textContent, 'Hello big world');
  await w.fc.__seek(1.5);
  near(Number(words[0].style.opacity), 0.5);
  assert.equal(words[2].style.opacity, '0');
  await w.fc.__seek(4.5);
  near(Number(w.document.getElementById('p').style.opacity), 0.5);
});

test('counter, typewriter, virtual timers and seeded random', async () => {
  const w = page(`<html><body><span id="n" data-count="1250" data-count-dur="1" data-prefix="$">0</span>
    <span id="ty" data-type="0.1">abcdef</span><span id="tick">0</span><span id="r"></span>
    <script>
      let k = 0; setInterval(() => { document.getElementById('tick').textContent = ++k; }, 250);
      document.getElementById('r').textContent = Math.random().toFixed(6) + ' ' + Date.now();
    </script></body></html>`);
  await w.fc.__ready();
  await w.fc.__seek(1.2);
  assert.equal(w.document.getElementById('n').textContent, '$1,250');
  assert.equal(w.document.getElementById('ty').textContent, 'abcdef');
  assert.equal(w.document.getElementById('tick').textContent, '4');
  await w.fc.__seek(0.25);
  assert.equal(w.document.getElementById('ty').textContent, 'ab');
  const w2 = page(`<html><body><span id="r"></span><script>document.getElementById('r').textContent = Math.random().toFixed(6) + ' ' + Date.now();</script></body></html>`);
  assert.equal(w.document.getElementById('r').textContent, w2.document.getElementById('r').textContent);
});

test('onFrame gets scene-local time; media list for the mixer', async () => {
  const w = page(`<html><body><section id="s" data-start="3" data-dur="2"><audio src="a.mp3" data-volume="0.5" data-fade-out="1"></audio></section>
    <div id="out"></div><script>fc.onFrame('#s', (t) => { document.getElementById('out').textContent = t.toFixed(2); });</script></body></html>`);
  await w.fc.__ready();
  await w.fc.__seek(4.25);
  assert.equal(w.document.getElementById('out').textContent, '1.25');
  const m = w.fc.__media();
  assert.equal(m.length, 1);
  assert.equal(m[0].start, 3);
  assert.equal(m[0].end, 5);
  assert.equal(m[0].volume, 0.5);
});

test('easing names', () => {
  const w = page('<html><body></body></html>');
  for (const n of ['linear', 'outExpo', 'inOutSine', 'outBack(1.6)', 'inQuad', 'outElastic', 'outBounce', 'spring', 'cubic-bezier(.2,.8,.2,1)']) {
    const e = w.fc.ease(n);
    near(e(0), 0, 1e-6);
    near(e(1), 1, 1e-3);
  }
  assert.ok(w.fc.ease('outBack(1.6)')(0.6) > 1, 'back overshoots');
});

test('split keeps line breaks and markup; tweens take a list of selectors', async () => {
  const w = page(`<html><body><h1 id="t" data-split="words">One <b>two</b><br>three</h1><i id="a"></i><i id="b"></i>
    <script>fc.tween(['#a', '#b'], { x: [0, 10] }, { at: 0, dur: 1, ease: 'linear' });</script></body></html>`);
  await w.fc.__ready();
  const t = w.document.getElementById('t');
  assert.equal(t.querySelectorAll('.fc-word').length, 3);
  assert.equal(t.querySelectorAll('br').length, 1);
  assert.equal(t.querySelector('b .fc-word').textContent, 'two');
  await w.fc.__seek(0.5);
  assert.equal(w.document.getElementById('b').style.getPropertyValue('translate'), '5px 0px');
});
