#!/usr/bin/env node
'use strict';
/**
 * bazi-engine 命令行入口（零依赖，面向 AI Agent 与终端开发者）
 *
 * 典型用法（AI Agent 推荐加 --json 直接读取结构化结果）：
 *   node engine/cli.js --solar 1990-05-15 --time 14:30 --gender 男 --place 成都 --json
 *   node engine/cli.js --lunar 1990-04-21 --time 14:30 --gender 男 --place 成都 --json
 *   node engine/cli.js --solar 1990-05-15 --shichen 未 --gender 女 --year 2026 --json
 */

const E = require('./engine.dist.js');

const HELP = [
  'bazi-engine CLI — 确定性四柱八字排盘与古籍断语引擎（零依赖）',
  '',
  '用法:',
  '  node engine/cli.js --solar YYYY-MM-DD --time HH:MM --gender 男|女 [选项]',
  '  node engine/cli.js --lunar YYYY-MM-DD [--leap] --time HH:MM --gender 男|女 [选项]',
  '',
  '参数:',
  '  --solar YYYY-MM-DD   阳历出生日期（与 --lunar 二选一）',
  '  --lunar YYYY-MM-DD   农历出生日期（1900-2099，配合 --leap 表示闰月）',
  '  --leap               农历闰月标记（仅与 --lunar 同用）',
  '  --time HH:MM         出生钟表时间（24 小时制，与 --shichen 二选一）',
  '  --shichen <地支>     按时辰排盘（子/丑/寅/卯/辰/巳/午/未/申/酉/戌/亥；跳过夏令时与真太阳时）',
  '  --gender 男|女       性别（亦支持 male/female/M/F）',
  '  --place <城市>       出生地（提供后默认启用真太阳时校正，含经度差与均时差）',
  '  --name <姓名>        姓名标记（默认：命主）',
  '  --year YYYY          附加指定年份流年分析（如 --year 2026）',
  '  --top N              断语摘要每类保留条数（默认：3）',
  '  --all-rules          在 --json 输出中附加全量命中规则（allRules）',
  '  --no-truesun         关闭真太阳时校正',
  '  --no-dst             关闭 1986-1991 中国夏令时自动校正',
  '  --json               输出紧凑 JSON（推荐 AI Agent 使用）',
  '  -h, --help           显示帮助',
].join('\n');

function parseArgs(argv) {
  const opts = {
    solar: null,
    lunar: null,
    leap: false,
    time: null,
    shichen: null,
    gender: null,
    place: '',
    name: '命主',
    year: null,
    top: 3,
    allRules: false,
    noTruesun: false,
    noDst: false,
    json: false,
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-h' || a === '--help') { opts.help = true; continue; }
    if (a === '--leap') { opts.leap = true; continue; }
    if (a === '--all-rules') { opts.allRules = true; continue; }
    if (a === '--no-truesun') { opts.noTruesun = true; continue; }
    if (a === '--no-dst') { opts.noDst = true; continue; }
    if (a === '--json') { opts.json = true; continue; }
    const next = () => {
      if (i + 1 >= argv.length) throw new Error('参数 ' + a + ' 缺少取值');
      return argv[++i];
    };
    if (a === '--solar') opts.solar = next();
    else if (a === '--lunar') opts.lunar = next();
    else if (a === '--time') opts.time = next();
    else if (a === '--shichen') opts.shichen = next();
    else if (a === '--gender') opts.gender = next();
    else if (a === '--place') opts.place = next();
    else if (a === '--name') opts.name = next();
    else if (a === '--year') opts.year = Number(next());
    else if (a === '--top') opts.top = Number(next());
    else throw new Error('未知参数: ' + a);
  }
  return opts;
}

function parseYmd(str, label) {
  const m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(String(str || '').trim());
  if (!m) throw new Error(label + ' 格式需为 YYYY-MM-DD，收到: ' + str);
  return { y: Number(m[1]), m: Number(m[2]), d: Number(m[3]) };
}

function parseHm(str) {
  const m = /^(\d{1,2}):(\d{1,2})$/.exec(String(str || '').trim());
  if (!m) throw new Error('--time 格式需为 HH:MM，收到: ' + str);
  return { hh: Number(m[1]), mm: Number(m[2]) };
}

