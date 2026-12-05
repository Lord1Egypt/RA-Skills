/**
 * 批次E 验收：确认版四法术 × 双手手势算法 × 以太粒子 合成。
 *
 * 断言点：
 *  1. 确认版法术类生效（ConfirmedSpellStage，而非旧 SpellStage）
 *  2. 四个法术各自的核心视觉对象存在且触发后可见
 *  3. 每个法术触发时以太粒子被染色（联动）且会回落
 *  4. 演示脚本自动施法链路仍然工作（手势 → 算法 → 法术）
 *  5. 守护神「聚形」参数在推进（uForm 0→1）
 *
 * 用法：node tools/verify-final.mjs
 */
import { createRequire } from 'node:module';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const require = createRequire(import.meta.url);
const puppeteer = require('/Users/yuan/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core');

const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const URL = process.argv[2] || 'http://127.0.0.1:8777/index.html?demo=1';
// 截图写入系统临时目录下的唯一子目录，避免固定路径覆盖与跨次运行串扰
const SHOT_DIR = mkdtempSync(join(tmpdir(), 'webmocap-verify-'));

const checks = [];
const check = (n, ok, d = '') => { checks.push([n, ok]); console.log(ok ? '  ✓' : '  ✗', n, d ? '— ' + d : ''); };

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  protocolTimeout: 120_000,
  args: ['--no-sandbox', '--enable-webgl', '--use-gl=angle', '--autoplay-policy=no-user-gesture-required', '--window-size=1440,900'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1440, height: 900 });
const errors = [];
page.on('pageerror', (e) => errors.push(String(e).slice(0, 300)));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 300)); });

await page.goto(URL, { waitUntil: 'networkidle2', timeout: 60000 });
await page.click('#btn-start');
await new Promise((r) => setTimeout(r, 1000));

/* ---- 1. 确认版法术生效 ---- */
console.log('\n[1] 确认版法术类');
const stageInfo = await page.evaluate(() => {
  const st = window.__app.spellStage;
  return {
    className: st.constructor.name,
    effects: Object.keys(st.effects),
    types: Object.values(st.effects).map((e) => e.constructor.name),
    aetherLinked: Object.values(st.effects).every((e) => e.aether === window.__app.aether),
  };
});
console.log('  ', JSON.stringify(stageInfo));
check('使用 ConfirmedSpellStage', stageInfo.className === 'ConfirmedSpellStage');
check('四法术齐全', stageInfo.effects.length === 4, stageInfo.effects.join(','));
check('都是确认版类（PatronusSummon 等）', stageInfo.types.includes('PatronusSummon') && stageInfo.types.includes('FireJet'));
check('全部注入了以太场', stageInfo.aetherLinked === true);

/* ---- 2. 四法术逐个触发 + 以太联动 ---- */
console.log('\n[2] 四法术逐个触发');
const origin = [0, 0.6, 0.5];
for (const [id, name, key] of [
  ['summon', '呼唤神卫', 'patronus'],
  ['blast', '发射爆破', 'blast'],
  ['weather', '屏幕内变天', 'weather'],
  ['fire', '发射火焰', 'fire'],
]) {
  await page.evaluate((sid, o) => {
    // 页面里 three 是 ESM import 的，不暴露 window.THREE；用 __app 暴露的向量构造
    const A = window.__app;
    const mk = A.makeVec || (A.makeVec = null);
    void mk;
    const v = new (Object.getPrototypeOf(A.camera.position).constructor)(o[0], o[1], o[2]);
    window.__app.spellStage.cast(sid, v, v.clone().set(0, 0.1, 1).normalize());
  }, id, origin);
  await new Promise((r) => setTimeout(r, 350));

  const s = await page.evaluate((sid) => {
    const st = window.__app.spellStage;
    const e = st.effects[sid];
    const a = window.__app.aether;
    return {
      active: e.active,
      visible: e.group.visible,
      children: e.group.children.length,
      aetherBright: '#' + a.material.uniforms.uColorBright.value.getHexString(),
    };
  }, id);
  console.log(`   ${name}:`, JSON.stringify(s));
  check(`${name} 触发后激活`, s.active === true);
  check(`${name} 有可见视觉对象`, s.visible === true && s.children > 0, `${s.children} 个子对象`);
  check(`${name} 联动以太染色`, s.aetherBright !== '#e0182c', s.aetherBright);
  await page.screenshot({ path: `${SHOT_DIR}/final-${id}.png` });
}

// 染色回落（法术持续时间各异，等最长 7s 的变天 + 回落时间）
await new Promise((r) => setTimeout(r, 9500));
const tintBack = await page.evaluate(() => '#' + window.__app.aether.material.uniforms.uColorBright.value.getHexString());
check('以太染色会回落到红色', tintBack === '#e0182c', tintBack);

/* ---- 3. 守护神聚形推进 ---- */
console.log('\n[3] 守护神聚形动画');
await page.evaluate(() => {
  const A = window.__app;
  const Vec = Object.getPrototypeOf(A.camera.position).constructor;
  const v = new Vec(0, 0.5, 0.5);
  window.__app.spellStage.cast('summon', v, new Vec(0, 0.1, 1));
});
// 注意：演示模式的手势算法也会自动施法并打断手动触发（SpellStage 同一时间只播一个），
// 所以采样窗口要短，并且断言「聚形发生过」而不是「一直保持」
await new Promise((r) => setTimeout(r, 200));
const form1 = await page.evaluate(() => window.__app.spellStage.effects.summon.stagMat.uniforms.uForm.value);
await new Promise((r) => setTimeout(r, 1000));
const form2 = await page.evaluate(() => window.__app.spellStage.effects.summon.stagMat.uniforms.uForm.value);
console.log(`   uForm: ${form1.toFixed(2)} → ${form2.toFixed(2)}`);
check('守护神从雾态聚形（uForm 上升且接近成形）', form2 > form1 && form2 > 0.6);

/* ---- 4. 自动施法链路（手势算法）---- */
console.log('\n[4] 双手手势自动施法');
// 等到演示脚本双手阶段自然触发
const autoSpells = await page.evaluate(() => new Promise((resolve) => {
  const seen = [];
  const t0 = performance.now();
  const tick = () => {
    const el = document.getElementById('cast-readout');
    if (el && !el.classList.contains('hidden')) {
      const name = document.getElementById('cast-spell').textContent.trim();
      if (name && name !== '—' && !seen.includes(name)) seen.push(name);
    }
    if (performance.now() - t0 > 14000 || seen.length >= 3) return resolve(seen);
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}));
console.log('   自动触发:', JSON.stringify(autoSpells));
check('手势算法自动施法 ≥ 2 种', (autoSpells || []).length >= 2, (autoSpells || []).join(','));

/* ---- 5. 无错误 ---- */
check('无页面错误（shader 全部编译通过）', errors.length === 0, errors.slice(0, 2).join(' | '));

console.log('\n=========== 结论 ===========');
for (const [n, ok] of checks) console.log(ok ? '  ✓' : '  ✗', n);
const pass = checks.every(([, ok]) => ok);
console.log(pass ? '\n✅ 批次E验收通过' : '\n❌ 批次E验收未通过');
await browser.close();
process.exit(pass ? 0 : 1);
