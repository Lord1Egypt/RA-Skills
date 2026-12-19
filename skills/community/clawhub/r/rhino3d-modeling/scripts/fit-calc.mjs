#!/usr/bin/env node
// fit-calc: sizes for parts that fit together and for fasteners in 3D printed
// parts, with the Rhino steps that cut them. No dependencies.
//
//   node fit-calc.mjs fit 10 --fit removable [--process fdm|resin] [--given part|opening]
//   node fit-calc.mjs screw M3 [--process fdm|resin] [--plate 6]
//   node fit-calc.mjs screw "#6-32"
//   node fit-calc.mjs hex 5.7
//   node fit-calc.mjs fits
//   add --json to any of them for the raw numbers.
//
// The numbers match references/3d-printing-fits.md and references/fasteners.md.
// Change them there and here together.
//
// Other code can import the numbers: FITS, METRIC, INCH, and screwSizes(name, process),
// which returns what `screw <name> --json` prints. Importing prints nothing.

import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export const FITS = {
  // per side clearance in mm: [low, high, suggested]
  fdm: {
    press: [0, 0.05, 0],
    snug: [0.1, 0.15, 0.1],
    removable: [0.2, 0.2, 0.2],
    sliding: [0.3, 0.4, 0.35],
    'in-place': [0.4, 0.5, 0.45],
  },
  resin: {
    press: [0, 0.03, 0],
    snug: [0.05, 0.05, 0.05],
    removable: [0.05, 0.1, 0.075],
    sliding: [0.1, 0.15, 0.125],
    'in-place': [0.15, 0.25, 0.2],
  },
};

export const METRIC = {
  // clearance fine/medium/coarse, tap drill, thread-forming pilot (FDM) low/high,
  // nut across flats and height, socket head diameter and height, flat head diameter
  M2: { iso273: [2.2, 2.4, 2.6], tap: 1.6, pilot: [1.7, 1.8], nut: [4.0, 1.6], shcs: [3.8, 2.0], flat: null, insert: { name: 'M2 x 3', length: 3.0, od: 3.6, hole: 3.2 } },
  'M2.5': { iso273: [2.7, 2.9, 3.1], tap: 2.05, pilot: [2.2, 2.3], nut: [5.0, 2.0], shcs: [4.5, 2.5], flat: null, insert: null },
  M3: { iso273: [3.2, 3.4, 3.6], tap: 2.5, pilot: [2.6, 2.8], nut: [5.5, 2.4], shcs: [5.5, 3.0], flat: 6.72, insert: { name: 'M3 x 5.7', length: 5.7, od: 4.6, hole: 4.0 } },
  M4: { iso273: [4.3, 4.5, 4.8], tap: 3.3, pilot: [3.5, 3.7], nut: [7.0, 3.2], shcs: [7.0, 4.0], flat: 8.96, insert: { name: 'M4 x 8.1', length: 8.1, od: 6.3, hole: 5.7 } },
  M5: { iso273: [5.3, 5.5, 5.8], tap: 4.2, pilot: [4.4, 4.6], nut: [8.0, 4.7], shcs: [8.5, 5.0], flat: 11.2, insert: { name: 'M5 x 9.5', length: 9.5, od: 7.1, hole: 6.5 } },
  M6: { iso273: [6.4, 6.6, 7.0], tap: 5.0, pilot: null, nut: [10.0, 5.2], shcs: [10.0, 6.0], flat: 13.44, insert: null },
  M8: { iso273: [8.4, 9.0, 10.0], tap: 6.8, pilot: null, nut: [13.0, 6.8], shcs: [13.0, 8.0], flat: null, insert: null },
};

export const INCH = {
  // inches: major diameter, close fit, free fit, tap drill (75 percent, plastics)
  '#4-40': [0.112, 0.116, 0.1285, 0.089],
  '#6-32': [0.138, 0.144, 0.1495, 0.1065],
  '#8-32': [0.164, 0.1695, 0.177, 0.136],
  '#10-24': [0.19, 0.196, 0.201, 0.1495],
  '#10-32': [0.19, 0.196, 0.201, 0.159],
  '1/4-20': [0.25, 0.257, 0.266, 0.201],
};