function normGender(g) {
  const s = String(g || '').trim().toLowerCase();
  if (s === '男' || s === 'male' || s === 'm') return '男';
  if (s === '女' || s === 'female' || s === 'f') return '女';
  throw new Error('--gender 需为 男 或 女，收到: ' + g);
}

function buildLiuNian(ctx, year) {
  if (!Number.isInteger(year) || year < 1895 || year > 2100) {
    throw new Error('--year 需为 1895-2100 整数，收到: ' + year);
  }
  const gz = E.yearGZ(year, 6, 15, 12, 0);
  const g = gz[0], zhi = gz[1];
  const ten = E.tenGod(g, ctx.dmWx, ctx.dmYin);
  const wx = E.GAN_WX[g];
  const zhiWx = E.ZHI_WX[zhi];
  const xiJi = ctx.xiYong.indexOf(wx) >= 0 ? '喜用' : (ctx.jiYong.indexOf(wx) >= 0 ? '忌神' : '平');
  const zhiXiJi = ctx.xiYong.indexOf(zhiWx) >= 0 ? '喜用' : (ctx.jiYong.indexOf(zhiWx) >= 0 ? '忌神' : '平');
  const age = year - ctx.y + 1;
  const startAgeInt = ctx.dy ? Math.round(ctx.dy.startAge) : 0;
  let curDy = null;
  if (ctx.dy && Array.isArray(ctx.dy.steps)) {
    for (let i = 0; i < ctx.dy.steps.length; i++) {
      const sAge = startAgeInt + i * 10;
      if (age >= sAge && age < sAge + 10) {
        curDy = { gz: ctx.dy.steps[i], startAge: sAge, endAge: sAge + 9 };
        break;
      }
    }
  }
  const deep = E.analyzeLiuDeep(ctx, g, zhi, curDy ? curDy.gz : null);
  const cs = E.calcChangSheng(ctx.dayMaster, zhi);
  const pNames = ['年支', '月支', '日支', '时支'];
  const rels = [];
  ctx.pillars.forEach((p, idx) => {
    const pz = p[1];
    if (E.CHONG[zhi] === pz) rels.push(`与${pNames[idx]}${pz}六冲`);
    if (E.LIUHE[zhi] === pz) rels.push(`与${pNames[idx]}${pz}六合`);
  });
  return {
    year,
    age,
    gz,
    nayin: E.NAYIN[gz],
    tenGod: ten,
    ganWx: wx,
    ganXiJi: xiJi,
    zhiWx,
    zhiXiJi,
    changSheng: cs,
    changShengDesc: E.csLiuDesc(cs),
    kongWang: ctx.kongWang.indexOf(zhi) >= 0,
    dayun: curDy,
    tenDesc: E.liuTenDesc(ten, ctx, '流年天干'),
    relations: rels,
    relationDesc: E.liuRelDesc(rels),
    deep: deep.map(d => ({ type: d.type, title: d.title, text: d.text })),
  };
}

function formatRule(r) {
  return {
    id: r.id,
    category: r.category,
    confidence: r.confidence,
    conclusion: r.conclusion,
    source: r.source,
    suggestion: r.suggestion,
  };
}

