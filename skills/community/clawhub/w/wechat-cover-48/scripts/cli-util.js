// Tiny CLI arg helpers shared by render.js and gallery.js.
const CONTENT_FLAGS = {
  title: 'title',
  highlight: 'highlight',
  subtitle: 'subtitle',
  eyebrow: 'eyebrow',
  meta: 'meta',
  'stat-label': 'statLabel',
  'stat-value': 'statValue',
  note: 'note',
  footer: 'footer',
  bars: 'bars',
};

const BOOLEAN_FLAGS = new Set(['help', 'list', 'no-demo']);

function parseArgs(argv) {
  const flags = {};
  const rest = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      let key = a.slice(2);
      let val;
      const eq = key.indexOf('=');
      if (eq >= 0) {
        val = key.slice(eq + 1);
        key = key.slice(0, eq);
      }
      if (val === undefined) {
        if (BOOLEAN_FLAGS.has(key)) val = true;
        else if (i + 1 < argv.length && !argv[i + 1].startsWith('--')) val = argv[++i];
        else val = true;
      }
      flags[key] = val;
    } else {
      rest.push(a);
    }
  }
  return { flags, rest };
}

function contentFromFlags(flags) {
  const out = {};
  for (const [flag, field] of Object.entries(CONTENT_FLAGS)) {
    if (flags[flag] !== undefined && flags[flag] !== true) out[field] = flags[flag];
  }
  return out;
}

function selectStyles(spec, styles) {
  if (!spec || spec === 'all') return styles.slice();
  const picked = [];
  for (const part of String(spec).split(',')) {
    const p = part.trim();
    if (!p) continue;
    const m = p.match(/^(\d+)\s*-\s*(\d+)$/);
    if (m) {
      const a = Number(m[1]);
      const b = Number(m[2]);
      for (let i = a; i <= b; i++) {
        const st = styles.find((s) => s.id === String(i).padStart(2, '0'));
        if (st && !picked.includes(st)) picked.push(st);
      }
    } else {
      const st = styles.find((s) => s.id === p.padStart(2, '0') || s.name === p || s.name.includes(p));
      if (!st) throw new Error(`未找到风格 "${p}"`);
      if (!picked.includes(st)) picked.push(st);
    }
  }
  return picked;
}

module.exports = { parseArgs, contentFromFlags, selectStyles };