const SQRT3 = Math.sqrt(3);
const WALL_AROUND_INSERT = 1.6;
const r3 = (x) => Math.round(x * 1000) / 1000;
const r2 = (x) => Math.round(x * 100) / 100;
const up = (x, step = 0.1) => Math.round(Math.ceil(x / step - 1e-9) * step * 1000) / 1000;

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const [k, v] = a.slice(2).split('=');
      out[k] = v ?? (argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true);
    } else out._.push(a);
  }
  return out;
}

function table(head, rows) {
  const line = (cells) => `| ${cells.join(' | ')} |`;
  return [line(head), line(head.map(() => '---')), ...rows.map(line)].join('\n');
}

function fail(msg) {
  console.error(`fit-calc: ${msg}`);
  process.exit(2);
}

function processOf(args) {
  const p = String(args.process ?? 'fdm').toLowerCase();
  if (!FITS[p]) fail(`unknown process "${p}"; use fdm or resin`);
  return p;
}

function fitCmd(args) {
  const size = Number(args._[1]);
  if (!(size > 0)) fail('give the nominal size: fit 10 --fit removable');
  const p = processOf(args);
  const fitName = String(args.fit ?? 'removable').toLowerCase();
  const range = FITS[p][fitName];
  if (!range) fail(`unknown fit "${fitName}"; use ${Object.keys(FITS[p]).join(', ')}`);
  const given = String(args.given ?? 'part');
  const sign = given === 'opening' ? -1 : 1;
  const [lo, hi, pick] = range;
  const sizeFor = (c) => r3(size + sign * 2 * c);
  const result = {
    process: p, fit: fitName, given, nominal: size,
    clearancePerSide: { low: lo, high: hi, suggested: pick },
    otherPart: { low: sizeFor(lo), high: sizeFor(hi), suggested: sizeFor(pick) },
  };
  if (args.json) return console.log(JSON.stringify(result, null, 2));
  const other = given === 'opening' ? 'part' : 'opening';
  console.log(`${p.toUpperCase()} ${fitName} fit, ${given} ${size} nominal, clearance per side ${lo} to ${hi} (suggested ${pick}).\n`);
  console.log(table(['Clearance per side', `${other} (diameter or width)`, `${other} radius`], [
    [`${lo}`, `${sizeFor(lo)}`, `${r3(sizeFor(lo) / 2)}`],
    [`${pick} (suggested)`, `${sizeFor(pick)}`, `${r3(sizeFor(pick) / 2)}`],
    [`${hi}`, `${sizeFor(hi)}`, `${r3(sizeFor(hi) / 2)}`],
  ]));
  const op = sign > 0 ? '+' : '-';
  console.log(`\nIn Rhino, at the suggested clearance: a round ${other} is a Circle or Cylinder of radius ${r3(sizeFor(pick) / 2)} (${r3(size / 2)} ${op} ${pick}); a slot ${other} is ${sizeFor(pick)} wide (${size} ${op} 2 * ${pick}).`);
  console.log('\nThe clearance goes on one part only. Note which part got it, and how much per side.');
}

// The sizes for a metric screw in a part made by process p (fdm or resin).
function metricSizes(name, p) {
  const d = METRIC[name];
  const [fine, medium, coarse] = d.iso273;
  const [af, nutH] = d.nut;
  const pocketAF = r2(af + 0.2);
  const pocketDepth = r2(nutH + 0.2);
  const [headD, headH] = d.shcs;
  const cb = [r2(headD + 1), r2(headH + 0.3)];
  const ins = d.insert && {
    ...d.insert,
    modelHole: r2(d.insert.hole + (p === 'fdm' ? 0.1 : 0)),
    depth: r2(d.insert.length + 1),
    boss: r2(d.insert.od + 2 * WALL_AROUND_INSERT),
    bossSuggested: up(d.insert.od + 2 * WALL_AROUND_INSERT, 0.5),
  };
  return {
    screw: name, process: p,
    clearance: { fine, medium, coarse, printed: medium },
    tapDrill: d.tap,
    threadFormingPilot: p === 'fdm' ? d.pilot : null,
    nutTrap: { nutAcrossFlats: af, nutHeight: nutH, pocketAcrossFlats: pocketAF, pocketDepth, hexagonRadius: r3(pocketAF / SQRT3) },
    counterbore: { headDiameter: headD, headHeight: headH, diameter: cb[0], depth: cb[1] },
    countersink: d.flat ? { headDiameter: d.flat, topDiameter: r2(d.flat + 0.4) } : null,
    heatSetInsert: ins || null,
  };
}