function run(argv) {
  const opts = parseArgs(argv);
  if (opts.help || argv.length === 0) {
    console.log(HELP);
    return 0;
  }
  if ((opts.solar && opts.lunar) || (!opts.solar && !opts.lunar)) {
    throw new Error('请提供 --solar 或 --lunar（二者必选其一）');
  }
  if ((opts.time && opts.shichen) || (!opts.time && !opts.shichen)) {
    throw new Error('请提供 --time 或 --shichen（二者必选其一）');
  }
  if (!Number.isFinite(opts.top) || opts.top < 0) {
    throw new Error('--top 需为非负整数');
  }

  const gender = normGender(opts.gender);
  let y, m, d;
  let lunarInput = null;
  if (opts.lunar) {
    const ld = parseYmd(opts.lunar, '--lunar');
    const sol = E.lunarToSolar(ld.y, ld.m, ld.d, opts.leap);
    if (!sol) throw new Error('农历日期无效或超出范围（1900-2099）: ' + opts.lunar + (opts.leap ? '（闰月）' : ''));
    y = sol.y; m = sol.m; d = sol.d;
    lunarInput = { y: ld.y, m: ld.m, d: ld.d, leap: opts.leap };
  } else {
    const sd = parseYmd(opts.solar, '--solar');
    y = sd.y; m = sd.m; d = sd.d;
  }

  let hh, mm;
  const shichenMode = Boolean(opts.shichen);
  if (shichenMode) {
    const sc = String(opts.shichen).trim().replace(/时$/, '');
    if (!E.SHI_CHEN_MAP || E.SHI_CHEN_MAP[sc] === undefined) {
      throw new Error('--shichen 无效，应为十二地支之一（子/丑/寅/卯/辰/巳/午/未/申/酉/戌/亥），收到: ' + opts.shichen);
    }
    const scVal = E.SHI_CHEN_MAP[sc];
    hh = Array.isArray(scVal) ? scVal[0] : scVal;
    mm = Array.isArray(scVal) ? scVal[1] : 0;
  } else {
    const tm = parseHm(opts.time);
    hh = tm.hh; mm = tm.mm;
  }

  let dstApplied = false;
  let useY = y, useM = m, useD = d, useH = hh, useMin = mm;
  if (!shichenMode && !opts.noDst) {
    const dst = E.applyDst(y, m, d, hh, mm);
    if (dst && dst.dst) {
      dstApplied = true;
      useY = dst.y; useM = dst.m; useD = dst.d; useH = dst.hh; useMin = dst.mm;
    }
  }

  const useTruesun = (!shichenMode && !opts.noTruesun && Boolean(opts.place)) ? 'yes' : 'no';
  const ctx = E.paipan(opts.name, gender, useY, useM, useD, useH, useMin, opts.place, useTruesun);
  if (!ctx) {
    const err = E.getLastError();
    throw new Error(err ? (err.code + ': ' + err.message) : '排盘失败');
  }

  const warn = E.getLastWarning();
  const matched = E.matchRules(ctx);
  const summary = E.summarizeRules(matched, { perCat: opts.top, maxTotal: Math.max(opts.top * 8, 24) });
  const remedy = E.getRemedy(ctx.strength, ctx.five, ctx.avgFive, ctx.xiYong, ctx.monthZhi);

  const summaryCats = {};
  Object.keys(summary.categories).forEach(cat => {
    summaryCats[cat] = {
      total: summary.categories[cat].total,
      selected: summary.categories[cat].selected.map(formatRule),
    };
  });

  const payload = {
    ok: true,
    input: {
      name: opts.name,
      gender,
      solar: `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`,
      lunar: lunarInput,
      time: shichenMode ? null : `${String(hh).padStart(2, '0')}:${String(mm).padStart(2, '0')}`,
      shichen: shichenMode ? String(opts.shichen).trim().replace(/时$/, '') : null,
      place: opts.place || null,
      dstApplied,
      truesunRequested: useTruesun === 'yes',
    },
    solarInfo: ctx.solarInfo ? {
      found: ctx.solarInfo.found,
      lon: ctx.solarInfo.lon,
      lonDiffMin: ctx.solarInfo.lonDiffMin,
      eotMin: ctx.solarInfo.eotMin,
      diffMin: ctx.solarInfo.diffMin,
      correctedTime: ctx.solarInfo.found
        ? `${ctx.solarInfo.y}-${String(ctx.solarInfo.m).padStart(2, '0')}-${String(ctx.solarInfo.d).padStart(2, '0')} ${String(ctx.solarInfo.hh).padStart(2, '0')}:${String(ctx.solarInfo.mm).padStart(2, '0')}`
        : null,
    } : null,
    warning: warn || null,
    chart: {
      pillars: { year: ctx.yg, month: ctx.mg, day: ctx.dg, hour: ctx.hg },
      tens: { year: ctx.tens[0], month: ctx.tens[1], day: ctx.tens[2], hour: ctx.tens[3] },
      nayin: { year: E.NAYIN[ctx.yg], month: E.NAYIN[ctx.mg], day: E.NAYIN[ctx.dg], hour: E.NAYIN[ctx.hg] },
      changSheng: {
        year: E.calcChangSheng(ctx.dayMaster, ctx.yg[1]),
        month: E.calcChangSheng(ctx.dayMaster, ctx.mg[1]),
        day: E.calcChangSheng(ctx.dayMaster, ctx.dg[1]),
        hour: E.calcChangSheng(ctx.dayMaster, ctx.hg[1]),
      },
      dayMaster: ctx.dayMasterFull,
      dmWx: ctx.dmWx,
      strength: ctx.strength,
      helpRatio: Number((ctx.ratio * 100).toFixed(1)),
      pattern: ctx.pattern,
      special: ctx.special,
      specialDetail: ctx.specialDetail || null,
      five: ctx.five,
      xiYong: ctx.xiYong,
      jiYong: ctx.jiYong,
      kongWang: ctx.kongWang,
      sanShi: { taiYuan: ctx.taiYuan, mingGong: ctx.mingGong, shenGong: ctx.shenGong },
      shenSha: ctx.shenSha,
      dayun: {
        startAge: Number(ctx.dy.startAge.toFixed(2)),
        shun: ctx.dy.shun,
        valid: ctx.dy.valid,
        steps: ctx.dy.steps.map((gz, i) => ({
          gz,
          startAge: Math.round(ctx.dy.startAge) + i * 10,
          endAge: Math.round(ctx.dy.startAge) + i * 10 + 9,
        })),
      },
    },
    remedy,
    rulesSummary: {
      totalMatched: summary.totalMatched,
      totalSelected: summary.totalSelected,
      perCat: summary.perCat,
      categories: summaryCats,
      highlights: summary.highlights.map(formatRule),
    },
  };

  if (opts.year !== null) {
    payload.liunian = buildLiuNian(ctx, opts.year);
  }
  if (opts.allRules) {
    const all = {};
    Object.keys(matched).forEach(cat => { all[cat] = matched[cat].map(formatRule); });
    payload.allRules = all;
  }

  if (opts.json) {
    console.log(JSON.stringify(payload, null, 2));
  } else {
    const p = payload.chart;
    console.log(`=== 八字命盘：${opts.name}（${gender}）===`);
    console.log(`四柱：${p.pillars.year}  ${p.pillars.month}  ${p.pillars.day}  ${p.pillars.hour}`);
    console.log(`十神：${p.tens.year}  ${p.tens.month}  ${p.tens.day}  ${p.tens.hour}`);
    console.log(`日主：${p.dayMaster}（身${p.strength}，帮扶比 ${p.helpRatio}%）｜格局：${p.pattern || '普通格局'}${p.specialDetail ? '（' + p.specialDetail + '）' : ''}`);
    console.log(`喜用：${p.xiYong.join('、')}｜忌神：${p.jiYong.join('、')}｜旬空：${p.kongWang.join('')}`);
    if (payload.solarInfo && payload.solarInfo.found) {
      const s = payload.solarInfo;
      console.log(`真太阳时：${s.correctedTime}（经度 ${s.lon}°E，经度差 ${s.lonDiffMin} 分 + 均时差 ${s.eotMin} 分 = ${s.diffMin} 分）`);
    }
    if (payload.warning) {
      console.log(`提示：${payload.warning.message}`);
    }
    console.log(`大运：${p.dayun.startAge}岁起运（${p.dayun.shun ? '顺排' : '逆排'}）→ ${p.dayun.steps.map(x => x.startAge + '岁' + x.gz).join(' / ')}`);
    console.log(`断语摘要：共命中 ${summary.totalMatched} 条，精选 ${summary.totalSelected} 条（每类 Top ${summary.perCat}）`);
    summary.highlights.slice(0, 8).forEach(r => {
      console.log(`  [${r.category}|${r.confidence}] ${r.conclusion}（${r.source}）`);
    });
    if (payload.liunian) {
      const ln = payload.liunian;
      console.log(`流年 ${ln.year}（${ln.gz}，${ln.age}岁）：十神=${ln.tenGod}（${ln.ganXiJi}），长生=${ln.changSheng}${ln.dayun ? '，大运=' + ln.dayun.gz : ''}`);
    }
  }
  return 0;
}

if (require.main === module) {
  try {
    process.exit(run(process.argv.slice(2)));
  } catch (err) {
    const wantsJson = process.argv.indexOf('--json') >= 0;
    if (wantsJson) {
      console.log(JSON.stringify({ ok: false, error: err && err.message ? err.message : String(err) }));
    } else {
      console.error('[错误] ' + (err && err.message ? err.message : String(err)));
    }
    process.exit(1);
  }
}

module.exports = { run };
