import { chromium } from 'playwright';
import { readFileSync, realpathSync } from 'node:fs';
import { isAbsolute, relative, resolve, sep } from 'node:path';
import { pathToFileURL } from 'node:url';

function luminance(hex) {
  const [r,g,b] = hex.slice(1).match(/../g).map(pair => {
    const c = parseInt(pair,16)/255;
    return c <= 0.04045 ? c/12.92 : ((c+0.055)/1.055)**2.4;
  });
  return 0.2126*r + 0.7152*g + 0.0722*b;
}

// Runs in the page with scripts disabled. Limit claims to text on solid backgrounds.
function measureText() {
  const samples = [], unsupported = [];
  function rgb(value) {
    const channels = value.match(/^rgb\((\d+), (\d+), (\d+)\)$/);
    if (channels) return '#' + channels.slice(1).map(c => Number(c).toString(16).padStart(2, '0')).join('');
  }
  for (const element of [document.body, ...document.body.querySelectorAll('*')]) {
    if (!element.checkVisibility({opacityProperty: true, visibilityProperty: true}) ||
        ![...element.childNodes].some(n => n.nodeType === 3 && /[\p{L}\p{N}]/u.test(n.textContent))) continue;
    const style = getComputedStyle(element);
    const foreground = rgb(style.color);
    let background, complex = false;
    for (let e = element; e; e = e.parentElement) {
      const css = getComputedStyle(e);
      if (css.opacity !== '1' || css.filter !== 'none' || css.mixBlendMode !== 'normal') complex = true;
      if (background) continue;
      if (css.backgroundImage !== 'none') complex = true;
      if (css.backgroundColor !== 'rgba(0, 0, 0, 0)') {
        background = rgb(css.backgroundColor);
        if (!background) complex = true;
      }
    }
    const label = element.localName + (element.className ? '.' + element.className : '');
    if (complex || !foreground) {
      unsupported.push(label);
      continue;
    }
    const size = parseFloat(style.fontSize);
    const large = size >= 24 || (Number(style.fontWeight) >= 700 && size >= 14 * 96 / 72);
    samples.push({label, args: [large ? 'large' : 'text', foreground, background ?? '#ffffff']});
  }
  return {samples, unsupported};
}

export async function checkCardContrast(assets, sources) {
  if (!sources.length) throw Error('NO INPUT: expected local HTML files');
  const base = realpathSync(assets);
  const browser = await chromium.launch({executablePath: process.env.HTML_SHOT_EXECUTABLE || undefined});
  const origin = 'https://card.invalid';
  try {
    const page = await browser.newPage({javaScriptEnabled: false, serviceWorkers: 'block', viewport: {width: 1280, height: 640}});
    const missing = [];
    await page.route('**/*', route => {
      const request = route.request();
      const url = new URL(request.url());
      const type = request.resourceType();
      if (!['document', 'stylesheet'].includes(type)) return route.abort();
      try {
        if (url.origin !== origin) throw Error();
        const file = realpathSync(resolve(base, '.' + decodeURIComponent(url.pathname)));
        if (!file.startsWith(base + sep) || !(type === 'document' ? /\.html$/i : /\.css$/i).test(file)) throw Error();
        return route.fulfill({body: readFileSync(file), contentType: type === 'document' ? 'text/html; charset=utf-8' : 'text/css'});
      } catch {
        missing.push(url.pathname);
        return route.abort();
      }
    });
    let total = 0;
    for (const source of sources) {
      const local = relative(base,realpathSync(source));
      if (isAbsolute(local) || local.startsWith('..'+sep)) throw Error('HTML outside base directory');
      const name = local.split(sep).join('/');
      await page.goto(origin + '/' + name.split('/').map(encodeURIComponent).join('/'));
      if (missing.length) throw Error(name + ': cannot load local styles ' + missing.join(', '));
      const {samples, unsupported} = await page.evaluate(measureText);
      if (!samples.length) throw Error(name + ': NO INPUT for visible text contrast');
      if (unsupported.length) console.warn(name + ': manually review complex backgrounds', unsupported);
      for (const {label, args} of samples) {
        const [role,foreground,background] = args;
        const [a,b] = [foreground,background].map(luminance);
        const ratio = (Math.max(a,b)+0.05)/(Math.min(a,b)+0.05);
        const minimum = role === 'large' ? 3 : 4.5;
        if (ratio < minimum)
          throw Error(name+' '+label+' '+args.join(' ')+': Increase contrast '+ratio.toFixed(4)+' < '+minimum);
      }
      total += samples.length;
    }
    console.log('Card contrast:', total, 'text elements in', sources.length, 'HTML sources');
    return total;
  } finally { await browser.close(); }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try { await checkCardContrast(process.cwd(),process.argv.slice(2)); }
  catch (error) { console.error(error.message); process.exitCode = 1; }
}