// The sizes for an inch screw, in inches.
function inchSizes(name) {
  const [major, close, free, tap] = INCH[name];
  return { screw: name, units: 'in', major, clearance: { close, free }, tapDrill: tap, threadFormingPilot: [r3(tap + 0.004), r3(tap + 0.008)] };
}

// A screw name as the metric table spells it: m3 is M3. An inch name is kept as written.
const metricName = (raw) => (raw.toUpperCase().startsWith('M') ? 'M' + raw.slice(1) : raw);

/**
 * Every size for one screw: what `screw <name> --json` prints.
 *
 * @param {string} name M2, M2.5, M3, M4, M5, M6, M8 (any case), or #4-40, #6-32, #8-32,
 *   #10-24, #10-32, 1/4-20
 * @param {string} [processName] fdm (the default) or resin; an inch screw ignores it
 * @returns {object} metric sizes in mm, or inch sizes with `units: 'in'`
 * @throws {RangeError} for a screw or a process the tables do not hold
 */
export function screwSizes(name, processName = 'fdm') {
  const raw = String(name ?? '');
  const metric = metricName(raw);
  if (METRIC[metric]) {
    const p = String(processName ?? 'fdm').toLowerCase();
    if (!FITS[p]) throw new RangeError(`unknown process "${p}"; use fdm or resin`);
    return metricSizes(metric, p);
  }
  if (INCH[raw]) return inchSizes(raw);
  throw new RangeError(`unknown screw "${raw}"; known: ${[...Object.keys(METRIC), ...Object.keys(INCH)].join(', ')}`);
}

function metricScrew(name, args) {
  const d = METRIC[name];
  const p = processOf(args);
  const plate = args.plate === undefined ? null : Number(args.plate);
  const result = metricSizes(name, p);
  if (args.json) return console.log(JSON.stringify(result, null, 2));
  const { fine, medium, coarse } = result.clearance;
  const { nutAcrossFlats: af, nutHeight: nutH, pocketAcrossFlats: pocketAF, pocketDepth } = result.nutTrap;
  const { headDiameter: headD, headHeight: headH } = result.counterbore;
  const cb = [result.counterbore.diameter, result.counterbore.depth];
  const ins = result.heatSetInsert;

  const rows = [
    ['Clearance hole (part the screw passes through)', `${result.clearance.printed}`, `ISO 273 fine ${fine} / medium ${medium} / coarse ${coarse}`],
    ['Tap drill', `${d.tap}`, 'for a tap'],
  ];
  if (d.pilot && p === 'fdm') rows.push(['Thread-forming screw pilot', `${d.pilot[0]} to ${d.pilot[1]}`, 'printed hole; maker chart wins']);
  rows.push(['Nut trap pocket, across flats', `${pocketAF}`, `nut ${af} + 0.2; hexagon radius ${r3(pocketAF / SQRT3)}`]);
  rows.push(['Nut trap pocket depth', `${pocketDepth}`, `nut ${nutH} + 0.2`]);
  rows.push(['Counterbore diameter x depth', `${cb[0]} x ${cb[1]}`, `socket head ${headD} x ${headH}`]);
  if (d.flat) rows.push(['Countersink top diameter (90 deg)', `${r2(d.flat + 0.4)}`, `flat head ${d.flat}`]);
  if (ins) {
    rows.push([`Heat-set insert ${ins.name}: hole`, `${ins.modelHole}`, `maker ${ins.hole}${p === 'fdm' ? ' + 0.1 for a printed vertical hole' : ''}`]);
    rows.push([`Heat-set insert ${ins.name}: blind depth`, `${ins.depth}`, `length ${ins.length} + 1`]);
    rows.push([`Heat-set insert ${ins.name}: boss diameter`, `${ins.bossSuggested}`, `at least ${ins.boss} = outer ${ins.od} + 2 x ${WALL_AROUND_INSERT}`]);
  }
  console.log(`${name} in a ${p.toUpperCase()} printed part (mm).\n`);
  console.log(table(['Feature', 'Model it at', 'From'], rows));

  const t = plate;
  const from = t === null ? '<top> + 0.5' : `z ${r2(t + 0.5)}`;
  const to = t === null ? `<top> - ${cb[1]}` : `z ${r2(t - cb[1])}`;
  console.log('\nIn Rhino, with the part lying on z = 0 (every cutter runs 0.5 mm past the faces it opens; finish with BooleanDifference):\n');
  console.log(`- Clearance hole: Cylinder, radius ${r3(result.clearance.printed / 2)}, from z -0.5 to 0.5 above the top face.`);
  console.log(`- Counterbore: Cylinder, radius ${r3(cb[0] / 2)}, from ${from} down to ${to}.`);
  console.log(`- Nut trap on the underside: Polygon, NumSides=6, Mode=Circumscribed, radius ${r3(pocketAF / 2)} (or Mode=Inscribed, radius ${r3(pocketAF / SQRT3)}), drawn at z -0.5; ExtrudeCrv, Solid=Yes, ${r2(pocketDepth + 0.5)} up.`);
  if (ins) console.log(`- Heat-set insert ${ins.name}: boss Cylinder, radius ${r3(ins.bossSuggested / 2)}, started 0.5 inside the face it grows from (BooleanUnion); hole Cylinder, radius ${r3(ins.modelHole / 2)}, from 0.5 above the boss top down ${r2(ins.depth + 0.5)}.`);
  if (t === null) console.log('\n(--plate <thickness> fills in <top>.)');
}

function inchScrew(name, args) {
  const result = inchSizes(name);
  if (args.json) return console.log(JSON.stringify(result, null, 2));
  const { tapDrill: tap, clearance: { close, free } } = result;
  console.log(`${name} (inches).\n`);
  console.log(table(['Feature', 'Model it at', 'From'], [
    ['Clearance hole, printed', `${free}`, `free fit; close ${close}`],
    ['Tap drill', `${tap}`, '75 percent thread'],
    ['Thread-forming pilot, printed', `${result.threadFormingPilot[0]} to ${result.threadFormingPilot[1]}`, 'tap drill + 0.004 to 0.008'],
  ]));
  console.log(`\nIn Rhino: a clearance hole is a Cylinder of radius ${free / 2} in, run a little past both faces, then BooleanDifference.`);
}

function screwCmd(args) {
  const raw = String(args._[1] ?? '');
  const name = metricName(raw);
  if (METRIC[name]) return metricScrew(name, args);
  if (INCH[raw]) return inchScrew(raw, args);
  fail(`unknown screw "${raw}"; known: ${[...Object.keys(METRIC), ...Object.keys(INCH)].join(', ')}`);
}

function hexCmd(args) {
  const af = Number(args._[1]);
  if (!(af > 0)) fail('give the across flats size: hex 5.7');
  const radius = r3(af / SQRT3);
  if (args.json) return console.log(JSON.stringify({ acrossFlats: af, radius, acrossCorners: r3(2 * radius) }));
  console.log(`Across flats ${af}: radius through the corners ${radius}, across corners ${r3(2 * radius)}.\nIn Rhino: Polygon, NumSides=6, Mode=Circumscribed, radius ${r3(af / 2)}; or Mode=Inscribed, radius ${radius}.`);
}

function fitsCmd(args) {
  if (args.json) return console.log(JSON.stringify(FITS, null, 2));
  for (const [p, fits] of Object.entries(FITS)) {
    console.log(`\n${p.toUpperCase()}, clearance per side (mm):\n`);
    console.log(table(['Fit', 'Range', 'Suggested'], Object.entries(fits).map(([k, [lo, hi, s]]) => [k, `${lo} to ${hi}`, `${s}`])));
  }
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  const cmd = args._[0];
  if (cmd === 'fit') fitCmd(args);
  else if (cmd === 'screw') screwCmd(args);
  else if (cmd === 'hex') hexCmd(args);
  else if (cmd === 'fits') fitsCmd(args);
  else {
    console.log('Usage:\n  fit-calc.mjs fit <size> [--fit press|snug|removable|sliding|in-place] [--process fdm|resin] [--given part|opening]\n  fit-calc.mjs screw <M2..M8 | #4-40 | #6-32 | #8-32 | #10-24 | #10-32 | 1/4-20> [--process fdm|resin] [--plate <thickness>]\n  fit-calc.mjs hex <across flats>\n  fit-calc.mjs fits\n  Add --json for raw numbers.');
    if (cmd) process.exit(2);
  }
}

// True when node was started with this file, and not when another file imports it. Both
// paths are followed to the real file, so a start through a link to the skill counts too.
function startedDirectly() {
  if (!process.argv[1]) return false;
  try {
    const same = (a, b) => (process.platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b);
    return same(realpathSync(process.argv[1]), realpathSync(fileURLToPath(import.meta.url)));
  } catch {
    return false;
  }
}

if (startedDirectly()) main();
