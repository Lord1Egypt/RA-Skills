(function () {
  // 渲染源码按职责平铺在 template/*.js；build.py 会按文件名顺序拼到下面这个占位处。
  /* Novel Atlas viewer · 数据、截断、颜色与公共小工具
   职责：FULL_D / D / 阅读进度 / 调色板 / 实体索引 */
  const FULL_D = window.ATLAS_DATA;
  if (!FULL_D) {
    document.body.innerHTML = '<p style="padding:40px">未找到数据文件 data.js</p>';
    return;
  }

  /* ================= 读者进度 ================= */
  function maxChapter(data) {
    return Math.max(
      ...(data.chapters || []).map(c => c.ch),
      ((data.meta.coverage || {}).chapters_done) || 0,
      1
    );
  }
  function titleKey(data) {
    return 'novel-atlas.cutoff.' + (data.meta.title || 'untitled');
  }
  function readCutoff(data) {
    const max = maxChapter(data);
    let value = null;
    try { value = localStorage.getItem(titleKey(data)); } catch (e) {}
    let q = new URLSearchParams(location.search).get('cutoff');
    if (q === null || q === '') {
      // 兼容 #cutoff-349 / #cutoff=349 这类旧地址
      const m = String(location.hash || '').match(/cutoff[-=](\d+)/);
      if (m) q = m[1];
    }
    if (q !== null && q !== '') value = Number(q);
    value = Number(value);
    if (!Number.isFinite(value) || value <= 0) value = max;
    return Math.max(1, Math.min(Math.round(value), max));
  }
  /* 按章取安全简介：desc_safe / desc_by_ch 优先，老数据标 unbounded 由 UI 打标 */
  function textAt(item, field, c) {
    const by = item[field + '_by_ch'];
    if (by && typeof by === 'object') {
      const keys = Object.keys(by).map(Number)
        .filter(n => Number.isFinite(n) && n > 0 && n <= c).sort((a, b) => a - b);
      if (keys.length) return { value: by[String(keys[keys.length - 1])], state: 'safe' };
    }
    if (item[field + '_safe'] != null) return { value: item[field + '_safe'], state: 'safe' };
    if (field in item) return { value: item[field], state: 'unbounded' };
    return { value: undefined, state: 'safe' };
  }
  function safeCopy(item, c) {
    const x = JSON.parse(JSON.stringify(item));
    if (x._structure_only) return x;
    const flags = {};
    ['desc', 'attrs'].forEach(field => {
      const hit = textAt(item, field, c);
      if (hit.value !== undefined) x[field] = hit.value;
      flags[field] = hit.state;
    });
    x._text_safety = flags;
    if (x.lore_by_ch && typeof x.lore_by_ch === 'object') {
      x.lore_by_ch = Object.fromEntries(
        Object.entries(x.lore_by_ch).filter(([k]) => Number(k) <= c));
    }
    return x;
  }
  function cutForReader(full, cutoff) {
    const copy = JSON.parse(JSON.stringify(full));
    const c = Math.max(1, Math.min(cutoff, maxChapter(full)));
    const meta = full.meta || {};
    const done = (meta.coverage && meta.coverage.chapters_done) || maxChapter(full);
    const visibleEntity = e => typeof e.first_ch === 'number' && e.first_ch > 0 && e.first_ch <= c;
    const entityIds = new Set((full.entities || []).filter(visibleEntity).map(e => e.id));

    copy.entities = (full.entities || []).filter(visibleEntity).map(e => {
      const x = safeCopy(e, c);
      x.power_history = (x.power_history || []).filter(p => typeof p.ch === 'number' && p.ch <= c);
      if (typeof x.last_ch === 'number' && x.last_ch > c) x.last_ch = null;
      return x;
    });
    copy.relations = (full.relations || []).filter(r =>
      typeof r.first_ch !== 'number' || (r.first_ch <= c && entityIds.has(r.s) && entityIds.has(r.t)));
    copy.chapters = (full.chapters || []).filter(ch => ch.ch <= c).map(ch => {
      const x = JSON.parse(JSON.stringify(ch));
      x.battles = (x.battles || []).filter(b => entityIds.has(b.a) && entityIds.has(b.b));
      return x;
    });

    copy.foreshadows = (full.foreshadows || []).filter(f =>
      typeof f.plant_ch === 'number' && f.plant_ch <= c).map(f => {
      const x = JSON.parse(JSON.stringify(f));
      if (typeof x.payoff_ch === 'number' && x.payoff_ch > c) {
        x.payoff_ch = null; x.payoff_evidence = null;
      }
      if (typeof x.last_mention_ch === 'number' && x.last_mention_ch > c) x.last_mention_ch = null;
      return x;
    });

    copy.knowledge = (full.knowledge || []).filter(k => {
      const truth = typeof k.truth_ch === 'number' ? k.truth_ch : 0;
      const known = typeof k.reader_known_ch === 'number' ? k.reader_known_ch : truth;
      return truth > 0 && truth <= c && known <= c;
    }).map(k => {
      const x = JSON.parse(JSON.stringify(k));
      x.known_by = (x.known_by || []).filter(v =>
        typeof v.ch === 'number' && v.ch <= c && entityIds.has(v.entity));
      return x;
    });

    const placeById = new Map((full.places || []).map(p => [p.id, p]));
    const placeIds = new Set((full.places || []).filter(p =>
      p._structure_only || p.virtual ||
      (typeof p.first_ch === 'number' && p.first_ch > 0 && p.first_ch <= c)).map(p => p.id));
    // 祖先闭包：投影后 parent 必须存在、路径必须落到 L1；补进来的节点不带文字。
    (full.places || []).filter(p => placeIds.has(p.id)).forEach(p => {
      let cur = p;
      const seen = new Set([p.id]);
      while (cur && cur.parent && !placeIds.has(cur.parent) && !seen.has(cur.parent)) {
        seen.add(cur.parent);
        const anc = placeById.get(cur.parent);
        if (!anc) break;
        const stub = JSON.parse(JSON.stringify(anc));
        stub._structure_only = true;
        stub.desc = ''; stub.attrs = {};
        stub._text_safety = { desc: 'hidden', attrs: 'hidden' };
        ['lore', 'lore_by_ch', 'desc_safe', 'desc_by_ch', 'attrs_safe', 'attrs_by_ch']
          .forEach(k => delete stub[k]);
        copy.places.push(stub);
        placeIds.add(anc.id);
        cur = anc;
      }
    });
    copy.places = copy.places.filter(p => placeIds.has(p.id)).map(p => safeCopy(p, c));
    copy.spatial_relations = (full.spatial_relations || []).filter(r =>
      placeIds.has(r.s) && placeIds.has(r.t) &&
      (typeof r.first_ch !== 'number' || r.first_ch <= c) &&
      (!r.evidence || typeof r.evidence.ch !== 'number' || r.evidence.ch <= c));
    copy.concepts = (full.concepts || []).filter(x =>
      typeof x.first_ch !== 'number' || (x.first_ch > 0 && x.first_ch <= c)).map(x => safeCopy(x, c));
    // 境界表同受进度约束：第 20 章不该看到「后面还有三个大境界」。
    // 已读章节的 power_history 若引用了 first_ch 偏晚的境界，只留结构定义。
    const usedRealms = new Set();
    copy.entities.forEach(e => (e.power_history || []).forEach(p => {
      if (p.realm) usedRealms.add(p.realm);
    }));
    copy.realms = (full.realms || []).filter(r =>
      (typeof r.first_ch === 'number' ? r.first_ch : 0) <= c || usedRealms.has(r.id))
      .map(r => {
        const x = safeCopy(r, c);
        if ((typeof r.first_ch === 'number' ? r.first_ch : 0) > c) {
          x._structure_only = true;
          x.desc = ''; x.attrs = {};
          x._text_safety = { desc: 'hidden', attrs: 'hidden' };
        }
        return x;
      })
      .sort((a, b) => (a.order || 0) - (b.order || 0));
    copy.realms.forEach((r, i) => { r.order = i + 1; });
    copy.volumes = (full.volumes || []).filter(v =>
      (typeof v.first_ch === 'number' ? v.first_ch : 1) <= c);

    if (copy.map_layout && typeof copy.map_layout === 'object') {
      const ml = copy.map_layout;
      ml.nodes = (ml.nodes || []).filter(n => placeIds.has(n.place));
      ml.regions = (ml.regions || []).filter(r => !r.layer || placeIds.has(r.layer));
      const regionIds = new Set(ml.regions.map(r => r.id));
      ml.routes = (ml.routes || []).filter(r => placeIds.has(r.s) && placeIds.has(r.t));
      if (ml.terrain && typeof ml.terrain === 'object') {
        const keepRegion = x => !x.region || regionIds.has(x.region);
        ml.terrain = {
          ridges: (ml.terrain.ridges || []).filter(keepRegion),
          rivers: (ml.terrain.rivers || []).filter(keepRegion),
          lakes: (ml.terrain.lakes || []).filter(keepRegion),
          islets: ml.terrain.islets || []
        };
      }
      if (ml.atlas && typeof ml.atlas === 'object') {
        ml.atlas.stamps = (ml.atlas.stamps || []).filter(s =>
          (!s.attach || placeIds.has(s.attach)) && (!s.layer || placeIds.has(s.layer)));
        if (ml.atlas.markers) {
          ml.atlas.markers = Object.fromEntries(
            Object.entries(ml.atlas.markers).filter(([id]) => placeIds.has(id)));
        }
      }
    }

    const evCh = ev => {
      const m = String((ev && ev.coordinate) || '').match(/^ch(\d+)/);
      return m ? Number(m[1]) : null;
    };
    copy.anomalies = (full.anomalies || []).filter(a => {
      const rng = a.chapter_range || [];
      const end = rng.length > 1 ? Number(rng[1]) : Number(rng[0] || 0);
      if (end && end > c) return false;
      return (a.evidence || []).every(e => {
        const ch = evCh(e);
        return ch === null || ch <= c;
      });
    });

    copy._reader = {
      cutoff_ch: c,
      cut: c,
      analyzed_ch: done,
      chapter_max: maxChapter(full),
      total_chapters: meta.chapters || 0,
      analysis_complete: !!(meta.chapters && done >= meta.chapters),
      is_spoiler_safe: c < maxChapter(full)
    };
    return copy;
  }

  // let 而非 const：切换阅读进度时原地换掉，不刷新页面（见 applyCutoff）
  let CUTOFF = readCutoff(FULL_D);
  let D = cutForReader(FULL_D, CUTOFF);
  window.ATLAS_DATA = D;

  /* ================= 数据适配 ================= */
  let CHAPTERS = D.chapters || [];
  let REALMS = (D.realms || []).slice().sort((a, b) => a.order - b.order);
  let FORESHADOWS = D.foreshadows || [];
  let CURRENT_CH = (D._reader && D._reader.cutoff_ch) || Math.max(
    ...CHAPTERS.map(c => c.ch),
    (D.meta.coverage && D.meta.coverage.chapters_done) || 0,
    1
  );
  // 阈值与 scripts/merge.py、validate.py、export.py 保持一致：
  // 以「已分析到的章数」为跨度基准，下限 50 章。
  // 不能全用全书章数——只拆前 200 章时，2443 章的 15% 是 366，
  // 会让所有坑永远无法触发告警，功能形同失效。
  let FS_SPAN = Math.max(CURRENT_CH, 1);
  let FS_THRESHOLD = Math.max(50, Math.round(FS_SPAN * 0.15));

  // 阵营配色：按出现顺序动态分配，任何书都能用
  const PALETTE = ['#A6314A', '#3D6B7D', '#6B4A7A', '#B8925A', '#5A7A5E',
                   '#7A6A5A', '#7A8A9A', '#9A9488'];
  const GROUP_COLOR = {};
  [...new Set(D.entities.map(e => e.group))].forEach((g, i) => {
    GROUP_COLOR[g] = PALETTE[i % PALETTE.length];
  });
  // 每个境界用不同色相；同境界内再由浅到深表示小阶成长，突破后换色重新变浅。
  const REALM_COLOR = ['#4F7C8A', '#5C8A63', '#B08A4E', '#8C5470',
                       '#A64B45', '#6B6D8F', '#8A6A46', '#4F7F7A'];
  const REL_STYLE = {
    kinship:    { color: '#C9C2B2', width: 1.2, dash: [] },
    marriage:   { color: '#C0A06E', width: 1.8, dash: [] },
    romance:    { color: '#C97A8C', width: 1.6, dash: [5, 4] },
    service:    { color: '#D8D2C4', width: 1.0, dash: [2, 3] },
    mentorship: { color: '#9FB3BC', width: 1.2, dash: [6, 3] },
    alliance:   { color: '#A8B79C', width: 1.3, dash: [] },
    conflict:   { color: '#C25A5A', width: 1.6, dash: [1, 3] },
    social:     { color: '#D5CFC2', width: 0.9, dash: [] }
  };
  const REL_CN = {
    kinship: '血亲', marriage: '婚姻', romance: '情感', service: '主从',
    mentorship: '师承', alliance: '同盟', conflict: '敌对', social: '交游'
  };

  /* 实体类型图标：人物 / 势力 / 器物 / 妖兽，线稿 SVG 在 viewer.html 的模板里 */
  const TYPE_NAME = { character: '人物', org: '势力', item: '器物', creature: '妖兽' };
  /* ================= 模板克隆 =================
     页面骨架全部放在 viewer.html 的 <template> 里；
     JS 只 clone 节点并填数据，不拼 HTML 字符串。 */
  function cloneTpl(id) {
    const t = document.getElementById(id);
    if (!t) throw new Error('缺少模板 ' + id);
    return t.content.cloneNode(true);
  }
  function tplEl(id) {
    return cloneTpl(id).firstElementChild;
  }
  function prependText(el, text) {
    if (text) el.insertBefore(document.createTextNode(text), el.firstChild);
  }

  function entityIcon(type, cls) {
    const t = document.getElementById('tpl-icon-' + type);
    if (!t) return null;
    const el = t.content.firstElementChild.cloneNode(true);
    if (cls) el.classList.add(cls);
    el.title = TYPE_NAME[type] || type;
    return el;
  }
  const STATUS_META = {
    overdue: { cn: '已超期', color: '#C0392B', bg: '#FDF1EF' },
    planted: { cn: '待回收', color: '#B8925A', bg: '#FBF5EA' },
    evergreen: { cn: '常驻设定', color: '#6B7F9E', bg: '#EEF2F7' },
    paid:    { cn: '有回收章', color: '#5A7A5E', bg: '#EFF5EE' },
    dropped: { cn: '已放弃', color: '#9A9488', bg: '#F2EFE7' }
  };
  const EMOTION_COLOR = {
    '爽': '#C0533F', '压抑': '#7A7A85', '紧张': '#B8925A',
    '温情': '#C98B9E', '悲': '#6B7A8F', '平': '#B4B2A9'
  };

  /* 伏笔状态：派生，不信任存储值 */
  /** 距最后一次提及过了多久；没有提及数据时退回埋设章 */
  function fsSilent(f) {
    const last = f.last_mention_ch || f.plant_ch;
    return CURRENT_CH - last;
  }
  function fsStatus(f) {
    if (f.evergreen) return 'evergreen';   // 常驻设定不进超期统计
    if (f.payoff_ch !== null && f.payoff_ch !== undefined && f.payoff_ch !== f.plant_ch) return 'paid';
    if (f.status === 'dropped') return 'dropped';
    return fsSilent(f) > FS_THRESHOLD ? 'overdue' : 'planted';
  }

  /* ================= 建索引 =================
     全部用容器复用（clear + 重填）而不是重新赋值：
     其它模块通过闭包持有这些 Map/Set，换掉引用会让它们指向旧数据。
     applyCutoff 切换进度时调 rebuildIndexes() 原地刷新。 */
  const byId = new Map();
  const allById = new Map();
  const realmById = new Map();
  const placeById = new Map();
  const chapterByCh = new Map();
  const orgByName = new Map();
  const orgRootCache = new Map();
  const placeOwnerCache = new Map();
  const deg = new Map();
  let PLACES = [];
  let orgEntities = [];

  /* 地点阶段：优先生成自分卷（data.volumes 的卷名与章界），没有分卷时按当前进度均分。
     书名、地名、章界一律不写死在代码里。 */
  const STAGE_COLORS = ['#2A5666', '#4E7C8F', '#B8925A', '#A6314A', '#6B4A7A', '#5A7A5E'];
  let GEO_STAGES = [];
  function rebuildGeoStages() {
    const vols = (D.volumes || []).filter(v =>
      typeof v.ch_start === 'number' && v.ch_start > 0 &&
      typeof v.ch_end === 'number' && v.ch_end >= v.ch_start);
    if (vols.length >= 2) {
      GEO_STAGES = vols.map((v, i) => ({
        label: v.name || `第 ${v.ch_start}–${v.ch_end} 章`,
        max: v.ch_end,
        color: STAGE_COLORS[i % STAGE_COLORS.length],
        note: `第 ${v.ch_start}–${v.ch_end} 章`
      }));
      const last = vols[vols.length - 1];
      if (CURRENT_CH > last.ch_end) {
        GEO_STAGES.push({
          label: `第 ${last.ch_end + 1} 章以后`,
          max: 999999,
          color: STAGE_COLORS[GEO_STAGES.length % STAGE_COLORS.length],
          note: `第 ${last.ch_end + 1}–${CURRENT_CH} 章`
        });
      }
      return;
    }
    const span = Math.max(CURRENT_CH, 1), n = 4;
    GEO_STAGES = Array.from({ length: n }, (_, i) => {
      const from = Math.floor(span * i / n) + 1;
      const to = Math.round(span * (i + 1) / n);
      return {
        label: `第 ${from}–${to} 章`,
        max: i === n - 1 ? 999999 : to,
        color: STAGE_COLORS[i % STAGE_COLORS.length],
        note: `第 ${from}–${to} 章`
      };
    });
  }

  const keyName = s => String(s || '').replace(/\s+/g, '').trim();
  const escHtml = s => String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  /* 老数据的 desc/attrs 是全书视角，投影无法按章拆开时必须显式告知读者 */
  function textSafetyBadge(item) {
    const f = (item && item._text_safety) || {};
    let text = '', title = '';
    if (f.desc === 'hidden' || f.attrs === 'hidden') text = '简介按进度隐藏';
    else if (f.desc === 'unbounded' || f.attrs === 'unbounded') {
      text = '简介含全书信息';
      title = '该条目来自全书视角抽取，无法可靠按章裁剪';
    } else return null;
    const el = tplEl('tpl-spoiler-badge');
    el.textContent = text;
    if (title) el.title = title;
    return el;
  }

  /* 地点层级树：容器复用，随阅读进度重算（截断后可能有地点消失或父级被隐藏） */
  const byFirstCh = (a, b) => {
    const ac = a.first_ch === 0 ? 0 : (a.first_ch || 9999);
    const bc = b.first_ch === 0 ? 0 : (b.first_ch || 9999);
    return ac - bc || a.name.localeCompare(b.name, 'zh');
  };
  const placeChildren = new Map();
  const placeRoots = [];
  function rebuildPlaceTree() {
    placeChildren.clear();
    placeRoots.length = 0;
    PLACES.forEach(p => {
      if (p.parent && placeById.has(p.parent)) {
        if (!placeChildren.has(p.parent)) placeChildren.set(p.parent, []);
        placeChildren.get(p.parent).push(p);
      } else {
        placeRoots.push(p);
      }
    });
    const branchOrder = { continent: 0, ocean: 1, realm: 2 };
    placeRoots.sort((a, b) =>
      ((a.geo_order ?? 99) - (b.geo_order ?? 99)) ||
      ((branchOrder[a.branch] ?? 9) - (branchOrder[b.branch] ?? 9)) ||
      byFirstCh(a, b));
    placeChildren.forEach(list => list.sort(byFirstCh));
  }

  function rebuildIndexes() {
    [byId, allById, realmById, placeById, chapterByCh, orgByName,
     orgRootCache, placeOwnerCache, deg].forEach(m => m.clear());

    D.entities.forEach(e => byId.set(e.id, e));
    D.entities.forEach(e => allById.set(e.id, Object.assign({ _kind: 'entity' }, e)));
    D.places.forEach(p => allById.set(p.id, Object.assign({ _kind: 'place' }, p)));
    D.concepts.forEach(c => allById.set(c.id, Object.assign({ _kind: 'concept' }, c)));
    REALMS.forEach(r => realmById.set(r.id, r));

    PLACES = D.places || [];
    PLACES.forEach(p => placeById.set(p.id, p));
    CHAPTERS.forEach(c => chapterByCh.set(c.ch, c));

    orgEntities = D.entities.filter(e => e.type === 'org');
    orgEntities.forEach(o => {
      [o.name, ...(o.aliases || [])].forEach(n => {
        const k = keyName(n);
        if (k && !orgByName.has(k)) orgByName.set(k, o);
      });
    });

    rebuildPlaceTree();
    rebuildGeoStages();

    D.relations.forEach(r => {
      deg.set(r.s, (deg.get(r.s) || 0) + 1);
      deg.set(r.t, (deg.get(r.t) || 0) + 1);
    });

    // 阵营配色按出现顺序动态分配，实体集合变了要重排
    Object.keys(GROUP_COLOR).forEach(k => { delete GROUP_COLOR[k]; });
    [...new Set(D.entities.map(e => e.group))].forEach((g, i) => {
      GROUP_COLOR[g] = PALETTE[i % PALETTE.length];
    });
  }
  rebuildIndexes();

  function orgRootOf(o) {
    if (!o || o.type !== 'org') return null;
    if (orgRootCache.has(o.id)) return orgRootCache.get(o.id);
    let cur = o;
    const seen = new Set();
    while (cur && cur.parent && !seen.has(cur.id)) {
      seen.add(cur.id);
      const parent = byId.get(cur.parent);
      if (!parent || parent.type !== 'org') break;
      cur = parent;
    }
    orgRootCache.set(o.id, cur);
    return cur;
  }

  function explicitPlaceOwner(p) {
    const attrs = p.attrs || {};
    for (const key of ['所属势力', '门派', '势力', '所属']) {
      const hit = orgByName.get(keyName(attrs[key]));
      if (hit) return { org: hit, key, value: attrs[key] };
    }
    return null;
  }

  function placeOwnerInfo(p) {
    if (placeOwnerCache.has(p.id)) return placeOwnerCache.get(p.id);
    const attrs = p.attrs || {};
    const desc = p.desc || '';
    let info = { roots: [], direct: null, special: null, disputed: false, basis: '' };

    const explicit = explicitPlaceOwner(p);
    if (explicit) {
      info.direct = explicit.org;
      info.roots = [orgRootOf(explicit.org)];
      info.basis = `attrs.${explicit.key} = ${explicit.value}`;
    } else if (/交界|争议/.test(desc)) {
      // 只在描述明确写「交界」时，把提到的势力都列为争议方，不靠猜
      const found = [];
      orgEntities.forEach(o => {
        const names = [o.name, ...(o.aliases || [])].filter(Boolean);
        if (names.some(n => desc.includes(n))) {
          const root = orgRootOf(o);
          if (root && !found.includes(root)) found.push(root);
        }
      });
      if (found.length > 1) {
        info.roots = found;
        info.disputed = true;
        info.basis = '描述明确为交界之地，列出双方而非单方归属';
      }
    }

    if (!info.roots.length && !info.special && p.parent) {
      const parent = placeById.get(p.parent);
      if (parent) {
        const pinfo = placeOwnerInfo(parent);
        if (pinfo.roots.length) {
          info.roots = pinfo.roots;
          info.disputed = pinfo.disputed;
          info.basis = `继承自父地点「${parent.name}」：${pinfo.basis}`;
        } else if (pinfo.special) {
          info.special = pinfo.special;
          info.basis = `继承自父地点「${parent.name}」：${pinfo.special}`;
        }
      }
    }

    if (!info.roots.length && !info.special && /共管/.test(desc)) {
      info.special = '多方共管';
      info.basis = '描述明确为多派共管，不强行归给单一势力';
    }

    placeOwnerCache.set(p.id, info);
    return info;
  }

  function placeStage(p) {
    const ch = p.first_ch || 0;
    return GEO_STAGES.find(s => ch <= s.max) || GEO_STAGES[GEO_STAGES.length - 1] || { label: '—', color: '#9A9488', note: '' };
  }

  function placeDepth(p) {
    let n = 0, cur = p, seen = new Set();
    while (cur && cur.parent && placeById.has(cur.parent) && !seen.has(cur.id)) {
      seen.add(cur.id); cur = placeById.get(cur.parent); n++;
    }
    return n;
  }
  function placePath(p) {
    const path = [];
    let cur = p, seen = new Set();
    while (cur && !seen.has(cur.id)) {
      seen.add(cur.id); path.unshift(cur);
      cur = cur.parent ? placeById.get(cur.parent) : null;
    }
    return path;
  }
  /** 地理层级：优先用数据里的 L1–L4，旧数据按 parent 深度退化。 */
  const GEO_BRANCH_CN = { continent: '大陆', ocean: '海洋', realm: '界面' };
  function placeLevel(p) {
    const n = p && Number(p.level);
    return n >= 1 && n <= 4 ? Math.round(n) : Math.min(4, placeDepth(p) + 1);
  }
  function placeBranchCN(p) {
    return GEO_BRANCH_CN[p && p.branch] || '';
  }
  function placeGeoTag(p) {
    const branch = placeBranchCN(p);
    return `L${placeLevel(p)}${branch ? ' · ' + branch : ''}`;
  }
  /** 真实剧情地点数：不含大陆/界面这类地理分支容器。 */
  function placeRealCount() {
    return PLACES.filter(p => !p.virtual).length;
  }

  function realmIndex(id) {
    const r = realmById.get(id);
    return r ? r.order : 0;
  }
  function powerAt(id) {
    const e = byId.get(id);
    const h = (e && e.power_history) || [];
    if (!h.length) return null;
    let cur = h[0];
    h.forEach(p => { if (p.ch <= CURRENT_CH) cur = p; });
    return cur;
  }
  /** 指定章号时的修为（取该章或之前最后一条） */
  function powerAtCh(id, ch) {
    const e = byId.get(id);
    const h = (e && e.power_history) || [];
    let cur = null;
    h.forEach(p => { if (p.ch <= ch) cur = p; });
    return cur || h[0] || null;
  }
  function powerFull(p) {
    if (!p) return '—';
    const r = realmById.get(p.realm);
    return (r ? r.name : p.realm) + (p.stage ? '·' + p.stage : '');
  }
  /** 综合等级数：境界序 ×100 + 层数序，用于跨境界与同境界内比较 */
  function levelNum(p) {
    if (!p) return 0;
    const r = realmById.get(p.realm);
    const st = (r && r.stages) || [];
    const i = st.indexOf(p.stage);
    return (r ? r.order : 0) * 100 + (i >= 0 ? i : 0);
  }
  /** 把等级差换算成可读文案：同境界内说「X 层」，跨境界说「X 级」 */
  function fbLayer(diff) {
    const a = Math.abs(diff);
    return a >= 100 ? `${Math.floor(a / 100)} 级` : `${a} 层`;
  }
  /** 境界内的层数比例 0..1，用于同境界内部的色阶渐变；无细分时按初入浅色处理 */
  function stageFrac(p) {
    if (!p) return 0;
    const r = realmById.get(p.realm);
    const st = (r && r.stages) || [];
    if (!st.length) return 0;
    const i = st.indexOf(p.stage);
    return i < 0 ? 0 : (st.length > 1 ? i / (st.length - 1) : 0);
  }
  /** 境界基色：每个境界一个色相，按 order 取色，超出后循环 */
  function realmBaseColor(realmId) {
    const ri = Math.max(realmIndex(realmId), 1);
    return REALM_COLOR[(ri - 1) % REALM_COLOR.length];
  }
  /** 境界内色阶：frac 0=初入浅色，1=巅峰深色；80% → 40% 保证在米色轨道上可辨 */
  function realmTone(realmId, frac) {
    const base = realmBaseColor(realmId);
    const f = Math.max(0, Math.min(1, Number(frac) || 0));
    return shade(base, 80 - f * 40);
  }
  /** 境界基色 + 层数明度：练气一层浅、九层深，一眼看出成长 */
  function realmColorOf(p) {
    return realmTone(p && p.realm, stageFrac(p));
  }
  function shade(hex, lightness) {
    const n = parseInt(hex.slice(1), 16);
    let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
    const max = Math.max(r, g, b) / 255, min = Math.min(r, g, b) / 255;
    let h = 0, s = 0;
    const L0 = (max + min) / 2;
    if (max !== min) {
      const d = max - min;
      s = L0 > 0.5 ? d / (2 - max - min) : d / (max + min);
      h = max === r / 255 ? ((g / 255 - b / 255) / d + (g < b ? 6 : 0))
        : max === g / 255 ? ((b / 255 - r / 255) / d + 2)
        : ((r / 255 - g / 255) / d + 4);
      h *= 60;
    }
    return `hsl(${h.toFixed(0)}, ${(s * 100).toFixed(0)}%, ${lightness.toFixed(0)}%)`;
  }

  /* ================= 顶栏 ================= */
  const analyzedCh = (D.meta.coverage && D.meta.coverage.chapters_done) || D.chapters.length;
  const isPartial = analyzedCh < D.meta.chapters;
  let cutoff = CURRENT_CH;
  document.getElementById('title').textContent = D.meta.title;
  document.getElementById('tag').textContent =
    [D.meta.genre, D.meta.platform, D.meta.status].filter(Boolean).join(' · ') +
    (isPartial ? ` · 已分析 ${analyzedCh} 章` : ' · 全书');

  /** 顶栏数字随进度热更新：角色/实体数与超期伏笔红点都要重算 */
  function renderHeaderStats() {
    const stats = document.getElementById('stats');
    stats.replaceChildren(cloneTpl('tpl-stats'));
    const bs = stats.querySelectorAll('b');
    bs[0].textContent = String(cutoff);
    stats.querySelector('.cov span').textContent = String(D.meta.chapters);
    bs[1].textContent = (D.meta.chars / 10000).toFixed(0);
    bs[2].textContent = String(D.entities.filter(e => e.type === 'character').length);
    bs[3].textContent = String(D.entities.length);
    const overdueCnt = FORESHADOWS.filter(f => fsStatus(f) === 'overdue').length;
    const dot = document.getElementById('fsDot');
    if (dot) {
      dot.hidden = !overdueCnt;
      dot.title = overdueCnt ? overdueCnt + ' 个伏笔在当前进度已超期' : '';
    }
  }
  renderHeaderStats();

  /* ---------- 阅读进度控件 ---------- */
  function renderReaderBar() {
    const max = maxChapter(FULL_D);
    const range = document.getElementById('cutoff');
    const label = document.getElementById('cutoffLabel');
    const hint = document.getElementById('readerHint');
    if (!range || !label || !hint) return;
    range.min = 1;
    range.max = max;
    range.value = cutoff;
    label.textContent = `第 ${cutoff} / ${max} 章`;
    const allBtn = document.getElementById('cutoffAll');
    if (allBtn) allBtn.disabled = cutoff >= max;
    const nextBtn = document.getElementById('cutoffNext');
    if (nextBtn) nextBtn.disabled = cutoff >= max;
    const done = (FULL_D.meta.coverage && FULL_D.meta.coverage.chapters_done) || max;
    const total = FULL_D.meta.chapters || max;
    if (cutoff < max) {
      hint.className = 'reader-hint is-future';
      hint.textContent = `只显示第 1–${cutoff} 章；第 ${cutoff + 1} 章后默认锁定`;
    } else if (done < total) {
      hint.className = 'reader-hint';
      hint.textContent = `档案覆盖到第 ${max} 章（全书 ${total} 章；后续尚未分析）`;
    } else {
      hint.className = 'reader-hint';
      hint.textContent = '全书已解锁 · 可拖动进度回看任意章节';
    }
  }
  /** 切换阅读进度：原地换数据 + 重渲染，不刷新页面。
      可行的前提有三条，缺一不可：
      1. 所有视图都从 D 读数据（没有各自缓存副本）
      2. render 函数幂等（清空重建，见 setView 无条件调用）
      3. 索引与图谱用容器复用（clear/splice 而非换引用），
         否则其它模块闭包里持有的还是旧 Map。 */
  function applyCutoff(n) {
    const max = maxChapter(FULL_D);
    const next = Math.max(1, Math.min(max, Math.round(n)));
    if (next === CUTOFF) return;

    CUTOFF = next;
    cutoff = next;
    try { localStorage.setItem(titleKey(FULL_D), String(next)); } catch (e) {}

    // URL 同步但不跳转：刷新或分享后仍停在同一个进度。
    // 视图参数由 setView 写，这里只认领 cutoff，别把 view 覆盖掉。
    const url = new URL(location.href);
    url.searchParams.set('cutoff', String(next));
    if (/^#\/?(?:view=|cutoff[-=])/.test(location.hash || '')) url.hash = '';
    try { history.replaceState(null, '', url.toString()); } catch (e) {}

    // 1) 换数据
    D = cutForReader(FULL_D, next);
    window.ATLAS_DATA = D;
    CHAPTERS = D.chapters || [];
    REALMS = (D.realms || []).slice().sort((a, b) => a.order - b.order);
    FORESHADOWS = D.foreshadows || [];
    CURRENT_CH = (D._reader && D._reader.cutoff_ch) || Math.max(
      ...CHAPTERS.map(c => c.ch),
      (D.meta.coverage && D.meta.coverage.chapters_done) || 0,
      1
    );
    FS_SPAN = Math.max(CURRENT_CH, 1);
    FS_THRESHOLD = Math.max(50, Math.round(FS_SPAN * 0.15));

    // 2) 重建索引与图谱（容器复用，其它模块的闭包引用仍然有效）
    rebuildIndexes();
    buildGraphData(true);            // 保留同 id 节点的坐标，只增减
    const wasGraph = curView === 'graph';
    const wasMap = curView === 'map';

    // 3) 当前选中/悬停的实体可能已被截断掉
    if (selectId && !nodeById.has(selectId)) { selectId = null; closePanel(); }
    hoverId = hoverLink = null;

    // 4) 重渲染
    renderHeaderStats();             // 顶栏角色/实体数、伏笔红点跟着变
    resetSearchIndex();              // 搜索索引必须按新进度重建
    renderLegend();                  // 图例里的阵营与孤立角色数也会变
    renderReaderBar();
    setView(curView);                // setView 无幂等短路，同视图也会重画
    updateGraphTools();
    if (wasGraph) { resize(); fitView(); alpha = Math.max(alpha, 0.25); }
    if (wasMap) drawMap();
  }

  if (document.getElementById('cutoff')) {
    renderReaderBar();
    const range = document.getElementById('cutoff');
    range.addEventListener('input', () => {
      document.getElementById('cutoffLabel').textContent = `第 ${range.value} / ${maxChapter(FULL_D)} 章`;
    });
    range.addEventListener('change', () => applyCutoff(Number(range.value)));
    document.getElementById('cutoffPrev').addEventListener('click', () => applyCutoff(cutoff - 10));
    document.getElementById('cutoffNext').addEventListener('click', () => applyCutoff(cutoff + 10));
    document.getElementById('cutoffAll').addEventListener('click', () => applyCutoff(maxChapter(FULL_D)));
  }



/* Novel Atlas viewer · 图谱画布与渲染
   职责：力导向布局 / 节点绘制 / 关系线 / 相机 */
  /* ================= 图谱 ================= */
  const canvas = document.getElementById('canvas');
  const ctx = canvas.getContext('2d');
  let W = 0, H = 0, DPR = Math.min(window.devicePixelRatio || 1, 2);

  /* 容器保持引用不变：其它模块通过闭包持有这些结构，
     换掉引用会让它们指向旧数据。切进度时用 buildGraphData() 原地重建。 */
  const rawNodes = [];
  const nodes = [];
  const nodeById = new Map();
  const groups = [];
  const groupAnchors = new Map();
  const links = [];
  const adj = new Map();
  let isolatedCount = 0;
  let coreCount = 0;
  const GOLDEN = Math.PI * (3 - Math.sqrt(5));

  /** 确定性伪随机：[0,1)，由字符串 id 决定。
      布局不能依赖 Math.random()，否则同一本书每次打开、每张截图都不一样，
      回归测试也没法比对。用节点 id 取哈希的好处是：节点增删只影响自己，
      不会像全局种子那样把整张图的初始相位推倒重来。 */
  function hash01(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return ((h >>> 0) % 1000003) / 1000003;
  }

  /** 按当前 D 重建节点与连线。
      reusePos=true 时保留同 id 节点的坐标 —— 切阅读进度只是增减节点，
      整张图重新抖成另一个形状会让人丢掉「刚才看的是哪一坨」。 */
  function buildGraphData(reusePos) {
    const prev = new Map();
    if (reusePos) nodes.forEach(n => prev.set(n.id, { x: n.x, y: n.y }));

    const fresh = D.entities.map(e => {
      const d = deg.get(e.id) || 0;
      const old = prev.get(e.id);
      return {
        id: e.id, ref: e, name: e.name,
        r: 6.8 + Math.min(d, 22) * 0.58,
        d,
        x: old ? old.x : 0, y: old ? old.y : 0,
        vx: 0, vy: 0, fixed: false,
        dimT: 0, selT: 0        // 变暗 / 选中的过渡进度，0→1 插值用
      };
    });
    rawNodes.splice(0, rawNodes.length, ...fresh);

    // 只画有关系连线的节点。孤立点没有信息量，还会把核心群挤到角落
    const visible = fresh.filter(n => n.d > 0);
    isolatedCount = fresh.length - visible.length;
    nodes.splice(0, nodes.length, ...visible);

    nodeById.clear();
    nodes.forEach(n => nodeById.set(n.id, n));

    groups.splice(0, groups.length, ...[...new Set(nodes.map(n => n.ref.group))]);
    const placed = new Set(prev.keys());
    groups.forEach((g, gi) => {
      const members = nodes.filter(n => n.ref.group === g);
      const count = members.length;

      // “其他”大多是互不相干的散点，硬塞进一个阵营会堆成一团
      if (g === '其他' || count > 42) {
        members.forEach((n, i) => {
          if (placed.has(n.id)) return;
          const a = i * GOLDEN + gi * 1.7;
          const ring = 315 + (i % 7) * 27 + (count > 42 ? 30 : 0);
          n.x = Math.cos(a) * ring * 1.12;
          n.y = Math.sin(a) * ring * 0.82;
        });
        return;
      }

      const a = (gi / Math.max(groups.length, 1)) * Math.PI * 2 - Math.PI / 2;
      const ring = 245 + Math.min(120, Math.sqrt(count) * 15);
      const cx = Math.cos(a) * ring * 1.2;
      const cy = Math.sin(a) * ring * 0.9;
      const memberR = 38 + Math.sqrt(count) * 13;
      members.forEach((n, i) => {
        if (placed.has(n.id)) return;
        const t = (i / Math.max(1, members.length)) * Math.PI * 2 + (gi % 2 ? 0.35 : 0);
        // 半径与抖动都按 id 取哈希：同一节点每次落在同一处
        const rr = memberR * (0.72 + hash01(n.id + ':r') * 0.4);
        n.x = cx + Math.cos(t) * rr + (hash01(n.id + ':x') - .5) * 12;
        n.y = cy + Math.sin(t) * rr + (hash01(n.id + ':y') - .5) * 12;
      });
    });

    groupAnchors.clear();
    groups.forEach(g => {
      const members = nodes.filter(n => n.ref.group === g);
      if (g !== '其他' && members.length > 1) {
        groupAnchors.set(g, {
          x: members.reduce((s, n) => s + n.x, 0) / members.length,
          y: members.reduce((s, n) => s + n.y, 0) / members.length
        });
      }
    });

    links.splice(0, links.length, ...D.relations.map(r => ({
      s: nodeById.get(r.s), t: nodeById.get(r.t), ref: r,
      w: r.weight || 0.5, type: r.type,
      actT: 1                  // 高亮过渡进度，初始全亮
    })).filter(l => l.s && l.t));

    adj.clear();
    links.forEach(l => {
      if (!adj.has(l.s.id)) adj.set(l.s.id, new Set());
      if (!adj.has(l.t.id)) adj.set(l.t.id, new Set());
      adj.get(l.s.id).add(l.t.id);
      adj.get(l.t.id).add(l.s.id);
    });

    coreCount = nodes.filter(n => n.ref.type === 'org' || n.d >= 3).length;
  }
  buildGraphData(false);

  let graphScope = 'core';
  let groupFilter = '';

  function visibleNode(n) {
    if (groupFilter) return n.ref.group === groupFilter;
    if (graphScope === 'core') return n.ref.type === 'org' || n.d >= 3;
    return true;
  }
  function visibleLink(l) { return visibleNode(l.s) && visibleNode(l.t); }

  function ensureNodeVisible(id) {
    const n = nodeById.get(id);
    if (n && !visibleNode(n)) {
      groupFilter = '';
      graphScope = 'all';
      updateGraphTools();
    }
  }

  function updateGraphTools() {
    const core = document.getElementById('scopeCore');
    const all = document.getElementById('scopeAll');
    const sel = document.getElementById('groupFilter');
    if (!core || !all || !sel) return;
    core.textContent = `核心 ${coreCount}`;
    all.textContent = `全部 ${nodes.length}`;
    core.classList.toggle('on', graphScope === 'core');
    all.classList.toggle('on', graphScope === 'all');
    // 势力列表随数据变化：切进度后可能多出或少掉阵营，按签名重填
    if (sel.dataset.groups !== groups.join('|')) {
      sel.replaceChildren();
      const noneOpt = tplEl('tpl-map-option');
      noneOpt.value = '';
      noneOpt.textContent = '全部势力';
      sel.append(noneOpt);
      groups.forEach(g => {
        const o = tplEl('tpl-map-option');
        o.value = g;
        o.textContent = g;
        sel.append(o);
      });
      sel.dataset.groups = groups.join('|');
      if (!groups.includes(groupFilter)) groupFilter = '';   // 选中的势力已不存在
      if (!sel.dataset.bound) {
        sel.dataset.bound = '1';
        sel.addEventListener('change', () => {
          groupFilter = sel.value;
          if (groupFilter) graphScope = 'all';
          updateGraphTools();
          hoverId = hoverLink = null;
          fitView();
          alpha = Math.max(alpha, 0.22);
        });
      }
    }
    sel.value = groupFilter;
    document.getElementById('scopeCore').onclick = () => {
      graphScope = 'core'; groupFilter = ''; updateGraphTools(); fitView(); alpha = Math.max(alpha, 0.22);
    };
    document.getElementById('scopeAll').onclick = () => {
      graphScope = 'all'; groupFilter = ''; updateGraphTools(); fitView(); alpha = Math.max(alpha, 0.22);
    };
  }

  let view = { x: 0, y: 0, k: 1, fitK: 1 };
  let hoverId = null, hoverLink = null, selectId = null, alpha = 1;
  let camAnim = null;
  const ripples = [];
  let pointer = { x: 0, y: 0 };

  function mixHex(a, b, t) {
    const parse = c => {
      c = (c || '#999').replace('#', '');
      if (c.length === 3) c = c.split('').map(x => x + x).join('');
      return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)];
    };
    const A = parse(a), B = parse(b);
    return `rgb(${A.map((v, i) => Math.round(v + (B[i] - v) * t)).join(',')})`;
  }

  // 把某个节点平滑移到可视区中心；右侧详情面板展开时，中心左移，避免被面板挡住
  function centerOn(n, animate) {
    if (!n) return;
    const panelW = panel.classList.contains('open') ? Math.min(348, W * 0.48) : 0;
    const tx = (W - panelW) / 2 - n.x * view.k;
    const ty = H / 2 - n.y * view.k;
    if (!animate) { view.x = tx; view.y = ty; camAnim = null; return; }
    camAnim = { fx: view.x, fy: view.y, tx, ty, start: performance.now(), dur: 460 };
  }

  function stepCamera(now) {
    if (!camAnim) return;
    const t = Math.min(1, (now - camAnim.start) / camAnim.dur);
    const e = 1 - Math.pow(1 - t, 3);
    view.x = camAnim.fx + (camAnim.tx - camAnim.fx) * e;
    view.y = camAnim.fy + (camAnim.ty - camAnim.fy) * e;
    if (t >= 1) camAnim = null;
  }

  function pulseNode(n) {
    if (!n) return;
    ripples.push({ n, t: 0 });
    if (ripples.length > 3) ripples.shift();
  }

  function screenRoundRect(x, y, w, h, r) {
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, r);
    else {
      ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y);
      ctx.quadraticCurveTo(x + w, y, x + w, y + r);
      ctx.lineTo(x + w, y + h - r);
      ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
      ctx.lineTo(x + r, y + h);
      ctx.quadraticCurveTo(x, y + h, x, y + h - r);
      ctx.lineTo(x, y + r);
      ctx.quadraticCurveTo(x, y, x + r, y);
      ctx.closePath();
    }
  }

  function drawRelationLabels(focus, hot) {
    if (!links.length || W <= 0) return;
    const boxes = [];
    const place = (text, sx, sy, color) => {
      ctx.font = '10px -apple-system, "PingFang SC", sans-serif';
      const tw = ctx.measureText(text).width;
      const bw = tw + 12, bh = 17;
      const candidates = [0, 11, -11, 22, -22];
      for (const off of candidates) {
        const x = sx + off;
        const y = sy;
        const left = x - bw / 2, top = y - bh / 2;
        if (left < 4 || top < 4 || left + bw > W - 4 || top + bh > H - 4) continue;
        const box = { l: left, t: top, r: left + bw, b: top + bh };
        if (boxes.some(b => !(box.r < b.l - 2 || box.l > b.r + 2 || box.b < b.t - 2 || box.t > b.b + 2))) continue;
        boxes.push(box);
        ctx.globalAlpha = 0.95;
        screenRoundRect(left, top, bw, bh, 4);
        ctx.fillStyle = 'rgba(250,249,245,0.94)';
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 0.9;
        ctx.stroke();
        ctx.globalAlpha = 1;
        ctx.fillStyle = '#45423B';
        ctx.textAlign = 'center';
        ctx.fillText(text, x, y + 3.5);
        return true;
      }
      return false;
    };

    let candidates = [];
    if (focus) {
      candidates = links.filter(l => visibleLink(l) && hot.has(l.s.id) && hot.has(l.t.id))
        .sort((a, b) => b.w - a.w).slice(0, 16);
    } else if (!hoverLink) {
      if (view.k >= 1.1) {
        candidates = links.filter(visibleLink).sort((a, b) => b.w - a.w).slice(0, 34);
      } else {
        // 远景下只标出最重要的几条关系，避免一上来就被标签淹没
        candidates = links.filter(visibleLink).sort((a, b) => b.w - a.w).slice(0, 8);
      }
    }

    candidates.forEach(l => {
      const a = toScreen(l.s), b = toScreen(l.t);
      const dx = b.x - a.x, dy = b.y - a.y;
      const len = Math.hypot(dx, dy) || 1;
      if (len < 54) return;
      const nx = -dy / len, ny = dx / len;
      const mx = (a.x + b.x) / 2 + nx * 8;
      const my = (a.y + b.y) / 2 + ny * 8;
      const st = REL_STYLE[l.type] || REL_STYLE.social;
      place(relLabel(l), mx, my, st.color);
    });
  }

  function drawLinkTooltip() {
    if (!hoverLink) return;
    const st = REL_STYLE[hoverLink.type] || REL_STYLE.social;
    const text = `${hoverLink.s.name} · ${relLabel(hoverLink)} · ${hoverLink.t.name}`;
    ctx.font = '11px -apple-system, "PingFang SC", sans-serif';
    const bw = ctx.measureText(text).width + 20, bh = 25;
    let left = pointer.x + 13, top = pointer.y - 36;
    if (left + bw > W - 6) left = pointer.x - bw - 13;
    if (top < 6) top = pointer.y + 14;
    if (left < 6) left = 6;
    if (top + bh > H - 6) top = H - bh - 6;
    screenRoundRect(left, top, bw, bh, 5);
    ctx.fillStyle = 'rgba(255,255,255,0.97)';
    ctx.fill();
    ctx.strokeStyle = st.color;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#2B2A26';
    ctx.textAlign = 'left';
    ctx.fillText(text, left + 10, top + 16);
  }

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    W = rect.width; H = rect.height;
    if (W <= 0 || H <= 0) return;
    canvas.width = W * DPR; canvas.height = H * DPR;
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }

  function tick() {
    if (alpha < 0.008) return;
    const cx = (W / 2 - view.x) / view.k;
    const cy = (H / 2 - view.y) / view.k;
    const k = 0.0009 * alpha;

    for (let i = 0; i < nodes.length; i++) {
      const a = nodes[i];
      for (let j = i + 1; j < nodes.length; j++) {
        const b = nodes[j];
        let dx = b.x - a.x, dy = b.y - a.y;
        let d2 = dx * dx + dy * dy;
        if (d2 < 1) {
          // 两点完全重合：按这对 id 的哈希取一个固定方向推开。
          // 用 Math.random 会让同一份数据每次抖动出不同形状。
          const ang = hash01(a.id + '|' + b.id) * Math.PI * 2;
          dx = Math.cos(ang); dy = Math.sin(ang); d2 = 1;
        }
        const d = Math.sqrt(d2);
        const f = (3400 * alpha) / d2;
        const fx = (dx / d) * f, fy = (dy / d) * f;
        // 近距离额外排斥，避免节点叠在一起
        const minD = a.r + b.r + 16;
        if (d < minD) {
          const push = (minD - d) * 0.42 * alpha;
          a.vx -= (dx / d) * push; a.vy -= (dy / d) * push;
          b.vx += (dx / d) * push; b.vy += (dy / d) * push;
        }
        a.vx -= fx; a.vy -= fy;
        b.vx += fx; b.vy += fy;
      }
    }
    links.forEach(l => {
      const dx = l.t.x - l.s.x, dy = l.t.y - l.s.y;
      const d = Math.sqrt(dx * dx + dy * dy) || 1;
      const target = 104 + (1 - l.w) * 52;
      const f = (d - target) * 0.015 * l.w * alpha;
      const fx = (dx / d) * f, fy = (dy / d) * f;
      l.s.vx += fx; l.s.vy += fy;
      l.t.vx -= fx; l.t.vy -= fy;
    });
    nodes.forEach(n => {
      if (n.fixed) { n.vx = n.vy = 0; return; }
      const anchor = groupAnchors.get(n.ref.group);
      if (anchor) {
        n.vx += (anchor.x - n.x) * 0.0022 * alpha;
        n.vy += (anchor.y - n.y) * 0.0022 * alpha;
      }
      n.vx += (cx - n.x) * k * 1.15;
      n.vy += (cy - n.y) * k * 1.15;
      n.vx *= 0.87; n.vy *= 0.87;
      n.x += n.vx; n.y += n.vy;
    });
    alpha *= 0.994;
  }

  function fitView(pad) {
    if (!nodes.length || W <= 0) return;
    pad = pad || 46;
    const shown = nodes.filter(visibleNode);
    const scope = shown.length ? shown : nodes;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    scope.forEach(n => {
      minX = Math.min(minX, n.x - n.r); maxX = Math.max(maxX, n.x + n.r);
      minY = Math.min(minY, n.y - n.r); maxY = Math.max(maxY, n.y + n.r);
    });

    const w = Math.max(maxX - minX, 1), h = Math.max(maxY - minY, 1);
    const k = Math.max(0.42, Math.min((W - pad * 2) / w, (H - pad * 2) / h, 1.4));
    view.k = k;
    view.fitK = k;      // 缩放倍数以此为基准，见 20-graph-interaction 的 wheel
    view.x = W / 2 - (minX + maxX) / 2 * k;
    view.y = H / 2 - (minY + maxY) / 2 * k;
  }

  /** 归一化布局尺度。
      力导向的最终大小受初始摆放影响，同一份数据可能收敛到 1.4 倍大小；
      fitView 的缩放有 0.42 的下限，夹不住时整张图就会溢出画布。
      这里把包围盒整体缩到「刚好装得下」——等价于 zoom out，形状不变。 */
  function normalizeLayoutScale() {
    if (!nodes.length || W <= 0) return;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    nodes.forEach(n => {
      minX = Math.min(minX, n.x - n.r); maxX = Math.max(maxX, n.x + n.r);
      minY = Math.min(minY, n.y - n.r); maxY = Math.max(maxY, n.y + n.r);
    });
    const pad = 46, floor = 0.42;      // floor 与 fitView 的下限一致
    const w = Math.max(maxX - minX, 1), h = Math.max(maxY - minY, 1);
    const fit = Math.min((W - pad * 2) / w, (H - pad * 2) / h);
    if (fit >= floor) return;
    const s = fit / floor;
    const cx = (minX + maxX) / 2, cy = (minY + maxY) / 2;
    nodes.forEach(n => { n.x = cx + (n.x - cx) * s; n.y = cy + (n.y - cy) * s; });
  }

  // 力导向天然接近圆形；宽屏下把横向铺开，避免左右两侧大片留白
  function spreadLayoutAspect() {
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    nodes.forEach(n => {
      minX = Math.min(minX, n.x); maxX = Math.max(maxX, n.x);
      minY = Math.min(minY, n.y); maxY = Math.max(maxY, n.y);
    });
    const w = Math.max(maxX - minX, 1), h = Math.max(maxY - minY, 1);
    const target = Math.max(0.9, (W - 80) / Math.max(H - 80, 1));
    const ratio = w / h;
    if (ratio < target) {
      const cx = (minX + maxX) / 2;
      const sx = Math.min(2.8, target / ratio);
      nodes.forEach(n => { n.x = cx + (n.x - cx) * sx; });
    }
  }

  // 人物=圆，势力=圆角方块，器物=菱形，妖兽=三角
  function nodePath(n, rr) {
    const type = n.ref.type;
    ctx.beginPath();
    if (type === 'org') {
      const s = rr * 1.14;
      if (ctx.roundRect) ctx.roundRect(n.x - s, n.y - s, s * 2, s * 2, Math.min(5, rr * 0.36));
      else ctx.rect(n.x - s, n.y - s, s * 2, s * 2);
    } else if (type === 'item') {
      const s = rr * 1.02;
      ctx.moveTo(n.x, n.y - s); ctx.lineTo(n.x + s, n.y);
      ctx.lineTo(n.x, n.y + s); ctx.lineTo(n.x - s, n.y);
      ctx.closePath();
    } else if (type === 'creature') {
      const s = rr * 1.2;
      ctx.moveTo(n.x, n.y - s);
      ctx.lineTo(n.x + s * 0.94, n.y + s * 0.72);
      ctx.lineTo(n.x - s * 0.94, n.y + s * 0.72);
      ctx.closePath();
    } else {
      ctx.arc(n.x, n.y, rr, 0, Math.PI * 2);
    }
  }

  // 节点内的小类型图标：四类一律绘制；size 给最小可辨尺寸，笔画随节点自适应
  function drawNodeTypeIcon(type, x, y, size) {
    const s = Math.max(size, 6.2);
    ctx.save();
    ctx.translate(x, y);
    // item 节点底色偏浅，金色描边加深一档保证对比；org 用墨青，人物/妖兽用白
    ctx.strokeStyle = type === 'item' ? '#8F6B33' : type === 'org' ? '#3D6B7D' : '#FFFFFF';
    ctx.lineWidth = Math.max(0.85, s * 0.08);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    if (type === 'character') {
      ctx.arc(0, -s * 0.15, s * 0.16, 0, Math.PI * 2);
      ctx.moveTo(-s * 0.32, s * 0.38);
      ctx.quadraticCurveTo(-s * 0.3, s * 0.03, 0, s * 0.03);
      ctx.quadraticCurveTo(s * 0.3, s * 0.03, s * 0.32, s * 0.38);
    } else if (type === 'org') {
      ctx.moveTo(-s * 0.4, -s * 0.04); ctx.lineTo(0, -s * 0.32); ctx.lineTo(s * 0.4, -s * 0.04);
      ctx.moveTo(-s * 0.3, s * 0.02); ctx.lineTo(-s * 0.3, s * 0.38);
      ctx.moveTo(s * 0.3, s * 0.02); ctx.lineTo(s * 0.3, s * 0.38);
      ctx.moveTo(-s * 0.12, s * 0.38); ctx.lineTo(-s * 0.12, s * 0.16);
      ctx.lineTo(s * 0.12, s * 0.16); ctx.lineTo(s * 0.12, s * 0.38);
      ctx.moveTo(-s * 0.44, s * 0.43); ctx.lineTo(s * 0.44, s * 0.43);
    } else if (type === 'item') {
      ctx.moveTo(-s * 0.25, s * 0.34); ctx.lineTo(s * 0.27, -s * 0.32);
      ctx.lineTo(s * 0.38, -s * 0.1); ctx.lineTo(-s * 0.06, s * 0.4); ctx.closePath();
    } else if (type === 'creature') {
      ctx.moveTo(-s * 0.3, s * 0.02);
      ctx.quadraticCurveTo(-s * 0.44, s * 0.3, -s * 0.14, s * 0.34);
      ctx.lineTo(s * 0.14, s * 0.34);
      ctx.quadraticCurveTo(s * 0.44, s * 0.3, s * 0.3, s * 0.02);
      ctx.moveTo(-s * 0.36, -s * 0.2); ctx.arc(-s * 0.36, -s * 0.2, s * 0.1, 0, Math.PI * 2);
      ctx.moveTo(0, -s * 0.3); ctx.arc(0, -s * 0.3, s * 0.11, 0, Math.PI * 2);
      ctx.moveTo(s * 0.36, -s * 0.2); ctx.arc(s * 0.36, -s * 0.2, s * 0.1, 0, Math.PI * 2);
    }
    ctx.stroke();
    ctx.restore();
  }

  function draw() {
    if (W <= 0) return;
    const now = performance.now();
    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.translate(view.x, view.y);
    ctx.scale(view.k, view.k);

    const focus = hoverId || selectId;
    const hot = focus ? new Set([focus, ...(adj.get(focus) || [])]) : null;


    links.forEach(l => {
      if (!visibleLink(l)) return;
      const st = REL_STYLE[l.type] || REL_STYLE.social;
      const sameGroup = l.s.ref.group === l.t.ref.group;
      const isHover = l === hoverLink;
      const target = (!focus || (hot.has(l.s.id) && hot.has(l.t.id))) ? 1 : 0;
      l.actT += (target - l.actT) * 0.15;
      ctx.beginPath();
      ctx.strokeStyle = isHover ? st.color : mixHex('#F0ECE2', st.color, l.actT);
      ctx.lineWidth = st.width * (0.7 + 0.3 * l.actT) * (sameGroup ? 1 : 0.78) * (isHover ? 1.9 : 1);
      ctx.globalAlpha = isHover ? 0.96 : (focus ? (0.06 + 0.94 * l.actT) : (sameGroup ? 0.52 : 0.22));
      ctx.setLineDash(st.dash);
      ctx.moveTo(l.s.x, l.s.y);
      ctx.lineTo(l.t.x, l.t.y);
      ctx.stroke();
    });
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;

    nodes.forEach(n => {
      if (!visibleNode(n)) return;
      const targetDim = (focus && !hot.has(n.id)) ? 1 : 0;
      n.dimT += (targetDim - n.dimT) * 0.16;
      const targetSel = n.id === selectId ? 1 : 0;
      n.selT += (targetSel - n.selT) * 0.18;

      const color = GROUP_COLOR[n.ref.group] || '#999';
      const type = n.ref.type;
      const breathe = 1 + n.selT * (0.055 + 0.022 * Math.sin(now / 320));
      const rr = n.r * breathe * (type === 'org' ? 1.02 : type === 'item' ? 0.88 : type === 'creature' ? 0.98 : 1);
      ctx.globalAlpha = 1 - n.dimT * 0.72;

      // 选中节点外圈呼吸环
      if (n.selT > 0.015) {
        ctx.beginPath();
        ctx.arc(n.x, n.y, rr + 4 + 4 * n.selT, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(43,42,38,${0.16 * n.selT})`;
        ctx.lineWidth = 1.1;
        ctx.stroke();
      }

      if (type === 'org') {
        nodePath(n, rr);
        ctx.fillStyle = mixHex('#FFFFFF', color, 0.2);
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.7;
        ctx.stroke();
      } else if (type === 'item') {
        nodePath(n, rr);
        ctx.fillStyle = mixHex('#FFFFFF', color, 0.5);
        ctx.fill();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.1;
        ctx.stroke();
      } else {
        nodePath(n, rr);
        ctx.fillStyle = color;
        ctx.fill();
        if (type === 'creature') {
          ctx.strokeStyle = mixHex(color, '#2B2A26', 0.28);
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }

      // character / org / item / creature 四类一律绘制类型图标，不再按度数分两套阈值
      drawNodeTypeIcon(type, n.x, n.y, Math.max(rr * 0.96, 6.4));

      if (n.selT > 0.05) {
        nodePath(n, rr);
        ctx.lineWidth = 1.4 + 1.1 * n.selT;
        ctx.strokeStyle = `rgba(43,42,38,${0.4 + 0.55 * n.selT})`;
        ctx.stroke();
      } else if (n.id === selectId) {
        nodePath(n, rr);
        ctx.lineWidth = 2.5;
        ctx.strokeStyle = '#2B2A26';
        ctx.stroke();
      }

      if (!targetDim && (type === 'org' || n.d >= 8 || n.selT > 0.2 || view.k > 1.45)) {
        ctx.globalAlpha = (1 - n.dimT) * (0.55 + 0.45 * n.selT);
        ctx.save();
        ctx.translate(n.x, n.y + rr + 11 / Math.max(view.k, 0.5));
        ctx.scale(1 / view.k, 1 / view.k);
        ctx.font = `${n.selT > 0.2 ? '600 ' : ''}10.5px -apple-system, "PingFang SC", sans-serif`;
        ctx.fillStyle = '#2B2A26';
        ctx.textAlign = 'center';
        ctx.fillText(n.name, 0, 0);
        ctx.restore();
      }
    });
    ctx.globalAlpha = 1;

    // 点击/切换节点时的扩散波纹
    for (let i = ripples.length - 1; i >= 0; i--) {
      const r = ripples[i];
      r.t += 0.026;
      if (r.t >= 1) { ripples.splice(i, 1); continue; }
      const n = r.n;
      ctx.beginPath();
      ctx.arc(n.x, n.y, n.r + 5 + r.t * 34, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(43,42,38,${(1 - r.t) * 0.38})`;
      ctx.lineWidth = 1.4 * (1 - r.t) + 0.4;
      ctx.stroke();
    }
    ctx.restore();

    ctx.save();
    drawRelationLabels(focus, hot);
    drawLinkTooltip();
    ctx.restore();
  }

  function loop() {
    stepCamera(performance.now());
    tick();
    draw();
    requestAnimationFrame(loop);
  }



/* Novel Atlas viewer · 图谱交互与详情面板
   职责：命中测试 / 拖拽 / 选择 / 侧栏详情 */
  function toWorld(px, py) { return { x: (px - view.x) / view.k, y: (py - view.y) / view.k }; }
  function toScreen(n) { return { x: n.x * view.k + view.x, y: n.y * view.k + view.y }; }
  function relLabel(l) { return l.ref.label || REL_CN[l.type] || '关系'; }

  function pickLink(px, py) {
    let best = null, bestD = 5.5;
    links.forEach(l => {
      if (!visibleLink(l)) return;
      const a = toScreen(l.s), b = toScreen(l.t);
      const vx = b.x - a.x, vy = b.y - a.y;
      const len2 = vx * vx + vy * vy || 1;
      const t = Math.max(0, Math.min(1, ((px - a.x) * vx + (py - a.y) * vy) / len2));
      const qx = a.x + vx * t, qy = a.y + vy * t;
      const d = Math.hypot(px - qx, py - qy);
      if (d < bestD) { bestD = d; best = l; }
    });
    return best;
  }
  function pick(px, py) {
    const p = toWorld(px, py);
    let best = null, bestD = Infinity;
    nodes.forEach(n => {
      if (!visibleNode(n)) return;
      const d = Math.hypot(n.x - p.x, n.y - p.y);
      if (d < n.r + 6 && d < bestD) { bestD = d; best = n; }
    });
    return best;
  }

  let dragNode = null, panning = false, last = null, moved = false, clickedEmpty = false;
  let pressNode = null;              // 按下时命中的节点：抬手没移动就直接选中
  const activePointers = new Map();  // pointerId → { x, y }，双指缩放用
  let pinch = null;                  // { d, k, world }：起始指距、起始缩放、锚点世界坐标

  function canvasPos(e) {
    const rect = canvas.getBoundingClientRect();
    return { x: e.clientX - rect.left, y: e.clientY - rect.top };
  }
  function pinchAnchor() {
    const [a, b] = [...activePointers.values()];
    const rect = canvas.getBoundingClientRect();
    const mx = (a.x + b.x) / 2 - rect.left, my = (a.y + b.y) / 2 - rect.top;
    return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, k: view.k, world: toWorld(mx, my) };
  }
  function endGesture() {
    dragNode = null; panning = false; last = null;
    clickedEmpty = false; pressNode = null;
    canvas.classList.remove('dragging');
  }

  canvas.addEventListener('pointerdown', e => {
    const mouse = e.pointerType === 'mouse';
    if (mouse && e.button !== 0 && e.button !== 2) return;   // 只认左键与右键
    if (!mouse) e.preventDefault();   // 触屏：别让页面滚动/缩放抢走手势
    camAnim = null;
    activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* 老浏览器忽略 */ }

    // 第二根手指落下：进入双指缩放，丢掉单指状态
    if (activePointers.size === 2) {
      endGesture();
      pinch = pinchAnchor();
      hoverId = hoverLink = null;
      canvas.classList.add('dragging');
      return;
    }
    if (activePointers.size > 2) return;

    const p = canvasPos(e);
    const n = pick(p.x, p.y);
    moved = false;
    if (mouse && e.button === 2) {
      // 右键与地图一致：只平移，不抓节点、不选中，也不弹浏览器菜单
      dragNode = null; pressNode = null; clickedEmpty = false;
      panning = true; last = { x: e.clientX, y: e.clientY };
    } else if (mouse && n) {
      clickedEmpty = false; pressNode = n;
      dragNode = n; n.fixed = true; n._px = e.clientX; n._py = e.clientY;
    } else if (mouse) {
      clickedEmpty = true; pressNode = null;
      panning = true; last = { x: e.clientX, y: e.clientY };
    } else {
      // 触屏：单指一律平移，轻点才选中 —— 否则按在节点上就再也拖不动图了
      pressNode = n; clickedEmpty = !n; dragNode = null;
      panning = true; last = { x: e.clientX, y: e.clientY };
      hoverId = hoverLink = null;
    }
    canvas.classList.add('dragging');
  });

  // canvas 会被浏览器当成「图片」，右键默认弹「图片另存为 / 复制图片」。
  // 地图早就阻止了，图谱这里补上；右键拖拽的平移逻辑在上面。
  canvas.addEventListener('contextmenu', e => e.preventDefault());

  window.addEventListener('pointermove', e => {
    if (activePointers.has(e.pointerId)) activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });

    // 双指缩放：以两指中点为锚，缩放同时跟随中点平移
    if (pinch && activePointers.size >= 2) {
      const [a, b] = [...activePointers.values()];
      const rect = canvas.getBoundingClientRect();
      const mx = (a.x + b.x) / 2 - rect.left, my = (a.y + b.y) / 2 - rect.top;
      const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
      const fit = view.fitK || view.k || 1;
      const z = Math.max(0.35, Math.min(6, (pinch.k / fit) * (d / pinch.d)));
      view.k = fit * z;
      view.x = mx - pinch.world.x * view.k;
      view.y = my - pinch.world.y * view.k;
      return;
    }

    if (dragNode) {
      const p = canvasPos(e);
      if (Math.hypot(e.clientX - dragNode._px, e.clientY - dragNode._py) > 3) moved = true;
      const w = toWorld(p.x, p.y);
      dragNode.x = w.x; dragNode.y = w.y;
      alpha = Math.max(alpha, 0.28);
      return;
    }
    if (panning && last) {
      view.x += e.clientX - last.x; view.y += e.clientY - last.y;
      last = { x: e.clientX, y: e.clientY }; moved = true;
      return;
    }
    // 以下只服务鼠标悬停：触屏没有 hover，别在拖动时反复算命中
    if (e.pointerType !== 'mouse' || e.target !== canvas) { hoverId = null; hoverLink = null; return; }
    const p = canvasPos(e);
    if (p.x < 0 || p.y < 0 || p.x > W || p.y > H) { hoverId = null; hoverLink = null; return; }
    const n = pick(p.x, p.y);
    hoverId = n ? n.id : null;
    hoverLink = n ? null : pickLink(p.x, p.y);
    pointer = { x: p.x, y: p.y };
    canvas.style.cursor = (n || hoverLink) ? 'pointer' : 'grab';
  });

  function onPointerEnd(e) {
    if (!activePointers.has(e.pointerId)) return;   // 只处理自己按下过的指针
    activePointers.delete(e.pointerId);
    try { canvas.releasePointerCapture(e.pointerId); } catch (err) { /* 指针已释放 */ }

    if (pinch) {
      if (activePointers.size >= 2) { pinch = pinchAnchor(); return; }
      pinch = null;
      if (activePointers.size === 1) {
        // 还剩一指：以它当前位置继续平移，避免抬手瞬间图跳一下
        const [p] = [...activePointers.values()];
        dragNode = null; panning = true; moved = true;
        last = { x: p.x, y: p.y };
        return;
      }
      endGesture();
      return;
    }

    if (dragNode) {
      const n = dragNode;
      const dist = Math.hypot(e.clientX - n._px, e.clientY - n._py);
      if (dist < 6) select(n.id); else n.fixed = false;
    } else if (pressNode && !moved) {
      select(pressNode.id);                    // 触屏轻点节点
    } else if (clickedEmpty && !moved) {
      selectId = null; closePanel();
    }
    endGesture();
  }
  window.addEventListener('pointerup', onPointerEnd);
  window.addEventListener('pointercancel', onPointerEnd);

  canvas.addEventListener('wheel', e => {
    e.preventDefault();
    camAnim = null;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    const before = toWorld(mx, my);
    // 倍数作用于「适配比例」，与地图 zoomMapBy 同一套语义。
    // fitView 算出的 k 随节点分布与视口在 0.42–1.4 之间浮动，用绝对上限（原 3.2）
    // 会让布局紧凑的书只能放大一点点，布局稀疏的书又能放到很大。
    const fit = view.fitK || view.k || 1;
    const z = Math.max(0.35, Math.min(6, (view.k / fit) * (e.deltaY < 0 ? 1.1 : 0.9)));
    view.k = fit * z;
    const after = toWorld(mx, my);
    view.x += (after.x - before.x) * view.k;
    view.y += (after.y - before.y) * view.k;
  }, { passive: false });

  canvas.addEventListener('dblclick', () => {
    nodes.forEach(n => { n.fixed = false; });
    alpha = 0.5;
    setTimeout(fitView, 60);
  });

  /* ================= 详情面板 ================= */
  const panel = document.getElementById('panel');
  const panelBody = document.getElementById('panelBody');

  function closePanel() {
    panel.classList.remove('open');
    selectId = null;
  }
  function animatePanelBody() {
    panelBody.classList.remove('switch-in');
    void panelBody.offsetWidth;
    panelBody.classList.add('switch-in');
  }
  document.getElementById('panelClose').addEventListener('click', closePanel);

  function relColor(t) { return (REL_STYLE[t] || REL_STYLE.social).color; }

  function fillPowerHistory(host, e) {
    const h = e.power_history || [];
    if (!h.length) { host.remove(); return; }
    const list = host.querySelector('.power-list');
    h.forEach(p => {
      const row = tplEl('tpl-power-history-row');
      row.querySelector('.power-ch').textContent = `第 ${p.ch} 章`;
      row.querySelector('.power-realm').textContent = powerFull(p);
      if (p.note) row.querySelector('.power-note').textContent = ' · ' + p.note;
      else row.querySelector('.power-note').remove();
      list.append(row);
    });
  }

  function select(id, opts = {}) {
    const rec = allById.get(id);
    if (!rec) return;
    if (rec._kind !== 'entity') { renderLite(rec); return; }
    ensureNodeVisible(id);
    selectId = id;
    const e = rec;
    const neighbors = links.filter(l => l.s.id === id || l.t.id === id)
      .map(l => ({ other: l.s.id === id ? l.t : l.s, rel: l.ref }))
      .sort((a, b) => (b.rel.weight || 0) - (a.rel.weight || 0));

    const power = powerAt(id);
    const myForeshadows = FORESHADOWS.filter(f =>
      (f.content || '').includes(e.name) ||
      (f.note || '').includes(e.name));

    panelBody.replaceChildren(cloneTpl('tpl-panel-entity'));
    const iconHost = panelBody.querySelector('.ent-icon-lg');
    const ic = entityIcon(e.type, 'entity-icon-lg');
    if (ic) iconHost.append(ic);
    panelBody.querySelector('.ent-name-text').textContent = e.name;
    panelBody.querySelector('.ent-meta').textContent =
      `${TYPE_NAME[e.type] || ''} · 第 ${e.first_ch} 章登场${e.last_ch ? ` · 第 ${e.last_ch} 章退场` : ''}` +
      `${power ? ` · 当前 ${powerFull(power)}` : ''}`;
    const grp = panelBody.querySelector('.chip.grp');
    grp.style.background = GROUP_COLOR[e.group] || '#999';
    grp.textContent = e.group;
    const aliasHost = panelBody.querySelector('.alias-chips');
    (e.aliases || []).forEach(a => {
      const chip = tplEl('tpl-chip');
      chip.textContent = a;
      aliasHost.append(chip);
    });
    const descEl = panelBody.querySelector('.ent-desc');
    descEl.textContent = e.desc || '';
    const badge = textSafetyBadge(e);
    if (badge) descEl.append(badge);

    const attrsSec = panelBody.querySelector('.ent-attrs');
    if (e.attrs) {
      const attrsEl = attrsSec.querySelector('.attrs');
      Object.entries(e.attrs).forEach(([k, v], i) => {
        if (i) attrsEl.append(document.createElement('br'));
        const pair = cloneTpl('tpl-attr-pair');
        pair.querySelector('b').textContent = k;
        pair.querySelector('span').textContent = ' · ' + v;
        attrsEl.append(pair);
      });
    } else attrsSec.remove();

    fillPowerHistory(panelBody.querySelector('.ent-power-history'), e);
    panelBody.querySelector('.ent-rel-title').textContent = `关系 · ${neighbors.length}`;
    const relHost = panelBody.querySelector('.ent-relations');
    neighbors.forEach(n => {
      const item = tplEl('tpl-rel-item');
      item.dataset.goto = n.other.id;
      item.querySelector('.rel-dot').style.background = relColor(n.rel.type);
      const nameEl = item.querySelector('.rel-name');
      const rowIcon = entityIcon(n.other.ref.type, 'entity-icon-sm');
      if (rowIcon) nameEl.append(rowIcon);
      nameEl.append(document.createTextNode(n.other.name));
      item.querySelector('.rel-label').textContent = n.rel.label || REL_CN[n.rel.type] || '';
      relHost.append(item);
    });

    const fsTitle = panelBody.querySelector('.ent-fs-title');
    const fsHost = panelBody.querySelector('.ent-foreshadows');
    if (myForeshadows.length) {
      myForeshadows.forEach(f => {
        const item = tplEl('tpl-rel-item');
        item.querySelector('.rel-dot').style.background = STATUS_META[fsStatus(f)].color;
        const nameEl = item.querySelector('.rel-name');
        nameEl.style.fontSize = '12px';
        nameEl.textContent = f.content;
        item.querySelector('.rel-label').remove();
        fsHost.append(item);
      });
    } else {
      fsTitle.remove();
      fsHost.remove();
    }
    panel.classList.add('open');
    animatePanelBody();
    const picked = nodeById.get(id);
    pulseNode(picked);
    if (opts.center && picked) centerOn(picked, true);
    panelBody.querySelectorAll('[data-goto]').forEach(el => {
      el.addEventListener('click', () => {
        const t = el.getAttribute('data-goto');
        select(t, { center: true });
      });
    });
  }

  function renderLite(r) {
    const kindCn = r.type === 'org' ? '势力' : r._kind === 'place' ? '地点' : '设定';
    panelBody.replaceChildren(cloneTpl('tpl-panel-lite'));
    const iconHost = panelBody.querySelector('.ent-icon-lg');
    const ic = r.type ? entityIcon(r.type, 'entity-icon-lg') : null;
    if (ic) iconHost.append(ic);
    panelBody.querySelector('.ent-name-text').textContent = r.name;
    panelBody.querySelector('.ent-meta').textContent =
      `${r.type ? TYPE_NAME[r.type] : kindCn} · 第 ${r.first_ch || '?'} 章出现`;
    const extra = panelBody.querySelector('.lite-extra');
    if (r.parent) {
      const p = allById.get(r.parent);
      if (p) {
        const line = tplEl('tpl-chip-line');
        line.querySelector('.chip').textContent = `上级：${p.name}`;
        extra.append(line);
      }
    }
    if (r._kind === 'concept' && r.kind) {
      const line = tplEl('tpl-chip-line');
      line.querySelector('.chip').textContent =
        { worldview: '世界观', golden_finger: '金手指', technique: '功法',
          item_grade: '品阶', organization_rule: '组织规则', prophecy: '预言' }[r.kind] || r.kind;
      extra.append(line);
    }
    panelBody.querySelector('.ent-desc').textContent = r.desc || '';

    const rulesSec = panelBody.querySelector('.lite-rules');
    if (r.rules && r.rules.length) {
      const host = rulesSec.querySelector('.attrs');
      r.rules.forEach((x, i) => {
        if (i) host.append(document.createElement('br'));
        host.append(document.createTextNode('· ' + x));
      });
    } else rulesSec.remove();
    const limitsSec = panelBody.querySelector('.lite-limits');
    if (r.limits && r.limits.length) {
      const host = limitsSec.querySelector('.attrs');
      host.style.color = '#A6314A';
      r.limits.forEach((x, i) => {
        if (i) host.append(document.createElement('br'));
        host.append(document.createTextNode('· ' + x));
      });
    } else limitsSec.remove();
    panel.classList.add('open');
    animatePanelBody();
  }



/* Novel Atlas viewer · 视图切换、总览与疑点
   职责：setView / 首页 / 疑点索引 */
  /* ================= 视图切换 ================= */
  const stage = document.getElementById('stage');
  const views = {
    home: document.getElementById('home'),
    graph: stage,
    wiki: document.getElementById('wiki'),
    geo: document.getElementById('geo'),
    map: document.getElementById('map'),
    power: document.getElementById('power'),
    rhythm: document.getElementById('rhythm'),
    realms: document.getElementById('realms'),
    foreshadow: document.getElementById('foreshadow'),
    anomalies: document.getElementById('anomalies')
  };
  const VIEW_LABEL = {
    home: '总览', graph: '图谱', wiki: '百科', geo: '地点志', map: '地图',
    power: '版图', rhythm: '节奏', realms: '境界', foreshadow: '伏笔', anomalies: '疑点'
  };
  const isView = v => typeof v === 'string' &&
    Object.prototype.hasOwnProperty.call(VIEW_LABEL, v);
  let curView = 'home';

  /** URL 是视图的真相来源：?view=graph。
      同时兼容 #graph / #view=graph 这类把状态塞进 hash 的地址（hash 视为手动指定，优先）。 */
  function readViewParam() {
    let v = new URLSearchParams(location.search).get('view');
    const h = String(location.hash || '').replace(/^#\/?/, '');
    if (/^view=/.test(h)) v = h.slice(5);
    else if (isView(h)) v = h;
    return isView(v) ? v : 'home';
  }

  /** 只改地址栏：不刷新、不新增历史，刷新与分享都停在当前视图 */
  function syncViewUrl(v) {
    try {
      const url = new URL(location.href);
      if (v === 'home') url.searchParams.delete('view');
      else url.searchParams.set('view', v);
      // 进度也写进地址：任意时刻复制链接，对方看到的都是同一章
      url.searchParams.set('cutoff', String(cutoff));
      // 把 hash 里遗留的 atlas 状态迁回查询串并清掉，地址栏只保留一份真相
      const frag = String(location.hash || '').replace(/^#\/?/, '');
      const legacyCut = frag.match(/^cutoff[-=](\d+)/);
      if (legacyCut) url.searchParams.set('cutoff', legacyCut[1]);
      if (isView(frag) || /^(?:view=|cutoff[-=])/.test(frag)) url.hash = '';
      history.replaceState(null, '', url.toString());
    } catch (e) { /* file:// 等环境不支持时静默忽略，不影响页面 */ }
  }

  function setView(v) {
    if (!isView(v)) v = 'home';
    curView = v;
    syncViewUrl(v);
    if (D.meta && D.meta.title) {
      document.title = `${D.meta.title} · ${VIEW_LABEL[v]} · 小说设定地图集`;
    }
    Object.keys(views).forEach(k => { views[k].hidden = k !== v; });
    document.querySelectorAll('.tab').forEach(t =>
      t.classList.toggle('on', t.dataset.view === v));
    if (v === 'home') renderHome();
    if (v === 'graph') { resize(); alpha = Math.max(alpha, 0.3); }
    if (v === 'wiki') renderWiki();
    if (v === 'geo') renderGeo();
    if (v === 'map') renderMap();
    if (v === 'power') renderPower();
    if (v === 'rhythm') renderRhythm();
    if (v === 'realms') renderRealms();
    if (v === 'foreshadow') renderForeshadow();
    if (v === 'anomalies') renderAnomalies();
  }
  document.querySelectorAll('.tab').forEach(t =>
    t.addEventListener('click', () => setView(t.dataset.view)));
  // 手动改 hash（或在地址被外部重写时）也能切视图：#graph / #view=map
  window.addEventListener('hashchange', () => {
    const v = readViewParam();
    if (v !== curView) setView(v);
  });

  /* ================= 总览 ================= */

  /* ---------- 证据覆盖率 ----------
     读者可见指标：多少条目真的带坐标，而不是只听「有证据」。
     口径：实体/地点看首现章；关系看首现章 + 证据坐标；伏笔看埋设章 + 埋设段落。
     全部按当前阅读进度统计，所以拖动进度条会一起变。 */
  const posInt = n => typeof n === 'number' && Number.isFinite(n) && n > 0;
  // 证据统一是 {coordinate, quote}；coordText/paraText 只认坐标写法。
  const coordOf = ev => typeof ev === 'string' ? ev.trim()
    : (ev && typeof ev.coordinate === 'string' ? ev.coordinate.trim() : '');
  const coordText = ev => /^ch\d+(?::p\d+)?$/i.test(coordOf(ev));
  const paraText = ev => /^ch\d+:p\d+$/i.test(coordOf(ev));

  function evidenceCoverage() {
    const rows = [
      { key: '实体', list: D.entities, ok: e => posInt(e.first_ch) },
      { key: '关系', list: D.relations,
        ok: r => posInt(r.first_ch) || (r.evidence || []).some(coordText),
        para: r => (r.evidence || []).some(paraText) },
      { key: '地点', list: D.places, ok: p => posInt(p.first_ch) },
      { key: '伏笔', list: D.foreshadows,
        ok: f => posInt(f.plant_ch) || coordText(f.plant_evidence),
        para: f => paraText(f.plant_evidence) }
    ].map(r => {
      const total = r.list.length;
      const coord = r.list.filter(r.ok).length;
      return { key: r.key, total, coord, para: r.para ? r.list.filter(r.para).length : null };
    });
    const total = rows.reduce((n, r) => n + r.total, 0);
    const coord = rows.reduce((n, r) => n + r.coord, 0);
    const paraTotal = rows.reduce((n, r) => n + (r.para === null ? 0 : r.total), 0);
    const para = rows.reduce((n, r) => n + (r.para === null ? 0 : r.para), 0);
    return { rows, total, coord, para, paraTotal, pct: total ? Math.round(coord / total * 100) : 0 };
  }

  function evidenceCard(ev) {
    const paraRows = ev.rows.filter(r => r.para !== null);
    const note = ev.total
      ? (paraRows.length
        ? `段级坐标（chN:pM）：${paraRows.map(r => `${r.key} ${r.para}/${r.total}`).join(' · ')}。`
        : '坐标精确到章节。')
      : '当前进度还没有可统计的条目。';
    const gap = ev.total - ev.coord;
    const card = tplEl('tpl-evidence-card');
    if (gap) card.classList.add('warn');
    card.querySelector('.evidence-pct').textContent = ev.pct + '%';
    card.querySelector('.evidence-bar i').style.width = ev.pct + '%';
    const grid = card.querySelector('.evidence-grid');
    ev.rows.forEach(r => {
      const row = tplEl('tpl-evidence-row');
      row.querySelector('b').textContent = r.key;
      row.querySelector('.ev-values').textContent = ` ${r.coord} / ${r.total}`;
      grid.append(row);
    });
    card.querySelector('.evidence-note').textContent = (gap
      ? `${gap} 条缺章节坐标，已在覆盖率里扣除；其余都能回到原文。`
      : `全部 ${ev.total} 条记录都带章节坐标。`) + note;
    return card;
  }

  function renderHome() {
    const home = views.home;
    if (!home) return;
    const chars = D.entities.filter(e => e.type === 'character');
    const anomalyN = (D.anomalies || []).length;
    const anomalyNote = (D._anomalyMeta && D._anomalyMeta.disabled_reason) || '';
    const mapLevel = (D._mapLevels && D._mapLevels.global) || 'M1';
    const meta = FULL_D.meta || {};
    const done = (meta.coverage && meta.coverage.chapters_done) || maxChapter(FULL_D);
    const total = meta.chapters || maxChapter(FULL_D);
    const entries = [
      ['graph', '人物图谱', `${chars.length} 个角色`, '按关系网络看人，点击节点看档案'],
      ['wiki', '设定百科', `${D.concepts.length} 条设定`, '人物、势力、地点、概念、境界速查'],
      ['geo', '地点志', `${placeRealCount()} 个地点`, '按 L1–L4 地理层级展开，带首现章与证据'],
      ['map', `世界地图`, `${mapLevel} 证据等级`, '按阅读进度显示地点与路线，不剧透'],
      ['power', '势力版图', `${D.entities.filter(e => e.type === 'org').length} 个势力`, '据点、同盟、敌对与未归属缺口'],
      ['rhythm', '节奏曲线', `${D.chapters.length} 章`, '钩子率、爽点间隔、张力与章末钩子'],
      ['realms', '境界轨迹', `${D.realms.length} 级体系`, '每个角色的突破章与越级战斗'],
      ['foreshadow', '伏笔台账', `${D.foreshadows.length} 条`, '埋设、回收、沉默时长与原文证据']
    ];
    home.replaceChildren(cloneTpl('tpl-home'));
    home.querySelector('.home-title').textContent = meta.title || '未命名';
    home.querySelector('.home-sub').textContent =
      meta.note || '把一本已完结的小说拆成可查询、可追溯的世界档案。';
    home.querySelector('.hm-author').textContent = meta.author || '';
    home.querySelector('.hm-genre').textContent =
      [meta.genre, meta.platform].filter(Boolean).join(' · ');
    home.querySelector('.hm-status').textContent = String(meta.status || '完结');
    home.querySelector('.hm-size').textContent =
      `${(meta.chars / 10000).toFixed(0)} 万字 · 全书 ${total} 章`;
    home.querySelector('.hm-done').textContent = String(done);
    home.querySelector('.hm-total').textContent = String(total);

    const banner = home.querySelector('.analysis-banner');
    if (anomalyNote) banner.querySelector('.analysis-banner-text').textContent = anomalyNote;
    else banner.remove();

    home.querySelector('.home-now-ch').textContent = `第 ${cutoff} 章`;
    home.querySelector('.home-now-note').textContent = cutoff < maxChapter(FULL_D)
      ? '后续内容已锁定，拖动上方进度条继续'
      : done < total ? `档案覆盖到第 ${done} 章；后续尚未分析` : '全书已解锁，可随意回看章节';

    const anomalyCard = home.querySelector('.home-anomaly-card');
    if (anomalyN) anomalyCard.classList.add('alarm');
    anomalyCard.querySelector('.home-anomaly-n').textContent = `${anomalyN} 条`;
    home.querySelector('.home-fs-paid').textContent =
      `${D.foreshadows.filter(f => f.payoff_ch).length} 条已回收`;
    home.querySelector('.home-fs-open').textContent =
      `${D.foreshadows.filter(f => !f.payoff_ch).length} 条在当前进度仍未回收`;
    home.querySelector('.home-map-level').textContent = mapLevel;
    home.querySelector('.home-map-reason').textContent =
      D._mapLevels ? D._mapLevels.reason : '按地图证据自动分级';

    home.querySelector('.home-evidence').append(evidenceCard(evidenceCoverage()));

    const entryHost = home.querySelector('.home-entries');
    entries.forEach(([v, title, count, desc]) => {
      const card = tplEl('tpl-home-entry');
      card.dataset.homeView = v;
      card.querySelector('.hc-k').textContent = count;
      card.querySelector('.hc-v').textContent = title;
      card.querySelector('.hc-n').textContent = desc;
      entryHost.append(card);
    });

    home.querySelector('.home-note-cut').textContent = String(cutoff);
    home.querySelectorAll('[data-home-view]').forEach(el => {
      el.addEventListener('click', () => setView(el.dataset.homeView));
    });
  }

  /* ================= 疑点索引 ================= */
  let anomalyFilter = 'all';
  const anomalyStateKey = id => 'novel-atlas.anomaly.' + id;
  function anomalyState(id) {
    try { return localStorage.getItem(anomalyStateKey(id)) || ''; } catch (e) { return ''; }
  }
  function setAnomalyState(id, state) {
    try { localStorage.setItem(anomalyStateKey(id), state); } catch (e) {}
    renderAnomalies();
  }
  function renderAnomalies() {
    const wrap = views.anomalies;
    if (!wrap) return;
    const all = D.anomalies || [];
    const sev = { high: 0, warning: 0, info: 0 };
    all.forEach(a => { sev[a.severity] = (sev[a.severity] || 0) + 1; });
    const filtered = anomalyFilter === 'warning'
      ? all.filter(a => a.severity !== 'info')
      : anomalyFilter === 'foreshadow'
        ? all.filter(a => a.kind === 'foreshadow_unresolved')
        : anomalyFilter === 'other'
          ? all.filter(a => a.kind !== 'foreshadow_unresolved' && a.kind !== 'entity_after_last')
          : all;
    const note = (D._anomalyMeta && D._anomalyMeta.disabled_reason) || '';
    wrap.replaceChildren(cloneTpl('tpl-anomalies'));
    wrap.querySelector('h2 .n').textContent = `${all.length} 条 · 第 1–${cutoff} 章范围内`;
    const banner = wrap.querySelector('.analysis-banner');
    if (note) banner.querySelector('.analysis-banner-text').textContent = note;
    else banner.remove();
    wrap.querySelector('.anomaly-sev-high').textContent = String(sev.high || 0);
    wrap.querySelector('.anomaly-sev-warning').textContent = String(sev.warning || 0);
    wrap.querySelector('.anomaly-sev-info').textContent = String(sev.info || 0);

    const toolbar = wrap.querySelector('.power-toolbar');
    [['all', '全部'], ['warning', '高优先/待复核'], ['foreshadow', '伏笔未回收'], ['other', '其他线索']]
      .forEach(([k, n]) => {
        const b = tplEl('tpl-anomaly-filter');
        b.textContent = n;
        b.dataset.anomalyFilter = k;
        if (anomalyFilter === k) b.classList.add('on');
        toolbar.append(b);
      });

    const list = wrap.querySelector('.anomaly-list');
    if (!filtered.length) {
      list.append(cloneTpl('tpl-anomaly-empty'));
    } else {
      filtered.forEach(a => {
        const state = anomalyState(a.id);
        const sevCn = { high: '高优先', warning: '待复核', info: '线索' }[a.severity] || a.severity;
        const range = (() => {
          const r = a.chapter_range || [];
          if (!r.length) return '';
          return r[0] === r[r.length - 1] ? String(r[0]) : `${r[0]}–${r[r.length - 1]}`;
        })();
        const card = tplEl('tpl-anomaly-card');
        if (state === 'verified') card.classList.add('verified');
        const sevEl = card.querySelector('.anomaly-sev');
        sevEl.classList.add(a.severity);
        sevEl.textContent = sevCn;
        card.querySelector('.anomaly-kind').textContent = a.kind_cn || a.kind;
        card.querySelector('.anomaly-conf').textContent = `置信 ${a.confidence || '—'}`;
        const rangeEl = card.querySelector('.anomaly-range');
        if (range) rangeEl.textContent = `第 ${range} 章`;
        else rangeEl.remove();
        const stateEl = card.querySelector('.anomaly-state');
        if (state === 'verified') stateEl.textContent = '已核实';
        else if (state === 'rejected') stateEl.textContent = '已标误报';
        else stateEl.remove();
        card.querySelector('.ac-title').textContent = a.title || '';
        card.querySelector('.ac-meta').textContent = a.detail || '';
        const evHost = card.querySelector('.ac-ev');
        if ((a.evidence || []).length) {
          a.evidence.forEach(e => {
            const row = tplEl('tpl-anomaly-ev');
            const btn = row.querySelector('button');
            btn.textContent = e.coordinate || '';
            btn.dataset.anomalyCh = String(e.coordinate || '').replace(/^ch/i, '').split(':')[0];
            row.querySelector('.anomaly-ev-quote').textContent = e.quote || '';
            evHost.append(row);
          });
        } else evHost.textContent = '暂无坐标证据';
        card.querySelector('.ac-note').textContent = a.reader_note || '';
        card.querySelector('[data-anomaly-verify]').dataset.anomalyVerify = a.id;
        card.querySelector('[data-anomaly-reject]').dataset.anomalyReject = a.id;
        list.append(card);
      });
    }
    wrap.querySelectorAll('[data-anomaly-filter]').forEach(b => b.addEventListener('click', () => {
      anomalyFilter = b.dataset.anomalyFilter;
      renderAnomalies();
    }));
    wrap.querySelectorAll('[data-anomaly-verify]').forEach(b => b.addEventListener('click', () => setAnomalyState(b.dataset.anomalyVerify, 'verified')));
    wrap.querySelectorAll('[data-anomaly-reject]').forEach(b => b.addEventListener('click', () => setAnomalyState(b.dataset.anomalyReject, 'rejected')));
    wrap.querySelectorAll('[data-anomaly-ch]').forEach(b => b.addEventListener('click', () => {
      const n = Number(b.dataset.anomalyCh);
      const c = CHAPTERS.find(x => x.ch === n);
      if (c) showChapter(c);
    }));
  }



/* Novel Atlas viewer · 百科与地点志
   职责：百科分页 / 地点树 / 地点详情 */
  /* ================= 百科 ================= */
  const WIKI_PAGE_SIZE = 24;
  let wikiCharPage = 0, wikiOtherPage = 0, wikiPlacePage = 0, wikiConceptPage = 0;

  // 分页片段：百科 / 节奏 / 伏笔三处复用，放在模块作用域
  function pagerEl(total, page, size, attr) {
    const pages = Math.max(1, Math.ceil(total / size));
    if (pages <= 1) return null;
    page = Math.min(Math.max(page, 0), pages - 1);
    let start = Math.max(0, page - 2);
    let end = Math.min(pages, start + 5);
    if (end - start < 5) start = Math.max(0, end - 5);

    const pager = cloneTpl('tpl-pager').firstElementChild;
    const prev = pager.querySelector('.pager-prev');
    const next = pager.querySelector('.pager-next');
    const first = pager.querySelector('.pager-first');
    const last = pager.querySelector('.pager-last');
    const gaps = pager.querySelectorAll('.pager-gap');
    const nums = pager.querySelector('.pager-nums');

    prev.dataset[attr] = page - 1;
    prev.disabled = page === 0;
    next.dataset[attr] = page + 1;
    next.disabled = page >= pages - 1;
    first.dataset[attr] = 0;
    if (start <= 0) { first.remove(); gaps[0].remove(); }
    if (end >= pages) { last.remove(); gaps[1].remove(); }
    else {
      last.dataset[attr] = pages - 1;
      last.textContent = pages;
    }

    for (let i = start; i < end; i++) {
      const b = tplEl('tpl-pager-num');
      b.dataset[attr] = i;
      b.textContent = i + 1;
      if (i === page) b.classList.add('on');
      nums.append(b);
    }
    pager.querySelector('.pager-total').textContent = `共 ${total} 条`;
    return pager;
  }

  function renderWiki() {

  const WIKI_PAGE_SIZE = 24;
    const scrollTop = views.wiki.scrollTop;
    const chars = D.entities.filter(e => e.type === 'character');
    const others = D.entities.filter(e => e.type !== 'character');
    const charPages = Math.max(1, Math.ceil(chars.length / WIKI_PAGE_SIZE));
    const otherPages = Math.max(1, Math.ceil(others.length / WIKI_PAGE_SIZE));
    const placePages = Math.max(1, Math.ceil(D.places.length / WIKI_PAGE_SIZE));
    const conceptPages = Math.max(1, Math.ceil(D.concepts.length / WIKI_PAGE_SIZE));
    wikiCharPage = Math.min(wikiCharPage, charPages - 1);
    wikiOtherPage = Math.min(wikiOtherPage, otherPages - 1);
    wikiPlacePage = Math.min(wikiPlacePage, placePages - 1);
    wikiConceptPage = Math.min(wikiConceptPage, conceptPages - 1);

    const secs = [
      {
        title: '角色', items: chars.slice(wikiCharPage * WIKI_PAGE_SIZE, (wikiCharPage + 1) * WIKI_PAGE_SIZE),
        total: chars.length, page: wikiCharPage, attr: 'wchar', showType: false
      },
      {
        title: '势力 / 器物 / 妖兽', items: others.slice(wikiOtherPage * WIKI_PAGE_SIZE, (wikiOtherPage + 1) * WIKI_PAGE_SIZE),
        total: others.length, page: wikiOtherPage, attr: 'wother', showType: true
      },
      { title: '境界体系', items: REALMS.map(r => ({ id: r.id,
        name: r.kind === 'technique_tier' ? `${r.name}（功法层级）` : r.name,
        desc: r.desc })), total: REALMS.length, showType: false },
      {
        title: '地点', items: D.places.slice(wikiPlacePage * WIKI_PAGE_SIZE, (wikiPlacePage + 1) * WIKI_PAGE_SIZE),
        total: D.places.length, page: wikiPlacePage, attr: 'wplace', showType: false
      },
      {
        title: '设定', items: D.concepts.slice(wikiConceptPage * WIKI_PAGE_SIZE, (wikiConceptPage + 1) * WIKI_PAGE_SIZE),
        total: D.concepts.length, page: wikiConceptPage, attr: 'wconcept', showType: false
      }
    ].filter(s => s.items.length);

    views.wiki.replaceChildren();
    secs.forEach(s => {
      const frag = cloneTpl('tpl-wiki-section');
      frag.querySelector('.wt').textContent = s.title;
      frag.querySelector('h2 .n').textContent = `${s.total} 条` + (s.attr
        ? ` · 第 ${s.page + 1} / ${Math.max(1, Math.ceil(s.total / WIKI_PAGE_SIZE))} 页` : '');
      const grid = frag.querySelector('.grid');
      s.items.forEach(it => {
        const card = tplEl('tpl-wiki-card');
        card.dataset.id = it.id;
        const typeEl = card.querySelector('.card-type');
        if (s.showType && it.type) {
          typeEl.querySelector('.card-type-name').textContent = TYPE_NAME[it.type] || it.type;
          typeEl.prepend(entityIcon(it.type));
        } else typeEl.remove();
        const nameEl = card.querySelector('.n');
        nameEl.textContent = it.name;
        if (!s.showType && it.type) {
          const ic = entityIcon(it.type, 'entity-icon-sm');
          if (ic) nameEl.prepend(ic);
        }
        const descEl = card.querySelector('.d');
        descEl.textContent = (it.desc || '').slice(0, 64);
        const badge = textSafetyBadge(it);
        if (badge) descEl.append(badge);
        grid.append(card);
      });
      if (s.attr) {
        const pager = pagerEl(s.total, s.page, WIKI_PAGE_SIZE, s.attr);
        if (pager) frag.querySelector('.pager-host').append(pager);
      }
      views.wiki.append(frag);
    });

    views.wiki.querySelectorAll('[data-wchar]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      wikiCharPage = +b.dataset.wchar;
      renderWiki();
      const h = views.wiki.querySelectorAll('h2')[0];
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.wiki.querySelectorAll('[data-wother]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      wikiOtherPage = +b.dataset.wother;
      renderWiki();
      const h = views.wiki.querySelectorAll('h2')[1];
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.wiki.querySelectorAll('[data-wplace]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      wikiPlacePage = +b.dataset.wplace;
      renderWiki();
      const h = [...views.wiki.querySelectorAll('h2')].find(x => x.textContent.trim().startsWith('地点'));
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.wiki.querySelectorAll('[data-wconcept]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      wikiConceptPage = +b.dataset.wconcept;
      renderWiki();
      const h = [...views.wiki.querySelectorAll('h2')].find(x => x.textContent.trim().startsWith('设定'));
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.wiki.querySelectorAll('[data-id]').forEach(c => {
      c.addEventListener('click', () => {
        const id = c.dataset.id;
        const rec = allById.get(id);
        if (rec && rec._kind === 'entity') {
          setView('graph');
          select(id, { center: true });
        } else if (rec && rec._kind === 'place') {
          openPlace(id);
        } else if (rec) {
          renderLite(rec);
        } else {
          const r = REALMS.find(x => x.id === id);
          if (r) renderLite({ _kind: 'concept', name: r.name, desc: r.desc, first_ch: r.first_ch });
        }
      });
    });
    views.wiki.scrollTop = scrollTop;
  }

  /* ================= 地点志 ================= */
  /** 默认选中：子树最大的根地点；不依赖任何具体书名或地点 id */
  function defaultGeoPlaceId() {
    let best = placeRoots[0] || null, bestN = -1;
    placeRoots.forEach(root => {
      let n = 0;
      const stack = [root];
      while (stack.length) {
        const x = stack.pop(); n++;
        (placeChildren.get(x.id) || []).forEach(k => stack.push(k));
      }
      if (n > bestN) { bestN = n; best = root; }
    });
    return best ? best.id : '';
  }
  let geoSelected = defaultGeoPlaceId();
  const geoExpanded = new Set([...placeChildren.keys()]);

  function placeOwnerText(p, short) {
    const info = placeOwnerInfo(p);
    if (info.disputed) return short ? '交界' : info.roots.map(o => o.name).join(' / ');
    if (info.special) return info.special;
    if (!info.roots.length) return '未归属';
    const root = info.roots[0];
    if (info.direct && info.direct.id !== root.id) return short ? info.direct.name : root.name + ' · ' + info.direct.name + '辖';
    return root.name;
  }

  function ownerBadgeNodes(info) {
    const out = info.roots.map(o => {
      const b = tplEl('tpl-geo-owner-badge');
      b.textContent = o.name;
      b.dataset.org = o.id;
      return b;
    });
    if (info.disputed) {
      const s = tplEl('tpl-geo-warn-badge');
      s.textContent = '交界 · 双方主张';
      out.push(s);
    }
    if (info.special) {
      const s = tplEl('tpl-geo-warn-badge');
      s.textContent = info.special;
      out.push(s);
    }
    if (!out.length) {
      const s = tplEl('tpl-geo-empty-span');
      s.textContent = '未标注势力归属';
      out.push(s);
    }
    return out;
  }

  function geoRowNodes(p, depth) {
    const kids = placeChildren.get(p.id) || [];
    const st = placeStage(p);
    const info = placeOwnerInfo(p);
    const row = tplEl('tpl-geo-row');
    row.dataset.place = p.id;
    if (p.id === geoSelected) row.classList.add('on');
    row.style.paddingLeft = (11 + depth * 18) + 'px';
    const toggle = row.querySelector('.geo-toggle');
    toggle.dataset.toggle = p.id;
    if (!kids.length) toggle.classList.add('leaf');
    toggle.textContent = geoExpanded.has(p.id) ? '−' : '+';
    row.querySelector('.geo-dot').style.background = st.color;
    row.querySelector('.geo-name').title = p.name;
    row.querySelector('.geo-lv').classList.add('l' + placeLevel(p));
    row.querySelector('.geo-lv').textContent = 'L' + placeLevel(p);
    row.querySelector('.geo-name-text').textContent = p.name;
    row.querySelector('.geo-ch').textContent = p.first_ch ? '第' + p.first_ch + '章' : '—';
    const ownerEl = row.querySelector('.geo-owner');
    if (info.roots.length || info.special) ownerEl.classList.add('owned');
    ownerEl.title = placeOwnerText(p);
    ownerEl.textContent = placeOwnerText(p, true);
    const out = [row];
    if (geoExpanded.has(p.id)) kids.forEach(k => out.push(...geoRowNodes(k, depth + 1)));
    return out;
  }

  function placeChipEl(x) {
    const b = tplEl('tpl-geo-chip');
    b.dataset.jump = x.id;
    b.querySelector('.geo-chip-name').textContent = x.name;
    const ch = b.querySelector('.geo-chip-ch');
    ch.textContent = `第${x.first_ch || '—'}章`;
    ch.style.color = '#9A9488';
    return b;
  }

  function fillGeoDetail(host, p) {
    const info = placeOwnerInfo(p);
    const kids = placeChildren.get(p.id) || [];
    const path = placePath(p);
    const first = chapterByCh.get(p.first_ch);
    const matches = CHAPTERS.filter(c =>
      [c.title, c.summary, c.hook].filter(Boolean).join(' ').includes(p.name));
    const evs = [];
    if (first) evs.push({ c: first, tag: '首现' });
    matches.forEach(c => {
      if (c.ch !== (first && first.ch) && evs.length < 5) evs.push({ c, tag: '点名' });
    });

    const people = D.entities.filter(e => e.type === 'character' &&
      ([e.desc, ...(e.aliases || [])].filter(Boolean).join(' ').includes(p.name)));
    const sameGroup = info.roots.length
      ? D.entities.filter(e => e.type === 'character' && info.roots.some(o => e.group === o.group))
        .sort((a, b) => (deg.get(b.id) || 0) - (deg.get(a.id) || 0)).slice(0, 7)
      : [];
    const orgRoots = info.roots.slice(0, 2);
    const seenSib = new Set();
    const allSameOwnerPlaces = orgRoots.length
      ? PLACES.filter(x => {
          if (x.id === p.id) return false;
          const xi = placeOwnerInfo(x);
          if (!xi.roots.some(r => orgRoots.some(o => o.id === r.id))) return false;
          if (seenSib.has(x.id)) return false;
          seenSib.add(x.id);
          return true;
        })
      : [];
    const sameOwnerPlaces = allSameOwnerPlaces.slice(0, 12);

    const attrs = Object.entries(p.attrs || {});
    const frag = cloneTpl('tpl-geo-detail');
    frag.querySelector('.geo-detail-title').textContent = p.name;
    frag.querySelector('.geo-meta').textContent =
      `${placeGeoTag(p)} · 第 ${p.first_ch || '—'} 章首现${p.virtual ? ' · 地理分支容器' : ''}`;
    const badges = frag.querySelector('.geo-badges');
    badges.prepend(...ownerBadgeNodes(info));
    badges.querySelector('.geo-child-count').textContent = `${kids.length} 个下级地点`;
    const descEl = frag.querySelector('.geo-desc');
    descEl.textContent = p.desc || '暂无档案描述。';
    const descBadge = textSafetyBadge(p);
    if (descBadge) descEl.append(descBadge);

    const kv = frag.querySelector('.geo-kv');
    const pathHost = kv.querySelector('.geo-path');
    if (path.length) {
      path.forEach((x, i) => {
        if (i) pathHost.append(document.createTextNode(' › '));
        const b = tplEl('tpl-geo-path-btn');
        b.dataset.jump = x.id;
        b.querySelector('.geo-path-lv').textContent = 'L' + placeLevel(x);
        b.querySelector('span').textContent = x.name;
        pathHost.append(b);
      });
    } else pathHost.textContent = '—';
    attrs.forEach(([k, v]) => {
      const pair = cloneTpl('tpl-geo-kv-attr');
      pair.querySelector('.k').textContent = k;
      pair.querySelector('.v').textContent = v;
      kv.append(pair);
    });

    const kidsHost = frag.querySelector('.geo-kids');
    if (kids.length) kids.forEach(k => kidsHost.append(placeChipEl(k)));
    else {
      const empty = tplEl('tpl-geo-empty-span');
      empty.textContent = '无下级地点记录';
      kidsHost.append(empty);
    }

    const orgHost = frag.querySelector('.geo-orgs');
    if (orgRoots.length) {
      orgRoots.forEach(o => {
        const card = tplEl('tpl-geo-org-card');
        card.querySelector('b').textContent = o.name;
        card.querySelector('.geo-org-desc').textContent =
          (o.desc || '暂无势力档案描述。').slice(0, 120);
        card.querySelector('.geo-org-link').dataset.org = o.id;
        orgHost.append(card);
      });
    } else {
      const card = tplEl('tpl-geo-org-card');
      card.classList.add('gap');
      card.querySelector('b').textContent = info.special || '数据缺口';
      card.querySelector('.geo-org-desc').textContent = info.special
        ? '没有单一势力归属，按原文的共管/公共区域处理；不强行挂到某一方。'
        : '只有行政/地理 parent，没有可核实的势力归属；保留为空，不猜。';
      card.querySelector('.geo-org-link').remove();
      orgHost.append(card);
    }

    const sameHost = frag.querySelector('.geo-same-owner');
    if (sameOwnerPlaces.length) {
      sameHost.querySelector('.geo-sec-title').textContent =
        `同势力其他据点（${allSameOwnerPlaces.length}${allSameOwnerPlaces.length > 12 ? '，显示前 12' : ''}）`;
      const chipRow = sameHost.querySelector('.geo-chip-row');
      sameOwnerPlaces.forEach(x => chipRow.append(placeChipEl(x)));
    } else sameHost.remove();

    const evHost = frag.querySelector('.geo-evidence');
    if (evs.length) {
      evs.forEach(({ c, tag }) => {
        const row = tplEl('tpl-geo-ev-row');
        row.dataset.ch = c.ch;
        row.querySelector('.geo-ev-ch-no').textContent = String(c.ch);
        const tagEl = row.querySelector('.geo-ev-tag');
        tagEl.textContent = tag;
        tagEl.style.color = '#B4B2A9';
        row.querySelector('.geo-ev-body b').textContent = c.title;
        row.querySelector('.geo-ev-summary').textContent =
          ' · ' + (c.summary || '').slice(0, 82);
        evHost.append(row);
      });
    } else {
      const empty = tplEl('tpl-geo-ev-empty');
      empty.textContent = '章节摘要没有直接点名此地；目前只有首现章记录，没有可附会的事件。';
      evHost.append(empty);
    }

    const peopleHost = frag.querySelector('.geo-people');
    const peopleList = people.length ? people.slice(0, 7) : sameGroup;
    if (peopleList.length) {
      peopleList.forEach(e => {
        const b = tplEl('tpl-geo-chip-ent');
        b.dataset.ent = e.id;
        const nameEl = b.querySelector('.geo-chip-name');
        const ic = entityIcon(e.type, 'entity-icon-sm');
        if (ic) b.insertBefore(ic, nameEl);
        nameEl.textContent = e.name;
        peopleHost.append(b);
      });
    } else {
      const empty = tplEl('tpl-geo-empty-span');
      empty.textContent = '档案里没有直接提到此地的人物。';
      peopleHost.append(empty);
    }
    frag.querySelector('.geo-people-note').textContent = people.length
      ? '按人物简介直接提到地名匹配；不等于此人在该地登场。'
      : sameGroup.length
        ? '这里没有直接点名的人物；上面是同势力人物（按档案归属列出，不等于在场）。'
        : '';

    host.replaceChildren(frag);
  }

  function renderGeo() {
    if (!geoSelected || !placeById.has(geoSelected)) geoSelected = defaultGeoPlaceId();
    const scrollTop = views.geo.scrollTop;
    const p = placeById.get(geoSelected);
    const counts = GEO_STAGES.map(s => ({
      ...s, count: PLACES.filter(x => placeStage(x).label === s.label).length
    }));
    views.geo.replaceChildren(cloneTpl('tpl-geo-page'));
    views.geo.querySelector('.geo-note-real').textContent = String(placeRealCount());
    views.geo.querySelector('.geo-note-virtual').textContent = String(PLACES.length - placeRealCount());
    views.geo.querySelector('.geo-note-stages').textContent = String(GEO_STAGES.length);

    const strip = views.geo.querySelector('.geo-stage-strip');
    counts.forEach(s => {
      const chip = tplEl('tpl-geo-stage-chip');
      chip.querySelector('i').style.background = s.color;
      chip.querySelector('b').textContent = s.label;
      chip.querySelector('span').textContent = `${s.count} 处 · ${s.note}`;
      strip.append(chip);
    });

    views.geo.querySelector('.geo-tree-head span').textContent =
      `${placeRealCount()} 个地点 · ${placeRoots.length} 个 L1 容器`;
    const tree = views.geo.querySelector('.geo-tree');
    placeRoots.forEach(root => {
      geoRowNodes(root, 0).forEach(n => tree.append(n));
    });

    const detail = views.geo.querySelector('.geo-detail');
    if (p) fillGeoDetail(detail, p);
    else detail.textContent = '没有地点数据。';

    views.geo.querySelectorAll('[data-toggle]').forEach(b => b.addEventListener('click', e => {
      e.stopPropagation();
      const id = b.dataset.toggle;
      if (geoExpanded.has(id)) geoExpanded.delete(id); else geoExpanded.add(id);
      renderGeo();
    }));
    views.geo.querySelectorAll('[data-place]').forEach(row => row.addEventListener('click', () => {
      geoSelected = row.dataset.place;
      renderGeo();
    }));
    views.geo.querySelectorAll('[data-jump]').forEach(b => b.addEventListener('click', e => {
      e.stopPropagation();
      const id = b.dataset.jump;
      if (!placeById.has(id)) return;
      geoSelected = id;
      renderGeo();
      const row = views.geo.querySelector(`[data-place="${id}"]`);
      if (row) row.scrollIntoView({ block: 'center' });
    }));
    views.geo.querySelectorAll('[data-ent]').forEach(b => b.addEventListener('click', e => {
      e.stopPropagation();
      setView('graph');
      select(b.dataset.ent, { center: true });
    }));
    views.geo.querySelectorAll('[data-org]').forEach(b => b.addEventListener('click', e => {
      e.stopPropagation();
      const o = byId.get(b.dataset.org);
      if (o) renderLite(o);
    }));
    views.geo.querySelectorAll('[data-ch]').forEach(row => row.addEventListener('click', () => {
      const c = chapterByCh.get(+row.dataset.ch);
      if (c) showChapter(c);
    }));
    views.geo.scrollTop = scrollTop;
  }

  function openPlace(id) {
    if (!placeById.has(id)) return;
    geoSelected = id;
    setView('geo');
  }



/* Novel Atlas viewer · 地图数据模型与视图变换
   职责：M1/M2/2D 模型 / 分层 / 缩放 / drawMap 调度 */
  /* ================= 地图视图（M1 拓扑 / M2 证据化示意） ================= */
  // 空间关系可选：缺失或空 list 时 M2 自动回退 M1，不算错误
  const SPATIAL = Array.isArray(D.spatial_relations) ? D.spatial_relations : [];
  // 示意布局可选：data.map_layout（v2 契约），缺失时 2D 回退拓扑
  const MAP_LAYOUT = (D.map_layout && D.map_layout.mode === 'schematic') ? D.map_layout : null;
  // 有 direction/distance 证据的端点集合（徽标判定）
  const evidenceEndpoints = new Set();
  SPATIAL.forEach(r => {
    if (r.kind === 'direction' || r.kind === 'distance') { evidenceEndpoints.add(r.s); evidenceEndpoints.add(r.t); }
  });
  const SPATIAL_KIND_CN = {
    direction: '方位', distance: '距离', contain: '包含', adjacent: '相邻',
    portal: '传送', travel_path: '航线/路径', road: '道路', river: '河流',
    separated_by: '相隔', in_between: '介于'
  };
  const CONF_CN = { high: '高置信', medium: '中置信', low: '低置信' };
  const CONF_COLOR = { high: '#5A7A5E', medium: '#B8925A', low: '#9A9488' };
  const M2_KINDS = new Set(['direction', 'distance', 'contain', 'adjacent']);
  // 方向语义统一为「s 位于 t 的该方位」；向量 [x, y]，x 东正、y 南正
  const DIR_VEC = {
    north_of: [0, -1], south_of: [0, 1], west_of: [-1, 0], east_of: [1, 0],
    northeast_of: [1, -1], northwest_of: [-1, -1],
    southeast_of: [1, 1], southwest_of: [-1, 1]
  };

  // 三个子视图：map2d 示意 2D（默认）/ m2 证据方位（约束求解，原样保留）/ topo 拓扑树
  let mapMode = 'map2d';
  let mapLayer = null;        // m2 / topo 用：null=默认最大根层；'all'=总览
  let map2dLayer = 'all';
  let mapSlice = 'all';
  let mapPoliticalOn = true;
  const POLITICAL_PALETTE = ['#8A6A4A', '#5F7F55', '#5A6A8A', '#8A5A6A', '#6A5A8A'];
  let mapModel = null;
  let mapHoverNode = null, mapHoverEdge = null;
  let mapView = { x: 0, y: 0, k: 1 };
  let mapDragNode = null, mapPanning = false, mapLast = null, mapMoved = false, mapPressNode = null;
let mapEditMode = false, mapDirty = false, mapEditSelected = null;
  // 节点挂载素材的整体放大倍数：绘制（60）与碰撞框（本文件 stampWorldSize）必须用同一个值
  const ATLAS_STAMP_SCALE = 1.4;

  const mapSubtreeCache = new Map();
  function mapSubtree(rootId) {
    if (mapSubtreeCache.has(rootId)) return mapSubtreeCache.get(rootId);
    const out = new Set([rootId]);
    const walk = id => (placeChildren.get(id) || []).forEach(c => { out.add(c.id); walk(c.id); });
    walk(rootId);
    mapSubtreeCache.set(rootId, out);
    return out;
  }
  function mapLayerList() {
    // 只收显式标出的地图层：某国 / 某海域 / 某秘境。后端 layers 里
    // 还会带出邻国 A、邻国 B这些节点根，不能全塞进层下拉。
    const declared = ((D._mapLevels || {}).layers || [])
      .map(l => placeById.get(l.id)).filter(p => p && p.map_layer);
    let roots = declared;
    if (!roots.length) {
      roots = PLACES.filter(p => p.map_layer);
    }
    if (!roots.length) roots = placeRoots.filter(p => !p.virtual);
    roots = roots.map(p => ({ id: p.id, name: p.name, count: mapSubtree(p.id).size }));
    roots.sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'zh'));
    return [{ id: 'all', name: '全部', count: placeRealCount() }, ...roots];
  }
  function mapRootOf(id) {
    let cur = placeById.get(id), seen = new Set();
    while (cur && cur.parent && placeById.has(cur.parent) && !seen.has(cur.id)) {
      if (cur.map_layer || placeLevel(cur) === 1) break;
      seen.add(cur.id); cur = placeById.get(cur.parent);
    }
    return cur ? cur.id : id;
  }
  const mapRootColor = new Map();
  function mapColorOf(rootId) {
    if (!mapRootColor.has(rootId)) mapRootColor.set(rootId, PALETTE[mapRootColor.size % PALETTE.length]);
    return mapRootColor.get(rootId);
  }
  function resolvedMapLayer() {
    if (mapLayer) return mapLayer;
    const list = mapLayerList();
    return list[1] ? list[1].id : 'all';
  }
  function mapLayerNodeIds() {
    const l = resolvedMapLayer();
    if (l === 'all') return new Set(PLACES.map(p => p.id));
    return mapSubtree(l);
  }
  function mapRelsFor(ids) {
    const m2 = [], aux = [];
    SPATIAL.forEach(r => {
      if (!placeById.has(r.s) || !placeById.has(r.t) || r.s === r.t) return;
      if (!ids.has(r.s) && !ids.has(r.t)) return;
      if (M2_KINDS.has(r.kind)) m2.push(r); else aux.push(r);
    });
    return { m2, aux };
  }

  function mapTimeSlices() {
    const list = (MAP_LAYOUT && Array.isArray(MAP_LAYOUT.time_slices)) ? MAP_LAYOUT.time_slices : [];
    return list.filter(s => {
      const ch = Number(s.ch || s.first_ch || s.start_ch || 0);
      return ch > 0 && ch <= cutoff;
    });
  }
  function activeMapSlice() {
    if (mapSlice === 'all') return null;
    return mapTimeSlices().find(s => String(s.ch) === String(mapSlice)) || null;
  }
  function map2dRegionOf(placeId) {
    return (MAP_LAYOUT.regions || []).find(r =>
      r.layer && (r.layer === mapRootOf(placeId) || mapSubtree(r.layer).has(placeId)));
  }

  /* ---------- 示意 2D：读 map_layout 的近似布局 ---------- */
  function map2dRegionLayerOf(placeId) {
    const root = mapRootOf(placeId);
    const reg = (MAP_LAYOUT.regions || []).find(r => r.layer && (r.layer === root || mapSubtree(r.layer).has(placeId)));
    return reg ? reg.layer : null;
  }
  /* ---------- 示意 2D：按 places.parent 推导 L1/L2 容器面 ---------- */
  // 容器面只表达「谁包着谁」，不做真实地理；L1 由子级包络生成，L2 收紧进父级。
  function atlas2dAncestorChain(id) {
    const out = [];
    let cur = placeById.get(id);
    const seen = new Set();
    while (cur && !seen.has(cur.id)) {
      seen.add(cur.id);
      out.push(cur);
      cur = cur.parent && placeById.has(cur.parent) ? placeById.get(cur.parent) : null;
    }
    return out;
  }
  function atlas2dPolyContains(pt, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
      if (((yi > pt[1]) !== (yj > pt[1])) && (pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi)) inside = !inside;
    }
    return inside;
  }
  function atlas2dHull(points) {
    const pts = points.map(p => [p[0], p[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (pts.length < 3) return pts;
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [];
    pts.forEach(p => {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
      lower.push(p);
    });
    const upper = [];
    for (let i = pts.length - 1; i >= 0; i--) {
      const p = pts[i];
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
      upper.push(p);
    }
    lower.pop(); upper.pop();
    return lower.concat(upper);
  }
  function atlas2dCircle(c, r, n = 14) {
    const out = [];
    for (let i = 0; i < n; i++) {
      const a = Math.PI * 2 * i / n;
      out.push([c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r]);
    }
    return out;
  }
  function atlas2dBufferedHull(points, margin) {
    const hull = atlas2dHull(points);
    if (!hull.length) return [];
    if (hull.length === 1) return atlas2dCircle(hull[0], Math.max(1.2, margin));
    if (hull.length === 2) {
      const [a, b] = hull;
      const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      const r = Math.max(0.9, margin);
      const out = [];
      for (let i = 0; i <= 6; i++) {
        const t = ang - Math.PI / 2 + Math.PI * i / 6;
        out.push([b[0] + Math.cos(t) * r, b[1] + Math.sin(t) * r]);
      }
      for (let i = 0; i <= 6; i++) {
        const t = ang + Math.PI / 2 + Math.PI * i / 6;
        out.push([a[0] + Math.cos(t) * r, a[1] + Math.sin(t) * r]);
      }
      return out;
    }
    // 沿质心方向外扩「固定的世界距离」。不要按包围盒等比放大：
    // 那样小容器会被放大好几倍，区块面比里面的建筑大出一圈甚至几圈。
    let cx = 0, cy = 0;
    hull.forEach(p => { cx += p[0]; cy += p[1]; });
    cx /= hull.length; cy /= hull.length;
    return hull.map(p => {
      const dx = p[0] - cx, dy = p[1] - cy;
      const d = Math.hypot(dx, dy) || 1;
      const t = (d + margin) / d;
      return [cx + dx * t, cy + dy * t];
    });
  }
  // 区域外扩量：按「容器里最大的素材」和「子地点数量」定，而不是一刀切。
  // 素材大、子地点多，区块才需要更多呼吸；单点小素材就贴着外框走。
  function atlas2dRegionMargin(c) {
    if (c.level === 1) return 0.9;
    const n = Math.max(1, c.count || 1);
    const maxW = Math.max(1.6, c.maxW || 1.6);
    return Math.min(1.2, 0.4 + maxW * 0.06 + Math.sqrt(n) * 0.06);
  }
  function atlas2dArea(poly) {
    let a = 0;
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length];
      a += p[0] * q[1] - q[0] * p[1];
    }
    return a / 2;
  }
  /** 区域名的「正居中」锚点（世界坐标 0–100）。
      优先用包围盒中心：它才是视觉上的正中，面积质心会被宽的一侧拉偏；
      包围盒中心落在面外（凹形）时退回面积质心；都不可用返回 null。 */
  function atlas2dRegionLabelPoint(poly) {
    if (!Array.isArray(poly) || poly.length < 3) return null;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    poly.forEach(p => {
      minX = Math.min(minX, p[0]); maxX = Math.max(maxX, p[0]);
      minY = Math.min(minY, p[1]); maxY = Math.max(maxY, p[1]);
    });
    const bb = [(minX + maxX) / 2, (minY + maxY) / 2];
    if (atlas2dPolyContains(bb, poly)) return bb;
    let a = 0, cx = 0, cy = 0;
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length];
      const cr = p[0] * q[1] - q[0] * p[1];
      a += cr; cx += (p[0] + q[0]) * cr; cy += (p[1] + q[1]) * cr;
    }
    a *= 0.5;
    if (Math.abs(a) < 1e-6) return null;
    const cen = [cx / (6 * a), cy / (6 * a)];
    return atlas2dPolyContains(cen, poly) ? cen : null;
  }
  function atlas2dConvex(poly) {
    if (!poly || poly.length < 3) return false;
    let sign = 0;
    for (let i = 0; i < poly.length; i++) {
      const a = poly[i], b = poly[(i + 1) % poly.length], c = poly[(i + 2) % poly.length];
      const cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
      if (Math.abs(cr) < 1e-9) continue;
      const s = cr > 0 ? 1 : -1;
      if (!sign) sign = s; else if (s !== sign) return false;
    }
    return true;
  }
  // 两凸多边形求交（Sutherland–Hodgman），用于给兄弟区域挖重叠洞
  function atlas2dIntersect(subject, clip) {
    if (!subject || !clip || subject.length < 3 || clip.length < 3) return [];
    const hull = atlas2dArea(clip) < 0 ? clip.slice().reverse() : clip;
    let out = subject.slice();
    for (let i = 0; i < hull.length && out.length >= 3; i++) {
      const a = hull[i], b = hull[(i + 1) % hull.length];
      const side = p => (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
      const next = [];
      for (let j = 0; j < out.length; j++) {
        const cur = out[j], prev = out[(j + out.length - 1) % out.length];
        const sc = side(cur), sp = side(prev);
        if (sc >= 0) {
          if (sp < 0) {
            const t = sp / (sp - sc);
            next.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]);
          }
          next.push(cur);
        } else if (sp >= 0) {
          const t = sp / (sp - sc);
          next.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]);
        }
      }
      out = next;
    }
    return out;
  }
  function buildAtlasRegions(allNodes, authored) {
    const containers = new Map();
    const touch = place => {
      if (!containers.has(place.id)) {
        containers.set(place.id, {
          place, points: [], kernels: [], level: placeLevel(place), count: 0, maxW: 0
        });
      }
      return containers.get(place.id);
    };
    const collectAncestors = pid => atlas2dAncestorChain(pid)
      .filter(p => { const lv = placeLevel(p); return lv === 1 || lv === 2; });
    allNodes.forEach(n => {
      // 容器面不仅包住节点坐标，还要包住该节点建筑的可见外框，
      // 否则城楼/岛石会从所属区块的边缘探出去。
      const fp = n._fp;
      const pts = [[n.x, n.y]];
      if (fp) {
        const hw = fp.w / 2 + 0.4, h = fp.h + 0.3;
        pts.push([n.x - hw, n.y], [n.x + hw, n.y]);
        pts.push([n.x - hw, n.y - h], [n.x + hw, n.y - h], [n.x, n.y - h]);
        // 岛屿等素材的锚点不在底边，图会向下探出一截，容器面也要跟着包住
        const down = fp.h * 0.25;
        pts.push([n.x - hw, n.y + down], [n.x + hw, n.y + down]);
      }
      // 素材核：像素场生成区块面时，每个地点按自己的素材宽度撑开一块
      const kernel = { x: n.x, y: n.y, r: fp ? fp.w * 0.5 + 0.25 : 1.2 };
      collectAncestors(n.id).forEach(p => {
        const c = touch(p);
        pts.forEach(q => c.points.push(q));
        c.kernels.push(kernel);
        c.count += 1;
        c.maxW = Math.max(c.maxW, fp ? fp.w : 1.6);
      });
    });
    const regions = [];
    const byPlace = new Map();
    authored.forEach(r => {
      if (!r.layer || !placeById.has(r.layer)) return;
      const place = placeById.get(r.layer);
      const lv = placeLevel(place);
      if (lv !== 1 && lv !== 2) return;
      const reg = Object.assign({}, r, { level: lv, derived: false });
      // L1 的面积就是底形，沿用数据里的手绘轮廓；缺轮廓时按子级包络补一个。
      // L2 不在这里定形状，交给下面的像素场生成器。
      if (lv === 1 && (!Array.isArray(r.polygon) || r.polygon.length < 3)) {
        const c = touch(place);
        const hull = atlas2dBufferedHull(c.points, atlas2dRegionMargin(c));
        if (hull.length >= 3) {
          reg.derived = true;
          reg.polygon = hull;
        }
      }
      regions.push(reg);
      byPlace.set(r.layer, reg);
      touch(place);
    });
    containers.forEach((c, pid) => {
      if (byPlace.has(pid) || !c.points.length) return;
      // 只放了一个节点的 L2（邻国、单点州）不生成子区域水洗：它们只是地图上的
      // 上下文节点，不是需要独立色块的下级行政区。否则大陆层会挤出一堆孤立色块。
      if (c.level === 2 && c.kernels.length < 2) return;
      const branch = c.place.branch || '';
      const shape = branch === 'ocean' ? 'sea' : branch === 'realm' ? 'void' : 'land';
      const reg = {
        id: 'r_auto_' + pid, name: c.place.name, layer: pid, level: c.level,
        shape, derived: true, polygon: null
      };
      if (c.level === 1) {
        const hull = atlas2dBufferedHull(c.points, atlas2dRegionMargin(c));
        if (hull.length < 3) return;
        reg.polygon = hull;
      }
      regions.push(reg);
      byPlace.set(pid, reg);
    });
    const depthOf = reg => atlas2dAncestorChain(reg.layer).length;
    regions.sort((a, b) => depthOf(a) - depthOf(b) || (a.level || 1) - (b.level || 1));
    regions.forEach(r => {
      const parentPlace = atlas2dAncestorChain(r.layer).slice(1).find(p => byPlace.has(p.id));
      if (parentPlace) r.parentId = byPlace.get(parentPlace.id).id;
    });

    // ——— L2 区块面：像素场生成 ———
    // 每个子地点的素材核在网格上竞争归属：同级严格互斥（没有交集可挖），
    // 形状跟着子地点的分布走（该凹就凹），并且只在自己的父级轮廓内取格。
    const byRegId = new Map(regions.map(r => [r.id, r]));
    const surfaceGrid = ATLAS_SURFACE_GRID;
    const surfaceMasks = new Map();
    const groups = new Map();
    regions.forEach(r => {
      if ((r.level || 1) !== 2) return;
      const c = containers.get(r.layer);
      if (!c || !c.kernels.length) return;
      const key = r.parentId || '@root';
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push({ reg: r, c });
    });
    const groupKeys = Array.from(groups.keys()).sort((a, b) => {
      if (a === '@root') return -1;
      if (b === '@root') return 1;
      return depthOf(byRegId.get(a) || { layer: a }) - depthOf(byRegId.get(b) || { layer: b });
    });
    groupKeys.forEach(key => {
      const parent = byRegId.get(key);
      const items = groups.get(key).map(({ reg, c }) => ({
        id: reg.id,
        kernels: c.kernels,
        clip: parent && parent.polygon ? parent.polygon : null
      }));
      const got = atlas2dSurfaceMasks(items, { grid: surfaceGrid, spread: 1.12 });
      got.forEach((mask, id) => {
        surfaceMasks.set(id, mask);
        // 先按自身份额出一个初版轮廓，供下一层子区域当裁剪边界用
        const s = atlas2dSurfaceFromMask(mask, { grid: surfaceGrid });
        if (!s) return;
        const reg = byRegId.get(id);
        if (!reg) return;
        reg.polygon = s.polygon;
        reg.holes = s.holes;
        reg.parts = s.parts;
        reg.derived = true;
        reg.surface = true;
      });
    });
    // 自深向浅合并：父级辖域并入所有子区域的格，父子才是真包裹
    regions.slice().sort((a, b) => depthOf(b) - depthOf(a)).forEach(r => {
      const mask = surfaceMasks.get(r.id);
      if (!mask) return;
      regions.forEach(k => {
        if (k.parentId !== r.id) return;
        const cm = surfaceMasks.get(k.id);
        if (!cm) return;
        for (let g = 0; g < mask.length; g++) if (cm[g]) mask[g] = 1;
      });
      const got = atlas2dSurfaceFromMask(mask, { grid: surfaceGrid });
      if (got && got.polygon && got.polygon.length >= 3) {
        r.polygon = got.polygon;
        r.holes = got.holes;
        r.parts = got.parts;
        r.derived = true;
        r.surface = true;
      } else {
        // 没有核或太小：退回凸包，保证不会出现空区块
        const c = containers.get(r.layer);
        const hull = c ? atlas2dBufferedHull(c.points, atlas2dRegionMargin(c)) : [];
        if (hull.length >= 3) { r.polygon = hull; r.derived = true; }
      }
    });
    // 像素场已经保证同级互斥；这里只兜底「退回凸包」的那几个区域。
    const sib = new Map();
    regions.forEach(r => {
      if (r.surface || !r.parentId || !r.polygon || r.polygon.length < 3) return;
      if (!sib.has(r.parentId)) sib.set(r.parentId, []);
      sib.get(r.parentId).push(r);
    });
    sib.forEach(list => {
      if (list.length < 2) return;
      for (let i = 0; i < list.length; i++) {
        for (let j = i + 1; j < list.length; j++) {
          const a = list[i], b = list[j];
          if (b.surface) continue;
          if (!atlas2dConvex(a.polygon) || !atlas2dConvex(b.polygon)) continue;
          const inter = atlas2dIntersect(a.polygon, b.polygon);
          if (inter.length < 3) continue;
          const areaA = Math.abs(atlas2dArea(a.polygon));
          const areaB = Math.abs(atlas2dArea(b.polygon));
          const ia = Math.abs(atlas2dArea(inter));
          if (ia < Math.min(areaA, areaB) * 0.008) continue;
          if (ia > Math.min(areaA, areaB) * 0.5) {
            // 一方基本落在另一方里面（典型：内海被外星海包住）：
            // 把小区整块挖成大区的洞，形成真正的嵌套，不再让两片色块压在一起。
            const small = areaA <= areaB ? a : b;
            const large = small === a ? b : a;
            large.holes = large.holes || [];
            large.holes.push(small.polygon);
          } else {
            // 只是边缘相交：两边各挖掉交集，交界处只剩一条共用边线
            a.holes = a.holes || []; a.holes.push(inter);
            b.holes = b.holes || []; b.holes.push(inter);
          }
        }
      }
    });
    return regions;
  }
  // 势力面没有节点时，用所属地点的节点坐标算一个外扩凸包；只有一个点时给一个小方块。
  function politicalHull(ids, nodes) {
    const pts = (nodes || []).filter(n => (ids || []).includes(n.id)).map(n => [n.x, n.y]);
    if (!pts.length) return [];
    if (pts.length === 1) {
      const [x, y] = pts[0], r = 2.4;
      return [[x - r, y - r], [x + r, y - r], [x + r, y + r], [x - r, y + r]];
    }
    if (pts.length === 2) {
      const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
      const pad = 2.2;
      return [[Math.min(...xs) - pad, Math.min(...ys) - pad],
              [Math.max(...xs) + pad, Math.min(...ys) - pad],
              [Math.max(...xs) + pad, Math.max(...ys) + pad],
              [Math.min(...xs) - pad, Math.max(...ys) + pad]];
    }
    const sorted = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [], upper = [];
    sorted.forEach(p => {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
      lower.push(p);
    });
    for (let i = sorted.length - 1; i >= 0; i--) {
      const p = sorted[i];
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
      upper.push(p);
    }
    const hull = lower.slice(0, -1).concat(upper.slice(0, -1));
    if (hull.length < 3) return [];
    const cx = hull.reduce((s, p) => s + p[0], 0) / hull.length;
    const cy = hull.reduce((s, p) => s + p[1], 0) / hull.length;
    return hull.map(([x, y]) => {
      const dx = x - cx, dy = y - cy, d = Math.hypot(dx, dy) || 1;
      return [x + dx / d * 2.2, y + dy / d * 2.2];
    });
  }

  function politicalCenter(poly) {
    if (!poly || !poly.length) return null;
    return [poly.reduce((s, p) => s + p[0], 0) / poly.length,
            poly.reduce((s, p) => s + p[1], 0) / poly.length];
  }

  /** 势力名锚点：默认取多边形顶点中心；若会压住区域名/地点名，就在同一条
      中轴线上上下找最近的空位。位置在模型构建时一次算定，不随缩放改变。 */
  function politicalLabelAnchor(poly, name, regions, nodes) {
    const base = politicalCenter(poly);
    if (!base) return null;
    const halfW = text => Math.max(1.2, Array.from(String(text || '')).length * 0.6 + 0.5);
    const boxes = [];
    (regions || []).forEach(r => {
      if ((r.level || 1) !== 2 || !r.name || !Array.isArray(r.polygon)) return;
      const c = atlas2dRegionLabelPoint(r.polygon);
      if (c) boxes.push({ x: c[0], y: c[1], hw: halfW(r.name), hh: 1.8 });
    });
    (nodes || []).forEach(n => {
      if (!n.label || !n.name) return;
      // 区域名由区域面承载，对应节点不再单独出字
      if ((regions || []).some(r => r.layer === n.id)) return;
      boxes.push({ x: n.x, y: n.y + 1.8, hw: halfW(n.name), hh: 1.5 });
    });
    const hw = halfW(name);
    const clash = (x, y) => boxes.some(b =>
      Math.abs(x - b.x) < hw + b.hw && Math.abs(y - b.y) < 1.8 + b.hh);
    for (const dy of [0, -4.5, 4.5, -9, 9, -13.5, 13.5]) {
      const y = base[1] + dy;
      if (y < 4 || y > 96) continue;
      if (!atlas2dPolyContains([base[0], y], poly)) continue;
      if (!clash(base[0], y)) return [base[0], y];
    }
    return base;
  }

  function buildMap2dModel() {
    if (!MAP_LAYOUT) {
      return {
        nodes: [], edges: [], regions: [], unknown: [], sat: null, map2d: true,
        fallback: { reason: '这份数据没有 map_layout，节点无法定位；点下方按钮切到拓扑视图，或补齐示意坐标后重建。' }
      };
    }
    const slice = activeMapSlice();
    const sliceNodes = new Set((slice && slice.nodes) || []);
    const sliceRegions = new Set((slice && slice.regions) || []);
    const sliceRoutes = new Set((slice && slice.routes) || []);
    const sliceFiltered = !!(slice && (sliceNodes.size || sliceRegions.size));
    const rawNodes = (MAP_LAYOUT.nodes || []).filter(n => placeById.has(n.place)).filter(n => {
      if (!sliceFiltered) return true;
      if (sliceNodes.has(n.place)) return true;
      const region = map2dRegionOf(n.place);
      return !!(region && sliceRegions.has(region.id));
    });
    const nodes = rawNodes.map(n => {
      const p = placeById.get(n.place);
      const layer = n.layer || map2dRegionLayerOf(n.place);
      return {
        id: n.place, ref: p, name: p.name, x: n.x, y: n.y,
        rank: n.rank || 2, label: n.label !== false, layer,
        marker: n.marker || null, markerOffset: n.markerOffset, stamp: n.stamp,
        rootId: mapRootOf(n.place), kids: (placeChildren.get(n.place) || []).length,
        r: 7, evidence: evidenceEndpoints.has(n.place),
        unknown: false, inLayer: true
      };
    });
    // 同级建筑不重叠：把同级节点的素材框轻微推开；父子嵌套不算冲突
    const stampWorldSize = n => {
      const spec = ((MAP_LAYOUT.atlas || {}).stamps || []).find(s => s.attach === n.id);
      let w = spec && typeof spec.w === 'number' ? spec.w * ATLAS_STAMP_SCALE : null;
      if (w == null) {
        const pick = atlasAutoStamp(n);
        if (!pick) return null;
        const rankScale = n.rank === 1 ? 1.1 : (n.rank === 3 ? 0.85 : 1);
        const levelScale = placeLevel(n.ref) === 4 ? 0.62 : 1;
        w = pick.w * rankScale * levelScale * ATLAS_STAMP_SCALE;
      }
      // 画布 100x100 但显示为宽屏：竖向 1 单位约等于横向 1/3，按屏幕比例换算高度
      return { w: w + 0.3, h: w * 3.03 + 0.9 };
    };
    const foot = new Map();
    nodes.forEach(n => {
      if (placeLevel(n.ref) < 3) return;
      const f = stampWorldSize(n);
      if (f) { foot.set(n.id, f); n._fp = f; }
    });
    const chainIds = n => atlas2dAncestorChain(n.id).map(p => p.id);
    // 素材锚点在底边偏上（pivot 0.78），框心不是 y - h/2；按真实框心算，否则上下两排永远差半个框。
    const boxCenter = (n, f) => ({ x: n.x, y: n.y - f.h * 0.28 });
    const pairConflicts = () => {
      const out = [];
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i], fa = foot.get(a.id);
        if (!fa) continue;
        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j], fb = foot.get(b.id);
          if (!fb || placeLevel(a.ref) !== placeLevel(b.ref)) continue;
          if (chainIds(a).includes(b.id) || chainIds(b).includes(a.id)) continue;
          const ca = boxCenter(a, fa), cb = boxCenter(b, fb);
          const dx = cb.x - ca.x, dy = cb.y - ca.y;
          const ox = (fa.w + fb.w) / 2 + 0.2 - Math.abs(dx);
          const oy = (fa.h + fb.h) / 2 + 0.2 - Math.abs(dy);
          if (ox > 0 && oy > 0) out.push({ a, fa, b, fb, dx, dy, ox, oy });
        }
      }
      return out;
    };
    // 第一步：对称松弛，沿「推得最少」的那一轴把双方各推开一半。
    for (let pass = 0; pass < 80; pass++) {
      const list = pairConflicts();
      if (!list.length) break;
      list.forEach(c => {
        if (c.ox <= c.oy) {
          const s = (c.dx >= 0 ? 1 : -1) * (c.ox / 2 + 0.02);
          c.a.x -= s; c.b.x += s;
        } else {
          const s = (c.dy >= 0 ? 1 : -1) * (c.oy / 2 + 0.02);
          c.a.y -= s; c.b.y += s;
        }
      });
    }
    // 第二步：对称松弛在密集簇里会互相顶住、原地打转，剩下的重叠改成
    // 「小框让大框」——只移动素材更小的那个，大步推到位，才能真的分开。
    for (let pass = 0; pass < 80; pass++) {
      const list = pairConflicts();
      if (!list.length) break;
      list.forEach(c => {
        const aBig = c.fa.w * c.fa.h >= c.fb.w * c.fb.h;
        const big = aBig ? c.a : c.b;
        const small = aBig ? c.b : c.a;
        if (c.ox <= c.oy) {
          small.x += (small.x >= big.x ? 1 : -1) * (c.ox + 0.02);
        } else {
          small.y += (small.y >= big.y ? 1 : -1) * (c.oy + 0.02);
        }
      });
    }
    nodes.forEach(n => {
      n.x = Math.max(2, Math.min(98, n.x));
      n.y = Math.max(3, Math.min(97, n.y));
    });
    // L4 收进最近的锚点祖先：建筑要看起来在城/山里，而不是散在野外
    const nodeById = new Map(nodes.map(n => [n.id, n]));
    const chainLen = n => atlas2dAncestorChain(n.id).length;
    nodes.filter(n => placeLevel(n.ref) === 4)
      .sort((a, b) => chainLen(a) - chainLen(b))
      .forEach(n => {
        const anchor = atlas2dAncestorChain(n.id).slice(1)
          .map(p => nodeById.get(p.id))
          .find(a => a && placeLevel(a.ref) >= 3);
        if (!anchor) return;
        const dx = n.x - anchor.x, dy = n.y - anchor.y;
        const d = Math.hypot(dx, dy);
        const limit = 2.2;
        if (d <= limit) return;
        const ang = d > 0.01 ? Math.atan2(dy, dx) : 0.6;
        n.x = anchor.x + Math.cos(ang) * limit;
        n.y = anchor.y + Math.sin(ang) * limit;
      });
    const availLayers = new Set();
    nodes.forEach(n => { if (n.layer) availLayers.add(n.layer); });
    (MAP_LAYOUT.regions || []).forEach(r => { if (r.layer) availLayers.add(r.layer); });
    // 当前选中层在本数据中不存在时，回退「全部」，不得整层隐藏成空
    const layerFilter = (map2dLayer === 'all' || availLayers.has(map2dLayer)) ? map2dLayer : 'all';
    const authoredRegions = (MAP_LAYOUT.regions || []).filter(r =>
      !sliceRegions.size || !sliceFiltered || sliceRegions.has(r.id));
    let regions = buildAtlasRegions(nodes, authoredRegions);
    if (layerFilter !== 'all') {
      // 选中某层时，祖先容器必须保留，否则 L1 底形会整块消失
      const keep = new Set([layerFilter]);
      atlas2dAncestorChain(layerFilter).forEach(p => keep.add(p.id));
      mapSubtree(layerFilter).forEach(id => keep.add(id));
      regions = regions.filter(r => !r.layer || keep.has(r.layer));
    }
    const visibleNodes = nodes.filter(n => layerFilter === 'all' || n.layer === layerFilter);
    const visibleIds = new Set(visibleNodes.map(n => n.id));
    const edges = SPATIAL
      .filter(r => visibleIds.has(r.s) && visibleIds.has(r.t))
      .map(r => ({ s: r.s, t: r.t, kind: r.kind, ref: r }));
    const routes = (MAP_LAYOUT.routes || []).filter(r => {
      if (!sliceRoutes.size) return true;
      return sliceRoutes.has(r.id) || (!r.id && visibleIds.has(r.s) && visibleIds.has(r.t));
    });
    // 势力面是叠加层：layer/layers 指向地理层，不参与 places.parent 的层级计算。
    const political = (MAP_LAYOUT.political_regions || []).map((pr, i) => {
      const layers = Array.isArray(pr.layers) ? pr.layers : (pr.layer ? [pr.layer] : []);
      if (layerFilter !== 'all' && layers.length && !layers.includes(layerFilter)) return null;
      const polygon = (Array.isArray(pr.polygon) && pr.polygon.length >= 3)
        ? pr.polygon : politicalHull(pr.places || [], nodes);
      if (polygon.length < 3) return null;
      const org = byId.get(pr.org);
      const name = pr.name || (org && org.name) || '未命名势力';
      return {
        id: pr.id || ('pr_' + i), org: pr.org,
        name,
        color: pr.color || POLITICAL_PALETTE[i % POLITICAL_PALETTE.length],
        opacity: typeof pr.opacity === 'number' ? pr.opacity : 0.16,
        polygon, label_at: pr.label_at || politicalLabelAnchor(polygon, name, regions, visibleNodes),
        places: pr.places || []
      };
    }).filter(Boolean);
    return {
      nodes: visibleNodes, edges, regions, political, unknown: [], sat: null,
      map2d: true, fallback: null, terrain: MAP_LAYOUT.terrain || null, routes
    };
  }

  /* ---------- 拓扑：places.parent 层级树（次要视图，不做美化） ---------- */
  function buildM1Model(ids, aux) {
    const nodes = [...ids].map(id => {
      const p = placeById.get(id);
      return {
        id, ref: p, name: p.name, kids: (placeChildren.get(id) || []).length,
        ch: p.first_ch || 9999, x: 0, y: 0, r: 7, rootId: mapRootOf(id)
      };
    });
    const byIdM = new Map(nodes.map(n => [n.id, n]));
    const edges = [];
    nodes.forEach(n => {
      (placeChildren.get(n.id) || []).forEach(c => {
        if (byIdM.has(c.id)) edges.push({ s: n.id, t: c.id, kind: 'parent', ref: null });
      });
    });
    aux.forEach(r => {
      if (byIdM.has(r.s) && byIdM.has(r.t)) edges.push({ s: r.s, t: r.t, kind: r.kind, ref: r });
    });

    // 确定性树形布局：叶子按 DFS 顺序排槽位，父节点取孩子中点；坐标只用于避让
    const roots = nodes.filter(n => {
      const p = placeById.get(n.id);
      return !p.parent || !byIdM.has(p.parent);
    });
    let slot = 0;
    const levelH = 76, slotW = 66;
    const assign = (pid, depth) => {
      const n = byIdM.get(pid);
      const kids = (placeChildren.get(pid) || []).filter(c => byIdM.has(c.id));
      if (!kids.length) { n.x = slot * slotW; n.y = depth * levelH; slot++; return; }
      kids.forEach(c => assign(c.id, depth + 1));
      const xs = kids.map(c => byIdM.get(c.id).x);
      n.x = (Math.min(...xs) + Math.max(...xs)) / 2;
      n.y = depth * levelH;
    };
    roots.forEach(r => assign(r.id, 0));
    nodes.forEach(n => { n.r = 6.5 + Math.min(n.kids, 8) * 1.1; });
    return { nodes, edges, unknown: [], sat: null, fallback: null };
  }

  /* ---------- M2：证据化示意地图 ---------- */
  function buildM2Model(ids) {
    const { m2 } = mapRelsFor(ids);
    const nodeIds = new Set(ids);
    m2.forEach(r => { nodeIds.add(r.s); nodeIds.add(r.t); });

    const dirRels = m2.filter(r => r.kind === 'direction');
    const distRels = m2.filter(r => r.kind === 'distance');
    const evidenceN = dirRels.length + distRels.length;
    // 层内方向/距离约束不足 3 条：不画任何坐标，回退 M1
    if (evidenceN < 3) {
      return {
        nodes: [], edges: [], unknown: [], sat: null,
        fallback: { reason: `该层方位证据不足（${evidenceN} 条方向/距离约束），已回退到 M1 拓扑图` }
      };
    }

    const nodes = [...nodeIds].map(id => {
      const p = placeById.get(id);
      return {
        id, ref: p, name: p.name, kids: (placeChildren.get(id) || []).length,
        x: 50, y: 50, r: 7, unknown: false, inLayer: ids.has(id), rootId: mapRootOf(id)
      };
    });
    const byIdM = new Map(nodes.map(n => [n.id, n]));
    const hasDir = new Set(), hasDist = new Set();
    m2.forEach(r => {
      if (r.kind === 'direction') { hasDir.add(r.s); hasDir.add(r.t); }
      if (r.kind === 'distance') { hasDist.add(r.s); hasDist.add(r.t); }
    });
    // 没有任何 direction / distance 证据的节点一律进方位未知区，绝不落进四象限
    nodes.forEach(n => { n.unknown = !hasDir.has(n.id) && !hasDist.has(n.id); });

    // 确定性初值：黄金角圆周，无随机种子
    const GOLD = Math.PI * (3 - Math.sqrt(5));
    nodes.forEach((n, i) => {
      const a = i * GOLD;
      n.x = 50 + Math.cos(a) * 26;
      n.y = 50 + Math.sin(a) * 26;
    });
    const active = nodes.filter(n => !n.unknown);

    // 轻量约束松弛：固定轮次迭代，结果确定、无漂移
    for (let round = 0; round < 140; round++) {
      m2.forEach(r => {
        if (r.kind !== 'direction') return;
        const a = byIdM.get(r.s), b = byIdM.get(r.t);
        if (!a || !b || a.unknown || b.unknown) return;
        const v = DIR_VEC[r.value];
        if (!v) return;
        a.x += v[0] * 1.6; a.y += v[1] * 1.6;
        b.x -= v[0] * 1.6; b.y -= v[1] * 1.6;
      });
      m2.forEach(r => {
        if (r.kind !== 'contain') return;
        const parent = byIdM.get(r.s), child = byIdM.get(r.t);
        if (!parent || !child || child.unknown) return;
        // contain 只把子节点拉进父节点区域，不锁象限
        child.x += (parent.x - child.x) * 0.12;
        child.y += (parent.y - child.y) * 0.12;
      });
      m2.forEach(r => {
        if (r.kind !== 'adjacent') return;
        const a = byIdM.get(r.s), b = byIdM.get(r.t);
        if (!a || !b || a.unknown || b.unknown) return;
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
        if (d > 22) { a.x += dx / d * 0.5; a.y += dy / d * 0.5; b.x -= dx / d * 0.5; b.y -= dy / d * 0.5; }
      });
      m2.forEach(r => {
        if (r.kind !== 'distance') return;
        const a = byIdM.get(r.s), b = byIdM.get(r.t);
        if (!a || !b || a.unknown || b.unknown) return;
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
        // distance 只作弱分离力，不把「百余里」折算成像素比例
        if (d < 14) { const push = (14 - d) / d * 0.4; a.x -= dx * push; a.y -= dy * push; b.x += dx * push; b.y += dy * push; }
      });
      for (let i = 0; i < active.length; i++) for (let j = i + 1; j < active.length; j++) {
        const a = active[i], b = active[j];
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
        if (d < 10) { const push = (10 - d) / d * 0.3; a.x -= dx * push; a.y -= dy * push; b.x += dx * push; b.y += dy * push; }
      }
      active.forEach(n => { n.x = Math.max(6, Math.min(94, n.x)); n.y = Math.max(6, Math.min(94, n.y)); });
    }

    const edges = m2
      .filter(r => byIdM.has(r.s) && byIdM.has(r.t))
      .map(r => ({ s: r.s, t: r.t, kind: r.kind, ref: r }));

    // 约束满足率（按布局后的实际方位核对）
    let dirOk = 0;
    dirRels.forEach(r => {
      const a = byIdM.get(r.s), b = byIdM.get(r.t);
      if (!a || !b || a.unknown || b.unknown) return;
      const v = DIR_VEC[r.value]; if (!v) return;
      let ok = true;
      if (v[0] < 0 && a.x >= b.x) ok = false;
      if (v[0] > 0 && a.x <= b.x) ok = false;
      if (v[1] < 0 && a.y >= b.y) ok = false;
      if (v[1] > 0 && a.y <= b.y) ok = false;
      if (ok) dirOk++;
    });
    let distOk = 0;
    distRels.forEach(r => {
      const a = byIdM.get(r.s), b = byIdM.get(r.t);
      if (!a || !b || a.unknown || b.unknown) return;
      if (Math.hypot(a.x - b.x, a.y - b.y) >= 10) distOk++;
    });
    const containRels = m2.filter(r => r.kind === 'contain');
    let contOk = 0;
    containRels.forEach(r => {
      const p = byIdM.get(r.s), c = byIdM.get(r.t);
      if (!p || !c || c.unknown) return;
      if (Math.hypot(p.x - c.x, p.y - c.y) <= 26) contOk++;
    });

    nodes.forEach(n => { n.r = 7 + Math.min(n.kids, 6) * 0.8; });
    return {
      nodes, edges,
      unknown: nodes.filter(n => n.unknown),
      sat: { direction: `${dirOk}/${dirRels.length}`, distance: `${distOk}/${distRels.length}`, region: `${contOk}/${containRels.length}` },
      fallback: null
    };
  }

  function computeMapModel() {
    if (mapMode === 'map2d') return buildMap2dModel();
    const ids = mapLayerNodeIds();
    if (mapMode === 'm2') return buildM2Model(ids);
    const { aux } = mapRelsFor(ids);
    return buildM1Model(ids, aux);
  }

  /* ---------- 画布绘制 ---------- */
  function mapCanvas2d() {
    const canvas = document.getElementById('mapCanvas');
    return canvas ? { canvas, ctx: canvas.getContext('2d') } : null;
  }
  function mapFit() {
    const stage = document.getElementById('mapStage');
    if (!stage || !mapModel || (!mapModel.nodes.length && !(mapModel.regions && mapModel.regions.length))) {
      mapView = { x: 0, y: 0, k: 1, kx: 1, ky: 1, fitKx: 1, fitKy: 1 };
      return;
    }
    const rect = stage.getBoundingClientRect();
    const pad = mapModel.map2d ? 26 : 42;
    let minX = 1e9, minY = 1e9, maxX = -1e9, maxY = -1e9;
    if (mapModel.regions) {
      mapModel.regions.forEach(reg => (reg.polygon || []).forEach(pt => {
        minX = Math.min(minX, pt[0]); maxX = Math.max(maxX, pt[0]);
        minY = Math.min(minY, pt[1]); maxY = Math.max(maxY, pt[1]);
      }));
    }
    mapModel.nodes.forEach(n => {
      if (n.unknown) return;
      minX = Math.min(minX, n.x); maxX = Math.max(maxX, n.x);
      minY = Math.min(minY, n.y); maxY = Math.max(maxY, n.y);
    });
    const w = Math.max(maxX - minX, 1), h = Math.max(maxY - minY, 1);
    if (mapModel.map2d) {
      // 2D 示意：map_layout 的 0–100 直接映射到底图矩形，全出血、不留内边距（内边距只作用于 UI 控件）
      mapView.kx = rect.width / 100;
      mapView.ky = rect.height / 100;
      mapView.k = Math.min(mapView.kx, mapView.ky);
      mapView.x = 0; mapView.y = 0;
      mapView.fitKx = mapView.kx; mapView.fitKy = mapView.ky;
    } else {
      const maxK = 1.6;
      mapView.k = Math.max(0.3, Math.min((rect.width - pad * 2) / w, (rect.height - pad * 2) / h, maxK));
      mapView.kx = mapView.ky = mapView.k;
      mapView.x = rect.width / 2 - (minX + maxX) / 2 * mapView.k;
      mapView.y = rect.height / 2 - (minY + maxY) / 2 * mapView.k;
      mapView.fitKx = mapView.kx; mapView.fitKy = mapView.ky;
    }
  }
  function mapZoomScale() {
    const fit = mapView.fitKx || mapView.kx || 1;
    const now = mapView.kx || mapView.k || 1;
    return Math.max(0.2, Math.min(8, now / fit));
  }
  function syncMapZoomLabel() {
    const el = document.getElementById('mapZoomValue');
    if (!el) return;
    const pct = Math.round(mapZoomScale() * 100);
    el.textContent = pct + '%';
    el.title = `当前缩放 ${pct}% · 点击恢复到 100%`;
  }
  function mapLabelScale() {
    const z = mapZoomScale();
    return z >= 1 ? Math.min(1.8, Math.pow(z, 0.6)) : 1;
  }
  function mToScreen(n) {
    const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
    return { x: n.x * kx + mapView.x, y: n.y * ky + mapView.y };
  }
  /** 地图缩放的唯一入口：倍数作用于「适配比例」，不作用于像素。
      两个坑：
      1. 用绝对像素上限（如 6）会让宽屏上的 fitKx（= width/100）一开局就超过上限，
         滚轮往上反而变小 —— 1900px 宽时最大只能到 6/19 ≈ 32%。
      2. kx/ky 必须乘同一倍数。分别夹取会让一方先触顶，地图宽高比失衡被拉伸。
      (ax, ay) 是缩放锚点（画布坐标），鼠标滚轮传鼠标位置，按钮传画布中心。 */
  function zoomMapBy(f, ax, ay) {
    const kx0 = mapView.kx || mapView.k, ky0 = mapView.ky || mapView.k;
    const fx = mapView.fitKx || kx0, fy = mapView.fitKy || ky0;
    const wx = (ax - mapView.x) / kx0;
    const wy = (ay - mapView.y) / ky0;
    const z = Math.max(0.35, Math.min(6, (kx0 / fx) * f));
    mapView.kx = fx * z;
    mapView.ky = fy * z;
    mapView.k = Math.min(mapView.kx, mapView.ky);
    mapView.x = ax - wx * mapView.kx;
    mapView.y = ay - wy * mapView.ky;
  }

  function zoomBy(f) {
    const stage = document.getElementById('mapStage');
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    zoomMapBy(f, rect.width / 2, rect.height / 2);
    drawMap();
  }

  function mapEdgeStyle(edge) {
    if (mapMode === 'topo') {
      if (edge.kind === 'parent') return { color: '#C9C2B2', width: 1.3, dash: [], alpha: 0.85 };
      return { color: '#9A9488', width: 1.1, dash: [5, 4], alpha: 0.75 };
    }
    if (mapMode === 'map2d') {
      const dashed = ['portal', 'travel_path', 'road', 'river', 'separated_by', 'in_between'].includes(edge.kind);
      return dashed
        ? { color: '#9A9488', width: 1.1, dash: [5, 4], alpha: 0.7 }
        : { color: '#8A8578', width: 1.2, dash: [], alpha: 0.85 };
    }
    const conf = (edge.ref && edge.ref.confidence) || 'medium';
    const st = CONF_STYLE_MAP[conf] || CONF_STYLE_MAP.medium;
    return st;
  }
  const CONF_STYLE_MAP = {
    high:   { color: '#6B675E', width: 1.6, dash: [],        alpha: 0.92 },
    medium: { color: '#9A9488', width: 1.2, dash: [6, 4],   alpha: 0.7 },
    low:    { color: '#B4B2A9', width: 1.0, dash: [1.5, 3],  alpha: 0.4 }
  };

  function drawMap() {
    syncMapZoomLabel();
    const pack = mapCanvas2d();
    if (!pack || !mapModel) return;
    const { canvas, ctx } = pack;
    const stage = document.getElementById('mapStage');
    const rect = stage.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    ctx.clearRect(0, 0, rect.width, rect.height);
    if (mapModel.fallback) return;
    if (mapModel.map2d) { drawMap2d(ctx, rect); return; }
    if (!mapModel.nodes.length) return;

    // 边
    mapModel.edges.forEach(edge => {
      const a = mapModel.nodes.find(n => n.id === edge.s);
      const b = mapModel.nodes.find(n => n.id === edge.t);
      if (!a || !b) return;
      const sa = mToScreen(a), sb = mToScreen(b);
      const st = mapEdgeStyle(edge);
      const isHover = edge === mapHoverEdge;
      ctx.beginPath();
      ctx.strokeStyle = st.color;
      ctx.lineWidth = st.width * (isHover ? 1.7 : 1);
      ctx.globalAlpha = Math.min(1, st.alpha + (isHover ? 0.25 : 0));
      ctx.setLineDash(st.dash);
      ctx.moveTo(sa.x, sa.y); ctx.lineTo(sb.x, sb.y);
      ctx.stroke();
    });
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;

    // 节点（M2 方位未知节点只进托盘，不画进四象限画布）
    mapModel.nodes.forEach(n => {
      if (n.unknown) return;
      const s = mToScreen(n);
      const color = mapMode === 'm2' && !n.inLayer ? '#9A9488' : mapColorOf(n.rootId);
      ctx.beginPath();
      ctx.arc(s.x, s.y, n.r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 1.2;
      ctx.stroke();

      const hover = n === mapHoverNode;
      const showLabel = hover || (mapMode === 'topo'
        ? (n.kids >= 1 || n.id === resolvedMapLayer())
        : (n.inLayer && (n.kids >= 1 || n.id === resolvedMapLayer())));
      if (showLabel) {
        ctx.font = `${hover ? '600 ' : ''}10.5px -apple-system, "PingFang SC", sans-serif`;
        ctx.fillStyle = '#2B2A26';
        ctx.textAlign = 'center';
        ctx.fillText(n.name, s.x, s.y + n.r + 13 / Math.max(mapView.k, 0.6));
      }
    });

    // 悬停提示
    if (mapHoverEdge) {
      const r = mapHoverEdge.ref;
      const ch = (r.evidence && r.evidence.ch) || r.first_ch || '—';
      const text = `${SPATIAL_KIND_CN[r.kind] || r.kind} · ${r.value || ''} · 第 ${ch} 章`;
      drawMapTooltip(ctx, text);
    } else if (mapHoverNode) {
      const n = mapHoverNode;
      const extra = mapMode === 'm2'
        ? (n.unknown ? '方位未知（无方向/距离证据）' : '示意坐标（非真实经纬度）')
        : '层级/拓扑位置，仅用于避让';
      drawMapTooltip(ctx, `${n.name} · ${extra}`);
    }
  }



/* Novel Atlas viewer · 区块面生成器
   职责：把「一组子地点的素材外壳」变成贴合分布、同级互斥的区域轮廓。

   做法是像素场，不是解析几何：
   1. 每个子地点是一个核：位置取节点，半径由它自己的素材宽度决定。
      画布纵向被压到约 1/3，所以核在视觉上是圆、在世界坐标里是竖椭圆。
   2. 网格上每格归给「距离 / 半径」最小的核，比值超过 spread 的格算空白。
      同级区域一起竞争，格集天然不相交，没有交集可挖、也不会两条边界互穿。
   3. 逐区域取格集边界，连成环，再 Chaikin 平滑成手绘感轮廓。

   输出仍是 { polygon, holes }，渲染层不需要知道它是怎么长出来的。 */

  const ATLAS_SURFACE_GRID = 150;
  // 世界 y 的 1 单位在屏幕上只有 x 的 1/3，核的视觉圆在世界坐标里是竖椭圆
  const ATLAS_SURFACE_ASPECT = 3;

  // 在前景格与空白格之间收集有向边（顺时针绕前景），用于连成闭合环。
  function atlas2dSurfaceEdges(mask, G) {
    const key = (i, j) => j * (G + 1) + i;
    const map = new Map();
    const push = (i0, j0, i1, j1) => {
      const k = key(i0, j0);
      if (!map.has(k)) map.set(k, []);
      map.get(k).push({ to: key(i1, j1), dx: i1 - i0, dy: j1 - j0 });
    };
    for (let j = 0; j < G; j++) {
      for (let i = 0; i < G; i++) {
        if (!mask[j * G + i]) continue;
        if (!(j > 0 && mask[(j - 1) * G + i])) push(i, j, i + 1, j);
        if (!(i < G - 1 && mask[j * G + i + 1])) push(i + 1, j, i + 1, j + 1);
        if (!(j < G - 1 && mask[(j + 1) * G + i])) push(i + 1, j + 1, i, j + 1);
        if (!(i > 0 && mask[j * G + i - 1])) push(i, j + 1, i, j);
      }
    }
    return map;
  }

  // 把有向边首尾相接成环；顶点处有多条出边时（对角相接）优先右转。
  function atlas2dSurfaceLoops(mask, G) {
    const edges = atlas2dSurfaceEdges(mask, G);
    const used = new Set();
    const loops = [];
    const turn = (inDx, inDy, dx, dy) => {
      const a = Math.atan2(dy, dx) - Math.atan2(inDy, inDx);
      let t = a;
      while (t <= -Math.PI) t += Math.PI * 2;
      while (t > Math.PI) t -= Math.PI * 2;
      return t;
    };
    Array.from(edges.keys()).forEach(start => {
      if (used.has(start)) return;
      const loop = [];
      let cur = start, inDx = 0, inDy = 0, first = true, guard = 0;
      while (guard++ < G * G * 2) {
        const outs = edges.get(cur);
        if (!outs || !outs.length) break;
        let pick = null;
        for (let k = 0; k < outs.length; k++) {
          const e = outs[k];
          if (used.has(cur + '>' + e.to)) continue;
          if (first) { pick = e; break; }
          const t = turn(inDx, inDy, e.dx, e.dy);
          if (!pick || t < turn(inDx, inDy, pick.dx, pick.dy)) pick = e;
        }
        if (!pick) break;
        used.add(cur + '>' + pick.to);
        loop.push(cur);
        cur = pick.to;
        inDx = pick.dx; inDy = pick.dy;
        first = false;
        if (cur === start) break;
      }
      if (loop.length >= 4) loops.push(loop);
    });
    return loops;
  }

  // 从网格里取出的边界是一圈 90° 台阶，必须先把台阶抹掉再平滑，
  // 否则 Chaikin 只会把每个小拐角切一下，整体仍是锯齿。
  function atlas2dSurfaceSimplify(points, tol) {
    if (!points || points.length < 4) return (points || []).slice();
    const d2seg = (p, a, b) => {
      const vx = b[0] - a[0], vy = b[1] - a[1];
      const len2 = vx * vx + vy * vy;
      if (!len2) return Math.hypot(p[0] - a[0], p[1] - a[1]);
      let t = ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / len2;
      t = Math.max(0, Math.min(1, t));
      return Math.hypot(p[0] - (a[0] + vx * t), p[1] - (a[1] + vy * t));
    };
    const dp = pts => {
      if (pts.length < 3) return pts.slice();
      let idx = -1, far = tol;
      for (let i = 1; i < pts.length - 1; i++) {
        const d = d2seg(pts[i], pts[0], pts[pts.length - 1]);
        if (d > far) { far = d; idx = i; }
      }
      if (idx < 0) return [pts[0], pts[pts.length - 1]];
      const left = dp(pts.slice(0, idx + 1));
      const right = dp(pts.slice(idx));
      return left.slice(0, -1).concat(right);
    };
    // 闭合环先按最远点切成两段，再各自简化
    let far = 1, best = -1;
    for (let i = 1; i < points.length; i++) {
      const d = Math.hypot(points[i][0] - points[0][0], points[i][1] - points[0][1]);
      if (d > best) { best = d; far = i; }
    }
    const a = dp(points.slice(0, far + 1));
    const b = dp(points.slice(far).concat([points[0]]));
    const out = a.slice(0, -1).concat(b.slice(0, -1));
    return out.length >= 3 ? out : points.slice();
  }

  function atlas2dSurfaceRingArea(poly) {    let a = 0;
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length];
      a += p[0] * q[1] - q[0] * p[1];
    }
    return a / 2;
  }

  // 一组区域在同一张场上竞争，返回 Map<id, 掩码>
  // items: [{ id, kernels: [{x,y,r}], clip?: polygon }]
  function atlas2dSurfaceMasks(items, opts) {
    const o = opts || {};
    const G = o.grid || ATLAS_SURFACE_GRID;
    const spread = o.spread || 1.1;
    const cell = 100 / G;
    // 有父级的组：同级区域把父级辖区瓜分干净（行政辖域本来就该铺满）；
    // 没有父级的组：只用核的势力范围，不允许铺到全图。
    const fill = o.fillParent !== false;
    const owner = new Int16Array(G * G).fill(-1);
    const best = new Float32Array(G * G).fill(Infinity);
    // 全量扫描：瓜分父级时，远离所有核的格也得有归属，否则区块之间会留一圈空隙
    const scanAll = fill;
    items.forEach((it, idx) => {
      (it.kernels || []).forEach(k => {
        const r = Math.max(0.4, k.r || 1);
        const i0 = scanAll ? 0 : Math.max(0, Math.floor((k.x - r * spread) / cell));
        const i1 = scanAll ? G - 1 : Math.min(G - 1, Math.ceil((k.x + r * spread) / cell));
        const j0 = scanAll ? 0 : Math.max(0, Math.floor((k.y - r * spread * ATLAS_SURFACE_ASPECT) / cell));
        const j1 = scanAll ? G - 1 : Math.min(G - 1, Math.ceil((k.y + r * spread * ATLAS_SURFACE_ASPECT) / cell));
        for (let j = j0; j <= j1; j++) {
          const wy = (j + 0.5) * cell;
          const ny = (wy - k.y) / (r * ATLAS_SURFACE_ASPECT);
          for (let i = i0; i <= i1; i++) {
            const wx = (i + 0.5) * cell;
            const nx = (wx - k.x) / r;
            const q = Math.hypot(nx, ny);
            const g = j * G + i;
            // 只在「更靠近自己的核」时才换归属，同级区域因此严格互斥
            if (q < best[g]) { best[g] = q; owner[g] = idx; }
          }
        }
      });
    });
    const out = new Map();
    items.forEach((it, idx) => {
      const mask = new Uint8Array(G * G);
      let any = false;
      const hasClip = !!(it.clip && it.clip.length >= 3);
      const needSpread = !hasClip || !fill;
      for (let j = 0; j < G; j++) {
        for (let i = 0; i < G; i++) {
          const g = j * G + i;
          if (owner[g] !== idx) continue;
          // 瓜分父级时不看距离，只要求这格离自己的核最近；否则限制在核的势力范围内
          if (needSpread && best[g] > spread) continue;
          if (hasClip) {
            const wx = (i + 0.5) * cell, wy = (j + 0.5) * cell;
            if (!atlas2dPolyContains([wx, wy], it.clip)) continue;
          }
          mask[g] = 1;
          any = true;
        }
      }
      if (any) out.set(it.id, mask);
    });
    return out;
  }

  // 掩码 → 轮廓：可有多片（被兄弟顶开）、可带洞（内海被外海包住）
  function atlas2dSurfaceFromMask(mask, opts) {
    const o = opts || {};
    const G = o.grid || ATLAS_SURFACE_GRID;
    const cell = 100 / G;
    const rings = atlas2dSurfaceLoops(mask, G).map(loop => {
      const pts = loop.map(k => {
        const i = k % (G + 1), j = Math.floor(k / (G + 1));
        return [i * cell, j * cell];
      });
      return { pts: atlasChaikin(atlas2dSurfaceSimplify(pts, cell * 2), 3), area: Math.abs(atlas2dSurfaceRingArea(pts)) };
    }).filter(r => r.pts.length >= 4);
    if (!rings.length) return null;
    // 被别的环包住就加一层深度：偶数层是外轮廓，奇数层是洞
    rings.forEach(r => {
      r.depth = 0;
      rings.forEach(other => {
        if (other !== r && other.area > r.area && atlas2dPolyContains(r.pts[0], other.pts)) r.depth++;
      });
    });
    const outers = rings.filter(r => r.depth % 2 === 0);
    if (!outers.length) return null;
    // 一个区域可能被兄弟切出好几片（某国被邻国 A、邻国 B 顶开的那种），
    // 全部保留，不能只留最大的一块，否则地图上会凭空缺一块辖区
    const parts = outers.map(outer => ({
      polygon: outer.pts,
      holes: rings.filter(r => r.depth % 2 === 1 && atlas2dPolyContains(r.pts[0], outer.pts)).map(r => r.pts)
    }));
    parts.sort((a, b) => Math.abs(atlas2dSurfaceRingArea(b.polygon)) - Math.abs(atlas2dSurfaceRingArea(a.polygon)));
    return { polygon: parts[0].polygon, holes: parts[0].holes, parts };
  }


/* Novel Atlas viewer · 地图纸面、地形与 stamp
   职责：纸底 / 海陆水洗 / 地形 / 山脊 / 建筑与植被 stamp */
  /* ---------- 示意 2D 绘制 ---------- */
  // 位图资产：构建时资源占位被替换为 data URI；运行时缓存 Image。
  const mapAssetCache = {};
  function mapAsset(full) {
    if (!mapAssetCache[full]) {
      const img = new Image();
      img.src = full;
      mapAssetCache[full] = img;
    }
    return mapAssetCache[full];
  }
  // cover 铺满：保持比例，允许上下/左右微裁，不变形
  function drawCover(ctx, img, rect) {
    if (!img.complete || !img.naturalWidth) return false;
    const iw = img.naturalWidth, ih = img.naturalHeight;
    const scale = Math.max(rect.width / iw, rect.height / ih);
    const w = iw * scale, h = ih * scale;
    ctx.drawImage(img, (rect.width - w) / 2, (rect.height - h) / 2, w, h);
    return true;
  }
  // 把图片 cover 到指定 box（保留 x/y），用于海域纹理，不能复用顶部 0,0 的 drawCover
  function drawBoxCover(ctx, img, box) {
    if (!img.complete || !img.naturalWidth) return false;
    const iw = img.naturalWidth, ih = img.naturalHeight;
    const scale = Math.max(box.w / iw, box.h / ih);
    const w = iw * scale, h = ih * scale;
    ctx.drawImage(img, box.x + (box.w - w) / 2, box.y + (box.h - h) / 2, w, h);
    return true;
  }
  // contain 放入给定矩形，保持比例居中
  function drawContain(ctx, img, x, y, w, h) {
    if (!img.complete || !img.naturalWidth) return false;
    const iw = img.naturalWidth, ih = img.naturalHeight;
    const scale = Math.min(w / iw, h / ih);
    const dw = iw * scale, dh = ih * scale;
    ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
    return true;
  }
  function drawPolyline(ctx, pts) {
    ctx.beginPath();
    pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  }
  /* ---------- 示意 2D 绘制：atlas-kit 数据驱动 ---------- */
  // 21 件手绘底件 webp 在网页里降为可选 stamp；9 件路线/标记/UI 全部由这里代码绘制。
  // 文字、路线、标记位置都来自 map_layout，不烘焙进图片。
  const ATLAS = (MAP_LAYOUT && MAP_LAYOUT.atlas) || {};
  const ATLAS_THEME = Object.assign({
    ink: '#3B332A', accent: '#A66A45', seal: '#A93828', paper: '#E8DCC5',
    water: '#6E8E96', route: '#8A7254', muted: '#8D8070'
  }, ATLAS.palette || {});

  // 素材路径与 id 都不写死：构建时把 atlas-kit/manifest.json 的 web 条目解析成 src，
  // 随数据注入 _assets；这里只按 type / role / web 取素材。
  const ASSET_MANIFEST = FULL_D._assets || {};
  const ASSET_LIST = (ASSET_MANIFEST.assets || [])
    .concat(ASSET_MANIFEST.support_assets || [])
    .filter(a => a.web && a.src);
  const EMPTY_SRC = 'data:image/gif;base64,R0lGODlhAQABAAAAACw=';
  const assetByRole = role => ASSET_LIST.find(a => a.role === role) || null;
  const assetObj = a => a ? { id: a.id, src: a.src } : null;
  const ATLAS_STAMPS = ASSET_LIST
    .filter(a => !a.role && a.type !== 'support' && a.type !== 'base')
    .map(a => ({ id: a.id, type: a.type,
                 pivot: a.pivot || ASSET_MANIFEST.pivot_default || [0.5, 0.875],
                 src: a.src }));
  const ATLAS_STAMP_BY_ID = Object.create(null);
  ATLAS_STAMPS.forEach(a => { ATLAS_STAMP_BY_ID[a.id] = a; });
  // 没被显式配图的节点，按标记类型挑一张通用 kit；山脉、谷、岛这类地理实体不配建筑。
  const ATLAS_AUTO_STAMP = {
    city: { asset: 'arch_city_wall_01', w: 3.6 },
    town: { asset: 'geo_l3_town_01', w: 3.4 },
    hamlet: { asset: 'geo_l3_town_02', w: 3.0 },
    village: { asset: 'arch_village_01', w: 3.2 },
    sect: { asset: 'arch_sect_gate_01', w: 3.6 },
    secret: { asset: 'arch_cave_01', w: 3.2 },
    dock: { asset: 'arch_dock_01', w: 3.2 },
    island: { asset: 'geo_l3_island_rock_01', w: 4.0 },
    reef: { asset: 'geo_l3_island_reef_01', w: 3.2 },
    // 海上的山用山形底件而不是岛形底件：它多半是某座岛的从属地物，
    // 再贴一张岛图会和父级岛屿糊成「两块叠在一起」。
    seaPeak: { asset: 'terrain_peak_01', w: 4.2 }
  };
  function atlasAutoStamp(n) {
    if (!n || n.unknown || n.stamp === false) return null;
    const name = String(n.name || '');
    if (/渡|港|埠|码头|船/.test(name)) return ATLAS_AUTO_STAMP.dock;
    // 岛礁必须用岛屿底件：没有这条规则时，未显式配图的海岛只能画成一个空心圆点
    if (/岛|屿|礁/.test(name)) return n.rank === 3 ? ATLAS_AUTO_STAMP.reef : ATLAS_AUTO_STAMP.island;
    // 海上的山（如青云山）按「海上孤峰」处理，同样不再留空点
    if (n.ref && n.ref.branch === 'ocean' && /山|峰|崖|岭/.test(name)) return ATLAS_AUTO_STAMP.seaPeak;
    const type = atlasMarkerTypeOf(n);
    if (type === 'city') {
      if (/村|寨|集|乡/.test(name)) return ATLAS_AUTO_STAMP.village;
      // 堡/镇/街和 rank3 的小地方用低墙小城，避免一路全是同款城墙
      if (/堡|镇|街/.test(name) || n.rank === 3) return ATLAS_AUTO_STAMP.hamlet;
      return n.rank === 1 ? ATLAS_AUTO_STAMP.city : ATLAS_AUTO_STAMP.town;
    }
    if (type === 'sect') return ATLAS_AUTO_STAMP.sect;
    if (type === 'secret') return ATLAS_AUTO_STAMP.secret;
    return null;
  }
  const FEATHER_CACHE = new Map();
  let ATLAS_WASH_PATTERN = null;
  // 给素材四周做透明度渐隐，避免贴图硬边；结果按图片 + 羽化比例缓存。
  function featheredImage(img, feather = 0.08) {
    if (!img || !img.complete || !img.naturalWidth) return img;
    const key = img.src + '|' + feather;
    if (FEATHER_CACHE.has(key)) return FEATHER_CACHE.get(key);
    const w = img.naturalWidth, h = img.naturalHeight;
    const canvas = document.createElement('canvas');
    canvas.width = w; canvas.height = h;
    const g = canvas.getContext('2d');
    g.drawImage(img, 0, 0);
    const mask = document.createElement('canvas');
    mask.width = w; mask.height = h;
    const m = mask.getContext('2d');
    m.fillStyle = '#fff';
    m.fillRect(0, 0, w, h);
    m.globalCompositeOperation = 'destination-out';
    const f = Math.max(1, Math.min(w, h) * feather);
    let grad = m.createLinearGradient(0, 0, f, 0);
    grad.addColorStop(0, 'rgba(0,0,0,1)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    m.fillStyle = grad; m.fillRect(0, 0, f, h);
    grad = m.createLinearGradient(w, 0, w - f, 0);
    grad.addColorStop(0, 'rgba(0,0,0,1)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    m.fillStyle = grad; m.fillRect(w - f, 0, f, h);
    grad = m.createLinearGradient(0, 0, 0, f);
    grad.addColorStop(0, 'rgba(0,0,0,1)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    m.fillStyle = grad; m.fillRect(0, 0, w, f);
    grad = m.createLinearGradient(0, h, 0, h - f);
    grad.addColorStop(0, 'rgba(0,0,0,1)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
    m.fillStyle = grad; m.fillRect(0, h - f, w, f);
    g.globalCompositeOperation = 'destination-in';
    g.drawImage(mask, 0, 0);
    // 离屏 canvas 当作 Image 用：补齐 drawContain / stamp 依赖的尺寸字段
    canvas.complete = true;
    canvas.naturalWidth = w;
    canvas.naturalHeight = h;
    FEATHER_CACHE.set(key, canvas);
    return canvas;
  }
  const ATLAS_SUPPORT = {
    paper: (assetByRole('paper') || {}).src || EMPTY_SRC,
    sea: (assetByRole('seaTexture') || {}).src || EMPTY_SRC,
    wash: (assetByRole('wash') || {}).src || EMPTY_SRC
  };
  // L1 底形：按区域 shape 自动选用；regions[].base 可显式覆盖（id 同样来自清单）。
  const ATLAS_BASES = {
    land: assetObj(assetByRole('land')),
    sea: assetObj(assetByRole('sea')),
    void: assetObj(assetByRole('void'))
  };
  const ATLAS_BASE_BY_ID = Object.fromEntries(
    ASSET_LIST.filter(a => a.type === 'base').map(a => [a.id, assetObj(a)]));


  function atlasRgba(hex, alpha) {
    const s = String(hex || '#000').replace('#', '');
    const r = parseInt(s.slice(0, 2), 16), g = parseInt(s.slice(2, 4), 16), b = parseInt(s.slice(4, 6), 16);
    return `rgba(${r},${g},${b},${alpha})`;
  }
  function atlasNum(v, d) { return typeof v === 'number' && isFinite(v) ? v : d; }
  function atlasPath(ctx, pts) {
    if (!pts || !pts.length) return false;
    ctx.beginPath();
    pts.forEach((p, i) => {
      const x = Array.isArray(p) ? p[0] : p.x;
      const y = Array.isArray(p) ? p[1] : p.y;
      if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y);
    });
    ctx.closePath();
    return true;
  }
  function atlasBBox(pts) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    (pts || []).forEach(p => {
      const x = Array.isArray(p) ? p[0] : p.x;
      const y = Array.isArray(p) ? p[1] : p.y;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x);
      y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    });
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0, x1, y1 };
  }
  function atlasPointInPoly(pt, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0], yi = poly[i][1];
      const xj = poly[j][0], yj = poly[j][1];
      if (((yi > pt.y) !== (yj > pt.y)) &&
          pt.x < (xj - xi) * (pt.y - yi) / ((yj - yi) || 1e-9) + xi) inside = !inside;
    }
    return inside;
  }
  function atlasSmoothPoints(pts, steps = 12) {
    if (!pts || pts.length < 3) return pts || [];
    const P = [pts[0], ...pts, pts[pts.length - 1]];
    const out = [];
    const cr = (p0, p1, p2, p3, t) => {
      const t2 = t * t, t3 = t2 * t;
      return {
        x: 0.5 * ((2 * p1.x) + (-p0.x + p2.x) * t + (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 + (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3),
        y: 0.5 * ((2 * p1.y) + (-p0.y + p2.y) * t + (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 + (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3)
      };
    };
    for (let i = 0; i < P.length - 3; i++) {
      for (let j = 0; j < steps; j++) out.push(cr(P[i], P[i + 1], P[i + 2], P[i + 3], j / steps));
    }
    out.push(P[P.length - 2]);
    return out;
  }
  function atlasChaikin(poly, iterations = 2) {
    if (!poly || poly.length < 3) return poly || [];
    let p = poly;
    for (let n = 0; n < iterations; n++) {
      const out = [];
      for (let i = 0; i < p.length; i++) {
        const a = p[i], b = p[(i + 1) % p.length];
        out.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25]);
        out.push([a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
      }
      p = out;
    }
    return p;
  }
  function atlasArrow(ctx, tip, from, color, scale) {
    const ang = Math.atan2(tip.y - from.y, tip.x - from.x);
    const s = 7 * (scale || 1);
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2 * (scale || 1);
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(tip.x + Math.cos(ang + Math.PI * 0.78) * s, tip.y + Math.sin(ang + Math.PI * 0.78) * s);
    ctx.lineTo(tip.x, tip.y);
    ctx.lineTo(tip.x + Math.cos(ang - Math.PI * 0.78) * s, tip.y + Math.sin(ang - Math.PI * 0.78) * s);
    ctx.stroke();
    ctx.restore();
  }

  function atlasNodeScreen(n) {
    const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
    return {
      x: n.x * kx + mapView.x,
      y: (n.y + (n._markerDy || 0)) * ky + mapView.y
    };
  }
  function atlasWorldScreen(pt) {
    const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
    return { x: pt[0] * kx + mapView.x, y: pt[1] * ky + mapView.y };
  }
  function atlasMarkerSize(rank, rect) {
    const s = rect.width / 1440;
    if (rank === 1) return Math.round(Math.min(40, Math.max(28, 34 * s)));
    if (rank === 3) return Math.round(Math.min(28, Math.max(18, 21 * s)));
    return Math.round(Math.min(34, Math.max(22, 27 * s)));
  }
  function atlasMarkerSizeOnScreen(rank, rect) {
    return atlasMarkerSize(rank, rect) * mapZoomScale();
  }
  function atlasMarkerTypeOf(n) {
    if (n.marker === 'none') return 'none';
    const explicit = (ATLAS.markers || {})[n.id];
    if (explicit) return explicit;
    if (n.marker) return n.marker;
    const name = n.name || '';
    if (/禁地|秘境|遗迹|洞府|古墓|深渊|墟/.test(name)) return 'secret';
    if (/险|魔|绝|死|断魂|血|凶|禁/.test(name)) return 'danger';
    if (/宗|门|派|阁|殿|寺|观|山门|道观/.test(name)) return 'sect';
    if (/城|京|都|镇|堡|关|州|国|村|寨|集|市|街/.test(name)) return 'city';
    return 'place';
  }

  // 纸底九宫格：四角云纹按高度等比缩放原样绘制，只拉伸四边与中段。
  // 之前整张纸被拉到画布宽高比（宽屏约 2.2 : 1），角花与边框线跟着变形。
  function drawPaperNineSlice(ctx, img, rect) {
    const iw = img.naturalWidth, ih = img.naturalHeight;
    // 源图切块：横向 17%、纵向 26%，刚好包住角上的云纹
    const sx = iw * 0.17, sy = ih * 0.26;
    // 角块按「画布高 / 源图高」等比缩放；窄屏时角块最多各占 30% 宽
    const k = Math.min(rect.height / ih, rect.width * 0.3 / sx);
    // 接缝取整，避免切片之间出现半透明的细缝
    const dx = Math.round(sx * k), dy = Math.round(sy * k);
    const w = rect.width, h = rect.height;
    const x2 = w - dx, y2 = h - dy;
    const mw = iw - 2 * sx, mh = ih - 2 * sy;
    const cw = x2 - dx, ch = y2 - dy;
    // 四角：不变形
    ctx.drawImage(img, 0, 0, sx, sy, 0, 0, dx, dy);
    ctx.drawImage(img, iw - sx, 0, sx, sy, x2, 0, w - x2, dy);
    ctx.drawImage(img, 0, ih - sy, sx, sy, 0, y2, dx, h - y2);
    ctx.drawImage(img, iw - sx, ih - sy, sx, sy, x2, y2, w - x2, h - y2);
    // 四边：只沿边方向拉伸，边框线粗细不变
    ctx.drawImage(img, sx, 0, mw, sy, dx, 0, cw, dy);
    ctx.drawImage(img, sx, ih - sy, mw, sy, dx, y2, cw, h - y2);
    ctx.drawImage(img, 0, sy, sx, mh, 0, dy, dx, ch);
    ctx.drawImage(img, iw - sx, sy, sx, mh, x2, dy, w - x2, ch);
    // 中段
    ctx.drawImage(img, sx, sy, mw, mh, dx, dy, cw, ch);
  }

  function drawAtlasPaper(ctx, rect) {
    ctx.fillStyle = ATLAS_THEME.paper;
    ctx.fillRect(0, 0, rect.width, rect.height);
    const paper = mapAsset(ATLAS_SUPPORT.paper);
    const ready = paper.complete && paper.naturalWidth;
    if (!ready) { paper.onload = () => { if (curView === 'map') drawMap(); }; }

    if (ready) {
      // 纸底九宫格：角花与边框线不变形，只拉伸四边与中段
      drawPaperNineSlice(ctx, paper, rect);
    } else {
      // 素材未就绪时的代码框，避免白屏
      ctx.save();
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.route, 0.5);
      ctx.lineWidth = 1.2;
      ctx.strokeRect(10.5, 10.5, rect.width - 21, rect.height - 21);
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.route, 0.28);
      ctx.strokeRect(16.5, 16.5, rect.width - 33, rect.height - 33);
      ctx.restore();
    }
  }

  function drawAtlasRegionBase(ctx, reg, rect) {
    if (!reg || !reg.polygon) return;
    // 底形只属于 L1：子区域即使带了 base 字段、或 shape 恰好是 land，也不画大陆底图
    if ((reg.level || 1) !== 1) return;
    const spec = (reg.base && ATLAS_BASE_BY_ID[reg.base]) || ATLAS_BASES[reg.shape];
    if (!spec) return;
    const rawImg = mapAsset(spec.src);
    if (!rawImg.complete || !rawImg.naturalWidth) {
      rawImg.onload = () => { if (curView === 'map') drawMap(); };
      return;
    }
    const img = featheredImage(rawImg, atlasNum(reg.baseFeather, 0.16));
    const pts = atlasChaikin(reg.polygon, 3).map(p => atlasWorldScreen(p));
    if (pts.length < 3) return;
    const box = atlasBBox(pts);
    ctx.save();
    // 按本级轮廓裁切：底图仍 contain 完整展示、不缩放裁边，只在本级区域内显形；
    // 切线落在同一条轮廓的海岸湿边下方，由湿边收口，不会露硬边。
    atlasPath(ctx, pts);
    ctx.clip();
    // 大陆底图只当纹理：0.42 的墨色底图会把上面的分区色洗盖成灰蒙蒙一片
    ctx.globalAlpha = atlasNum(reg.baseOpacity, reg.shape === 'land' ? 0.26 : 0.5);
    drawContain(ctx, img, box.x, box.y, box.w, box.h);
    ctx.restore();
  }

  // 嵌套区域配色：按嵌套深度分「色系」，同系内再按区域 id 选一个变体。
  // 父级暖赭、子级青绿、再深一级紫檀；相邻的兄弟不会全撞成同一个颜色。
  const ATLAS_TINT_FAMILIES = [
    ['#B27A4C', '#A8874F', '#B08958'],   // 赭石 / 秋香 / 黄栌
    ['#5F7F66', '#5E8A80', '#6E8A57'],   // 苔绿 / 青瓷 / 竹青
    ['#7A5F7C', '#5F7089', '#86625A']   // 紫檀 / 黛蓝 / 赭紫
  ];
  function atlasHash(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function atlasShade(hex, f) {
    const n = parseInt(String(hex || '#000').replace('#', ''), 16);
    const c = v => Math.max(0, Math.min(255, Math.round(v * f)));
    return '#' + [c(n >> 16), c((n >> 8) & 255), c(n & 255)]
      .map(v => v.toString(16).padStart(2, '0')).join('');
  }
  function atlasRegionTint(reg) {
    // 海面下的二级海域用更深的靛青，才能在蓝色海面上分出内外
    if (reg.shape === 'sea') return '#3F6C76';
    if (reg.shape === 'void') return '#8A7185';
    const depth = reg.layer ? atlas2dAncestorChain(reg.layer).length : 2;
    const fam = ATLAS_TINT_FAMILIES[Math.min(ATLAS_TINT_FAMILIES.length - 1, Math.max(0, depth - 2))];
    return fam[atlasHash(String(reg.id || reg.layer || '')) % fam.length];
  }

  // L2 区域：平涂一层低透明度色洗，边界处向内加深，让辖区有明确的「边」。
  // 之前用径向渐变、边缘反而最淡，分区在大陆底图上只剩一圈若有若无的细线。
  function drawAtlasSubRegion(ctx, reg, rect, parentPoly) {
    if (!reg || !reg.polygon || reg.polygon.length < 3) return;
    const tint = atlasRegionTint(reg);
    const sea = reg.shape === 'sea';
    // 面积越大越淡，小州小国反而要实一点；上下级叠在一起时才看得出层次
    const bb = atlasBBox(atlasChaikin(reg.polygon, 2).map(p => atlasWorldScreen(p)));
    const span = Math.max(60, Math.max(bb.w, bb.h));
    const a0 = (sea ? 0.12 : 0.15) + Math.min(0.12, 150 / span);
    // 一个区域可能由好几片组成（被兄弟顶开），每片都可带洞（内海被外海包住）
    const rings = [];
    (reg.parts && reg.parts.length ? reg.parts : [{ polygon: reg.polygon, holes: reg.holes || [] }])
      .forEach(part => {
        rings.push(atlasChaikin(part.polygon, 2).map(p => atlasWorldScreen(p)));
        (part.holes || []).forEach(h => rings.push(atlasChaikin(h, 2).map(p => atlasWorldScreen(p))));
      });
    if (!rings.length) return;
    const traceAll = () => {
      ctx.beginPath();
      rings.forEach(pp => {
        ctx.moveTo(pp[0].x, pp[0].y);
        for (let i = 1; i < pp.length; i++) ctx.lineTo(pp[i].x, pp[i].y);
        ctx.closePath();
      });
    };
    ctx.save();
    // 子区块一律裁在父级轮廓里：父级可能是凹多边形，收紧后的子边仍可能跨出凹口，
    // 靠裁剪兜底，保证「父包住子」在任何形状下都成立。
    if (parentPoly && parentPoly.length >= 3) {
      const outer = atlasChaikin(parentPoly, 3).map(p => atlasWorldScreen(p));
      if (outer.length >= 3) {
        ctx.beginPath();
        ctx.moveTo(outer[0].x, outer[0].y);
        for (let i = 1; i < outer.length; i++) ctx.lineTo(outer[i].x, outer[i].y);
        ctx.closePath();
        ctx.clip();
      }
    }
    ctx.lineJoin = 'round';
    // 1) 平涂
    traceAll();
    ctx.fillStyle = atlasRgba(tint, a0);
    ctx.fill('evenodd');
    // 2) 边界向内加深：裁进本区后沿轮廓描两道宽线，只留内侧一半，形成内沿晕边
    ctx.save();
    traceAll();
    ctx.clip('evenodd');
    [[rect.width * 0.009, a0 * 0.5], [rect.width * 0.0035, a0 * 0.65]].forEach(([half, la]) => {
      traceAll();
      ctx.strokeStyle = atlasRgba(tint, la);
      ctx.lineWidth = half * 2;
      ctx.stroke();
    });
    // 3) 水渍纹理：正片叠底压进纸里，避免整片纯色
    const wash = mapAsset(ATLAS_SUPPORT.wash);
    const hasWash = wash.complete && !!wash.naturalWidth;
    if (hasWash && !ATLAS_WASH_PATTERN) ATLAS_WASH_PATTERN = ctx.createPattern(wash, 'repeat');
    // 纹理锚在世界坐标：缩放/平移时跟着地图走，不会在纸面上「游」
    if (hasWash && ATLAS_WASH_PATTERN && ATLAS_WASH_PATTERN.setTransform && typeof DOMMatrix === 'function') {
      const kx = mapView.kx || mapView.k || 1, ky = mapView.ky || kx;
      ATLAS_WASH_PATTERN.setTransform(new DOMMatrix([25 * kx / 1024, 0, 0, 25 * ky / 1024, mapView.x, mapView.y]));
    }
    if (hasWash && ATLAS_WASH_PATTERN) {
      traceAll();
      ctx.globalCompositeOperation = 'multiply';
      ctx.globalAlpha = sea ? 0.18 : 0.26;
      ctx.fillStyle = ATLAS_WASH_PATTERN;
      ctx.fill('evenodd');
      ctx.globalCompositeOperation = 'source-over';
      ctx.globalAlpha = 1;
    }
    ctx.restore();
    // 4) 同色细线收形
    traceAll();
    ctx.strokeStyle = atlasRgba(tint, sea ? 0.34 : 0.42);
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  }

  function drawAtlasLand(ctx, reg, rect) {
    if (!reg.polygon) return;
    const pts = atlasChaikin(reg.polygon, 3).map(p => atlasWorldScreen(p));
    if (pts.length < 3) return;
    const b = atlasBBox(pts);
    ctx.save();
    atlasPath(ctx, pts);
    // 陆块要有可辨识的底色：只靠底形图时，大陆在纸上几乎和空白纸一样
    const g = ctx.createLinearGradient(0, b.y, 0, b.y + b.h);
    g.addColorStop(0, 'rgba(214,193,157,0.12)');
    g.addColorStop(0.55, 'rgba(208,186,148,0.17)');
    g.addColorStop(1, 'rgba(196,172,132,0.21)');
    ctx.fillStyle = g;
    ctx.fill();
    // 低频水彩斑驳，避免整块死板
    ctx.save();
    atlasPath(ctx, pts);
    ctx.clip();
    [
      [0.30, 0.30, 0.40, 0.26, 0.035],
      [0.62, 0.52, 0.30, 0.20, 0.028],
      [0.44, 0.76, 0.36, 0.16, 0.024]
    ].forEach(([fx, fy, fw, fh, a], i) => {
      ctx.beginPath();
      ctx.ellipse(b.x + b.w * fx, b.y + b.h * fy, b.w * fw, b.h * fh, 0.2, 0, Math.PI * 2);
      ctx.fillStyle = i % 2 ? `rgba(246,241,228,${a})` : `rgba(150,120,80,${a})`;
      ctx.fill();
    });
    ctx.restore();
    // 海岸湿边：宽描边 + 阴影把边界化开，再压一条很淡的墨线收形
    ctx.save();
    atlasPath(ctx, pts);
    ctx.strokeStyle = 'rgba(150,124,86,0.16)';
    ctx.lineWidth = Math.max(8, rect.width * 0.007);
    ctx.shadowColor = 'rgba(120,96,64,0.22)';
    ctx.shadowBlur = Math.max(10, rect.width * 0.009);
    ctx.stroke();
    ctx.restore();
    ctx.save();
    atlasPath(ctx, pts);
    ctx.strokeStyle = 'rgba(96,78,54,0.15)';
    ctx.lineWidth = 1.1;
    ctx.stroke();
    ctx.restore();
    ctx.restore();
  }

  function drawAtlasWaterPoly(ctx, pts, rect, opt) {
    if (!pts || pts.length < 3) return;
    const screen = pts.map(p => atlasWorldScreen(p));
    const b = atlasBBox(screen);
    ctx.save();
    atlasPath(ctx, screen);
    const g = ctx.createLinearGradient(0, b.y, 0, b.y + b.h);
    g.addColorStop(0, atlasRgba(ATLAS_THEME.water, opt.top));
    g.addColorStop(0.62, atlasRgba(ATLAS_THEME.water, opt.mid));
    g.addColorStop(1, atlasRgba('#4F7179', opt.bottom));
    ctx.fillStyle = g;
    ctx.fill();

    // 低频水彩斑驳：代码生成的湿边/水痕，不依赖固定纹理
    ctx.save();
    atlasPath(ctx, screen);
    ctx.clip();
    [
      [0.22, 0.24, 0.42, 0.22, 0.05],
      [0.55, 0.16, 0.46, 0.18, 0.04],
      [0.34, 0.58, 0.34, 0.14, 0.04],
      [0.68, 0.52, 0.30, 0.16, 0.035],
      [0.15, 0.72, 0.38, 0.12, 0.03]
    ].forEach(([fx, fy, fw, fh, a], i) => {
      ctx.beginPath();
      ctx.ellipse(b.x + b.w * fx, b.y + b.h * fy, b.w * fw, b.h * fh, 0.25, 0, Math.PI * 2);
      ctx.fillStyle = i % 2 ? `rgba(246,248,242,${a})` : `rgba(58,84,91,${a})`;
      ctx.fill();
    });
    ctx.restore();

    // 可选海面纹理：默认关闭，避免固定纹理的矩形边缘
    if (opt.texture) {
      const tex = mapAsset(ATLAS_SUPPORT.sea);
      if (tex.complete && tex.naturalWidth) {
        ctx.save();
        ctx.globalAlpha = 0.18;
        ctx.clip();
        drawBoxCover(ctx, tex, b);
        ctx.restore();
      } else if (!tex.complete) tex.onload = () => { if (curView === 'map') drawMap(); };
    }

    // 波纹：clip 内横线，越靠下越淡
    ctx.save();
    atlasPath(ctx, screen);
    ctx.clip();
    const gap = Math.max(34, rect.height * 0.064);
    for (let y = b.y + gap * 1.5; y < b.y + b.h; y += gap) {
      ctx.beginPath();
      for (let x = b.x - 8; x <= b.x + b.w + 8; x += 7) {
        const yy = y + Math.sin((x - b.x) * 0.045 + y * 0.012) * 2.3;
        if (x === b.x - 8) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
      }
      ctx.strokeStyle = `rgba(244,246,241,${0.085 + Math.min(0.045, (y - b.y) / Math.max(b.h, 1) * 0.045)})`;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    }
    ctx.restore();

    // 海岸：先一圈模糊湿边，再压一条细墨线
    ctx.save();
    atlasPath(ctx, screen);
    ctx.strokeStyle = atlasRgba('#5B7A80', 0.20);
    ctx.lineWidth = 10;
    ctx.shadowColor = atlasRgba('#5B7A80', 0.34);
    ctx.shadowBlur = 16;
    ctx.stroke();
    ctx.restore();
    ctx.save();
    atlasPath(ctx, screen);
    ctx.strokeStyle = atlasRgba('#456469', opt.coast);
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();
    ctx.restore();
  }

  function drawAtlasSea(ctx, reg, rect) {
    drawAtlasWaterPoly(ctx, atlasChaikin(reg.polygon, 3), rect, {
      top: 0.12, mid: 0.27, bottom: 0.36,
      coast: 0.48,
      texture: ATLAS.seaTexture === true
    });
  }
  function drawAtlasVoid(ctx, reg, rect) {
    if (!reg.polygon) return;
    const pts = atlasChaikin(reg.polygon, 2).map(p => atlasWorldScreen(p));
    ctx.save();
    atlasPath(ctx, pts);
    ctx.fillStyle = 'rgba(243,236,221,0.62)';
    ctx.shadowColor = 'rgba(90,70,40,0.20)';
    ctx.shadowBlur = 18;
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = 'rgba(201,185,143,0.80)';
    ctx.lineWidth = 1.3;
    ctx.setLineDash([7, 5]);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.strokeStyle = 'rgba(59,51,42,0.20)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  }

  // 势力面：半透明色块 + 虚线边界 + 层名标签。画在底图/地形之后、建筑与路线之前。
  function drawAtlasPolitical(ctx, rect) {
    const list = (mapModel && mapModel.political) || [];
    if (!mapPoliticalOn || !list.length) return;
    list.forEach(t => {
      const pts = atlasChaikin(t.polygon, 2).map(p => atlasWorldScreen(p));
      if (pts.length < 3) return;
      ctx.save();
      ctx.beginPath();
      pts.forEach((p, i) => { if (i) ctx.lineTo(p.x, p.y); else ctx.moveTo(p.x, p.y); });
      ctx.closePath();
      ctx.globalAlpha = t.opacity;
      ctx.fillStyle = t.color;
      ctx.fill();
      ctx.globalAlpha = 0.55;
      ctx.strokeStyle = t.color;
      ctx.lineWidth = 1.1;
      ctx.setLineDash([5, 4]);
      ctx.stroke();
      ctx.restore();
      if (t.name && t.label_at) {
        const p = atlasWorldScreen(t.label_at);
        const fs = Math.max(11, Math.min(14, rect.width / 90));
        ctx.save();
        ctx.font = `600 ${fs}px "Songti SC","SimSun",serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        const w = ctx.measureText(t.name).width;
        ctx.fillStyle = 'rgba(243,236,221,0.76)';
        ctx.fillRect(p.x - w / 2 - 4, p.y - fs * 0.82, w + 8, fs * 1.64);
        ctx.fillStyle = atlasShade(t.color, 0.55);
        ctx.globalAlpha = 0.9;
        ctx.fillText(t.name, p.x, p.y);
        ctx.restore();
      }
    });
  }

  function drawAtlasRidgeFallback(ctx, ridge) {
    const pts = smoothWorldPoints(ridge.points).map(p => atlasWorldScreen(p));
    if (pts.length < 2) return;
    const z = mapZoomScale();
    ctx.save();
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.22);
    ctx.lineWidth = 7 * z;
    ctx.lineJoin = 'round';
    drawPolyline(ctx, pts);
    ctx.stroke();
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.55);
    ctx.lineWidth = Math.max(1.2, (ridge.width || 1.8) * 0.9) * z;
    drawPolyline(ctx, pts);
    ctx.stroke();
    ctx.restore();
  }
  function smoothWorldPoints(points) {
    const raw = (points || []).map(p => ({ x: p[0], y: p[1] }));
    return atlasSmoothPoints(raw, 10);
  }
  function drawAtlasStamp(ctx, spec, rect, nodesById) {
    const asset = ATLAS_STAMP_BY_ID[spec.asset];
    if (!asset) return false;
    const rawImg = mapAsset(asset.src);
    if (!rawImg.complete || !rawImg.naturalWidth) {
      rawImg.onload = () => { if (curView === 'map') drawMap(); };
      return false;
    }
    // 建筑/岛屿走正片叠底，白底已是中性色，羽化只需削掉贴图硬边；削多了会糊成灰团
    const typeFeather = { architecture: 0.06, stamp: 0.06 };
    const img = featheredImage(rawImg, atlasNum(spec.feather, typeFeather[asset.type] || 0.08));
    let cx = atlasNum(spec.x, 50), cy = atlasNum(spec.y, 50);
    let node = null;
    if (spec.attach) {
      if (!nodesById || !nodesById.has(spec.attach)) return false;
      node = nodesById.get(spec.attach);
      if (node.layer && map2dLayer !== 'all' && node.layer !== map2dLayer) return false;
      cx = node.x;
      cy = node.y + atlasNum(spec.offsetY, 0);
    } else if (spec.layer && map2dLayer !== 'all' && spec.layer !== map2dLayer) {
      return false;
    }
    const defaults = { terrain: 14, water: 10, architecture: 8, vegetation: 6, stamp: 7 };
    // 挂在节点上的建筑/岛屿整体放大一档：原来只有画布宽的 2.6%–4.8%，宽屏上只有 30px 左右。
    // 模型里的碰撞框（50-map-model 的 stampWorldSize）用的是同一个倍数。
    const wWorld = atlasNum(spec.w, defaults[asset.type] || 8) * (spec.attach ? ATLAS_STAMP_SCALE : 1);
    const p = atlasWorldScreen([cx, cy]);
    const x = p.x;
    const y = p.y;
    const w = wWorld / 100 * rect.width * mapZoomScale();
    const h = w * img.naturalHeight / img.naturalWidth;
    const pivot = spec.anchor === 'center' ? [0.5, 0.5] : (asset.pivot || [0.5, 0.875]);
    ctx.save();
    ctx.translate(x, y);
    if (spec.rotation) ctx.rotate(spec.rotation * Math.PI / 180);
    if (spec.flip) ctx.scale(-1, 1);
    ctx.globalAlpha = atlasNum(spec.opacity, spec.attach ? 0.95 : 0.86);
    // 正片叠底：白底让出纸色，只留墨线与设色，素材才像画在图上而不是贴上去
    // 山形类底件压在海面上时同样需要叠底，否则山体自带的水彩色会把海面盖成一块实色。
    if (asset.type === 'architecture' || asset.type === 'stamp' || (asset.type === 'terrain' && spec.attach)) {
      ctx.globalCompositeOperation = 'multiply';
    }
    // L4 建筑先垫一层台基，形成「院里有殿」的层叠感
    const plinth = node && placeLevel(node.ref) === 4 && asset.type === 'architecture' && spec.plinth !== false
      ? ATLAS_STAMP_BY_ID.geo_l4_plinth_01 : null;
    if (plinth) {
      const pi = mapAsset(plinth.src);
      if (pi.complete && pi.naturalWidth) {
        const pw = w * 1.24, ph = pw * img.naturalHeight / img.naturalWidth;
        ctx.globalAlpha = 0.55;
        ctx.drawImage(pi, -pw * pivot[0], -ph * pivot[1] + h * 0.04, pw, ph);
        ctx.globalAlpha = atlasNum(spec.opacity, spec.attach ? 0.95 : 0.86);
      }
    }
    ctx.drawImage(img, -w * pivot[0], -h * pivot[1], w, h);
    ctx.restore();
    const box = { x: x - w * pivot[0] - 2, y: y - h * pivot[1] - 2, w: w + 4, h: h + 4 };
    if (node) {
      node._hasStamp = true;
      node._stampBox = box;
    }
    return { box, architecture: asset.type === 'architecture' };
  }
  function drawAtlasStamps(ctx, rect) {
    const list = Array.isArray(ATLAS.stamps) ? ATLAS.stamps.slice() : [];
    const nodes = mapModel.nodes || [];
    const nodesById = new Map(nodes.map(n => [n.id, n]));
    nodes.forEach(n => { n._hasStamp = false; n._stampBox = null; n._markerDy = 0; });
    list.sort((a, b) => atlasNum(a.order, 0) - atlasNum(b.order, 0));
    let drawn = 0;
    const boxes = [];
    const explicit = new Set();
    list.forEach(s => {
      if (s.attach) explicit.add(s.attach);
      const out = drawAtlasStamp(ctx, s, rect, nodesById);
      if (!out) return;
      drawn++;
      if (out.architecture && out.box) boxes.push({ id: s.attach || null, box: out.box });
    });
    // 显式清单之外的地点自动兜底配图，避免地图上只有零星几个点有建筑
    const regionIds = new Set((mapModel.regions || []).map(r => r.layer).filter(Boolean));
    nodes.forEach(n => {
      if (!n.id || explicit.has(n.id) || regionIds.has(n.id)) return;
      const pick = atlasAutoStamp(n);
      if (!pick) return;
      const rankScale = n.rank === 1 ? 1.1 : (n.rank === 3 ? 0.85 : 1);
      // L4 是院落内部建筑，再小一档，才不会盖住它所属的 L3 城
      const levelScale = placeLevel(n.ref) === 4 ? 0.62 : 1;
      // 同一底件反复出现会看出「复制粘贴」：按节点 id 做确定性的翻转与 ±3° 微旋转
      const hv = atlasHash(n.id);
      const out = drawAtlasStamp(ctx, {
        asset: pick.asset, attach: n.id, w: pick.w * rankScale * levelScale,
        flip: hv % 2 === 1, rotation: (hv % 7) - 3
      }, rect, nodesById);
      if (!out) return;
      drawn++;
      if (out.architecture && out.box) boxes.push({ id: n.id, box: out.box });
    });
    return { drawn, boxes };
  }

  function drawAtlasTerrain(ctx, rect) {
    const terrain = mapModel.terrain || {};
    const nodesById = new Map((mapModel.nodes || []).map(n => [n.id, n]));
    const visibleRegions = new Set((mapModel.regions || []).map(r => r.id));
    const featureVisible = f => !f.region || visibleRegions.has(f.region);

    // 山脊：默认直接使用手绘底件 ridge；无图时退回代码墨线
    (terrain.ridges || []).filter(featureVisible).forEach((ridge, i) => {
      const pts = ridge.points || [];
      if (ATLAS.terrainStamps !== false && pts.length >= 2) {
        const b = atlasBBox(pts);
        const ridgeId = (i % 2 && ATLAS_STAMP_BY_ID.terrain_ridge_02) ? 'terrain_ridge_02' : 'terrain_ridge_01';
        const w = Math.max(8, Math.min(24, b.w * 1.35 + 5));
        drawAtlasStamp(ctx, {
          asset: ridgeId, x: b.x + b.w / 2, y: Math.min(96, b.y + b.h + 1.5),
          w, opacity: 0.62
        }, rect, nodesById);
      } else {
        drawAtlasRidgeFallback(ctx, ridge);
      }
    });

    // 河流：双线水脉，不用固定底件
    (terrain.rivers || []).filter(featureVisible).forEach(r => {
      const pts = smoothWorldPoints(r.points).map(p => atlasWorldScreen(p));
      if (pts.length < 2) return;
      const z = mapZoomScale();
      const w = Math.max(1.2, (r.width || 1) * rect.width / 100 * 0.55) * z;
      ctx.save();
      ctx.lineCap = 'round';
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.water, 0.22);
      ctx.lineWidth = w * 3.2;
      drawPolyline(ctx, pts); ctx.stroke();
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.water, 0.62);
      ctx.lineWidth = w;
      drawPolyline(ctx, pts); ctx.stroke();
      ctx.strokeStyle = 'rgba(245,247,242,0.45)';
      ctx.lineWidth = Math.max(0.7, w * 0.35);
      drawPolyline(ctx, pts); ctx.stroke();
      ctx.restore();
    });

    (terrain.lakes || []).filter(featureVisible).forEach(lake => {
      drawAtlasWaterPoly(ctx, atlasChaikin(lake.polygon, 2), rect, {
        top: 0.18, mid: 0.34, bottom: 0.38, coast: 0.32, texture: false
      });
    });

    (terrain.islets || []).filter(() => map2dLayer === 'all' || !mapModel.regions.length || (mapModel.regions || []).some(r => r.shape === 'sea')).forEach(islet => {
      const p = atlasWorldScreen([islet.x, islet.y]);
      const x = p.x, y = p.y;
      const r = Math.max(2.5, (islet.r || 1.2) / 100 * rect.width) * mapZoomScale();
      ctx.save();
      ctx.beginPath();
      ctx.ellipse(x, y, r * 1.35, r * 0.78, 0, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(232,220,197,0.86)';
      ctx.shadowColor = 'rgba(90,70,40,0.22)';
      ctx.shadowBlur = 6;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.32);
      ctx.lineWidth = 0.9;
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x - r * 0.45, y - r * 0.12);
      ctx.lineTo(x, y - r * 0.62);
      ctx.lineTo(x + r * 0.38, y - r * 0.08);
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.26);
      ctx.stroke();
      ctx.restore();
    });
  }



/* Novel Atlas viewer · 地图路线、标记、文字与装饰
   职责：路线 / 图标 / 地名 / 题签 / 印章 / 免责声明 */
  function drawAtlasRoutes(ctx, rect) {
    const nodesById = new Map((mapModel.nodes || []).map(n => [n.id, n]));
    const seaPolys = (mapModel.regions || []).filter(r => r.shape === 'sea' && r.polygon).map(r => r.polygon);
    const labels = [];
    (mapModel.routes || []).forEach(route => {
      const a = nodesById.get(route.s), b = nodesById.get(route.t);
      if (!a || !b) return;
      const world = [{ x: a.x, y: a.y }]
        .concat((route.curve || []).map(p => ({ x: p[0], y: p[1] })))
        .concat([{ x: b.x, y: b.y }]);
      const pts = atlasSmoothPoints(world, 14).map(p => atlasWorldScreen([p.x, p.y]));
      if (pts.length < 2) return;
      const sea = route.tone === 'sea' || seaPolys.some(poly =>
        atlasPointInPoly({ x: a.x, y: a.y }, poly) ||
        atlasPointInPoly({ x: b.x, y: b.y }, poly));
      const isRiver = route.kind === 'river';
      const solid = route.kind === 'road' || isRiver;
      const color = isRiver ? ATLAS_THEME.water : (sea ? '#6F8B93' : ATLAS_THEME.route);
      const alpha = sea ? 0.82 : 0.88;
      const z = mapZoomScale();
      ctx.save();
      ctx.lineCap = 'round';
      ctx.strokeStyle = atlasRgba(color, alpha);
      ctx.lineWidth = (isRiver ? 1.5 : (sea ? 2.1 : 1.9)) * z;
      ctx.setLineDash(solid ? [] : [7 * z, 5 * z]);
      drawPolyline(ctx, pts);
      ctx.stroke();
      ctx.setLineDash([]);
      // 端点：小墨点，避免“无头线段”
      if (!isRiver) {
        [pts[0], pts[pts.length - 1]].forEach(p => {
          ctx.beginPath(); ctx.arc(p.x, p.y, 2.4 * z, 0, Math.PI * 2);
          ctx.fillStyle = atlasRgba(color, 0.58); ctx.fill();
          ctx.strokeStyle = atlasRgba(ATLAS_THEME.paper, 0.7); ctx.lineWidth = 0.8 * z; ctx.stroke();
        });
      }
      if (!solid) {
        const tip = pts[pts.length - 1], from = pts[Math.max(0, pts.length - 8)];
        atlasArrow(ctx, tip, from, atlasRgba(color, 0.92), z);
      }
      ctx.restore();
      if (route.label) {
        const idx = Math.max(0, Math.floor(pts.length * 0.56));
        const p = pts[idx];
        const labelFont = 12 * mapLabelScale();
        ctx.save();
        ctx.font = `${labelFont}px -apple-system,"PingFang SC",sans-serif`;
        const tw = ctx.measureText(route.label).width;
        ctx.restore();
        labels.push({
          kind: 'route', text: route.label, x: p.x, y: p.y - labelFont * 0.8,
          w: tw + 8, h: labelFont * 1.45, priority: 3, color: sea ? '#627E86' : '#7A3B2E', font: labelFont
        });
      }
    });
    return labels;
  }

  function drawAtlasMarker(ctx, type, cx, cy, size, highlighted) {
    if (type === 'none') return;
    const u = size / 100;
    if (!u) return;
    const px = v => v / u;
    ctx.save();
    // 图标局部坐标是 0–100，缩放后必须先平移到左上角，否则整个图标会向右下偏 size/2。
    ctx.translate(cx - size / 2, cy - size / 2);
    ctx.scale(u, u);
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    if (highlighted) {
      ctx.beginPath(); ctx.arc(50, 50, 48, 0, Math.PI * 2);
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.seal, 0.75); ctx.lineWidth = px(2.2); ctx.stroke();
    }
    ctx.beginPath(); ctx.arc(50, 50, 44, 0, Math.PI * 2);
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.34); ctx.lineWidth = px(0.9); ctx.stroke();
    ctx.beginPath(); ctx.arc(50, 50, 40, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(232,220,197,0.20)'; ctx.fill();

    if (type === 'city') {
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.86); ctx.lineWidth = px(1.1);
      ctx.beginPath();
      ctx.moveTo(27, 64); ctx.lineTo(27, 50); ctx.lineTo(32, 50); ctx.lineTo(32, 46);
      ctx.lineTo(38, 46); ctx.lineTo(38, 50); ctx.lineTo(44, 50); ctx.lineTo(44, 46);
      ctx.lineTo(50, 46); ctx.lineTo(50, 50); ctx.lineTo(56, 50); ctx.lineTo(56, 46);
      ctx.lineTo(62, 46); ctx.lineTo(62, 50); ctx.lineTo(68, 50); ctx.lineTo(68, 64);
      ctx.closePath(); ctx.stroke();
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.50); ctx.lineWidth = px(0.8);
      ctx.beginPath(); ctx.moveTo(27, 57); ctx.lineTo(68, 57); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(46, 64); ctx.lineTo(46, 58); ctx.lineTo(48, 55.5);
      ctx.lineTo(50, 54.5); ctx.lineTo(52.5, 55.5); ctx.lineTo(54, 58); ctx.lineTo(54, 64);
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.84); ctx.lineWidth = px(1); ctx.stroke();
      ctx.beginPath(); ctx.arc(50, 60, 2.2, Math.PI, Math.PI * 2);
      ctx.fillStyle = atlasRgba(ATLAS_THEME.accent, 0.55); ctx.fill();
    } else if (type === 'sect') {
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.84); ctx.lineWidth = px(1.2);
      ctx.beginPath();
      ctx.moveTo(29, 49); ctx.quadraticCurveTo(50, 36, 71, 49); ctx.stroke();
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.68); ctx.lineWidth = px(1);
      ctx.beginPath(); ctx.moveTo(27, 51); ctx.quadraticCurveTo(50, 40, 73, 51); ctx.stroke();
      ctx.lineWidth = px(1.1);
      ctx.beginPath();
      ctx.moveTo(40, 51); ctx.lineTo(40, 67); ctx.moveTo(60, 51); ctx.lineTo(60, 67);
      ctx.moveTo(36, 67); ctx.lineTo(64, 67); ctx.stroke();
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.accent, 0.68);
      ctx.beginPath();
      ctx.moveTo(46, 67); ctx.lineTo(46, 59); ctx.lineTo(48, 56);
      ctx.lineTo(50, 55); ctx.lineTo(52, 56); ctx.lineTo(54, 59); ctx.lineTo(54, 67);
      ctx.stroke();
    } else if (type === 'secret') {
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.72); ctx.lineWidth = px(1.25);
      ctx.beginPath();
      for (let a = 0; a <= Math.PI * 5; a += 0.22) {
        const r = 4.5 + a * 1.45;
        const x = 50 + Math.cos(a) * r, y = 50 + Math.sin(a) * r;
        if (a === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.beginPath(); ctx.arc(50, 50, 2.1, 0, Math.PI * 2);
      ctx.fillStyle = atlasRgba(ATLAS_THEME.seal, 0.78); ctx.fill();
      ctx.beginPath(); ctx.arc(66, 34, 1.7, 0, Math.PI * 2);
      ctx.fillStyle = atlasRgba(ATLAS_THEME.accent, 0.55); ctx.fill();
    } else if (type === 'danger') {
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.seal, 0.86); ctx.lineWidth = px(1.3);
      ctx.beginPath(); ctx.moveTo(50, 26); ctx.lineTo(74, 68); ctx.lineTo(26, 68); ctx.closePath(); ctx.stroke();
      ctx.lineWidth = px(1.2);
      ctx.beginPath(); ctx.moveTo(50, 43); ctx.lineTo(50, 56); ctx.stroke();
      ctx.beginPath(); ctx.arc(50, 61, 1.8, 0, Math.PI * 2);
      ctx.fillStyle = atlasRgba(ATLAS_THEME.seal, 0.86); ctx.fill();
    } else {
      ctx.beginPath(); ctx.arc(50, 50, 11, 0, Math.PI * 2);
      ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.52); ctx.lineWidth = px(1); ctx.stroke();
      ctx.beginPath(); ctx.arc(50, 50, 3.2, 0, Math.PI * 2);
      ctx.fillStyle = atlasRgba(ATLAS_THEME.ink, 0.62); ctx.fill();
    }
    ctx.restore();
  }

  function drawAtlasRegionLabel(ctx, box, text, fontPx, opt) {
    const style = opt || {};
    ctx.save();
    ctx.font = `${style.weight || 600} ${fontPx}px "Songti SC","SimSun",serif`;
    // 用实测宽度把区域名的几何中心放在区域底边中点，不依赖浏览器 textAlign 的字形余量。
    const textW = ctx.measureText(text).width;
    const textX = box.x + box.w / 2 - textW / 2;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    const y = box.y + box.h / 2;
    ctx.lineWidth = Math.max(3, fontPx * 0.12);
    ctx.strokeStyle = style.halo || 'rgba(243,236,221,0.88)';
    if (style.tracking) {
      // 疏排：逐字绘制，字距 = tracking × 字号。一级地区名当「背景大字」，淡墨不压内容。
      const chars = Array.from(text);
      const gap = fontPx * style.tracking;
      const widths = chars.map(ch => ctx.measureText(ch).width);
      const total = widths.reduce((s, w) => s + w, 0) + gap * (chars.length - 1);
      let x = box.x + box.w / 2 - total / 2;
      ctx.globalAlpha = style.alpha == null ? 1 : style.alpha;
      ctx.fillStyle = style.color || ATLAS_THEME.ink;
      chars.forEach((ch, i) => {
        ctx.strokeText(ch, x, y);
        ctx.fillText(ch, x, y);
        x += widths[i] + gap;
      });
      ctx.restore();
      return;
    }
    ctx.strokeText(text, textX, y);
    ctx.fillStyle = style.color || ATLAS_THEME.ink;
    ctx.fillText(text, textX, y);
    ctx.restore();
  }

  function drawAtlasNodeLabel(ctx, cand) {
    ctx.save();
    // 图标底缘 → 文字顶缘的短引线：文字始终在图标正下方，不会看成旁边点的标签
    if (cand.anchorY != null) {
      const below = cand.y > cand.anchorY;
      ctx.beginPath();
      ctx.moveTo(cand.x, cand.anchorY + (below ? 1 : -1));
      ctx.lineTo(cand.x, cand.y + (below ? -cand.h / 2 - 1 : cand.h / 2 + 1));
      ctx.strokeStyle = 'rgba(43,42,38,0.26)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }
    ctx.font = `${cand.rank === 1 ? '600 ' : ''}${cand.font}px -apple-system,"PingFang SC",sans-serif`;
    // 用实测文字宽度反推左边界，避免某些浏览器在 textAlign=center 下的字宽/字形偏差。
    // 文字盒中心 = 图标中心；引线也落在同一根中轴线上。
    const textW = ctx.measureText(cand.text).width;
    const textX = cand.x - textW / 2;
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.lineWidth = Math.max(3.2, cand.font * 0.22);
    ctx.strokeStyle = 'rgba(243,236,221,0.94)';
    ctx.strokeText(cand.text, textX, cand.y);
    ctx.fillStyle = cand.color || '#2B2A26';
    ctx.fillText(cand.text, textX, cand.y);
    ctx.restore();
  }

  function drawAtlasCompass(ctx, cx, cy, size, opacity) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(size / 100, size / 100);
    ctx.globalAlpha = opacity;
    ctx.strokeStyle = ATLAS_THEME.ink;
    ctx.fillStyle = ATLAS_THEME.ink;
    [[46, 0.36, 1.8], [40, 0.46, 1.2], [31, 0.34, 1]].forEach(([r, a, w]) => {
      ctx.beginPath(); ctx.arc(50, 50, r, 0, Math.PI * 2);
      ctx.globalAlpha = opacity * a; ctx.lineWidth = w; ctx.stroke();
    });
    ctx.globalAlpha = opacity;
    for (let i = 0; i < 24; i++) {
      const a = i * Math.PI / 12;
      const r1 = 18.5, r2 = 11;
      ctx.beginPath();
      ctx.moveTo(50 + Math.cos(a) * r1, 50 + Math.sin(a) * r1);
      ctx.lineTo(50 + Math.cos(a) * r2, 50 + Math.sin(a) * r2);
      ctx.globalAlpha = opacity * (i % 6 === 0 ? 0.55 : 0.32);
      ctx.lineWidth = 0.9;
      ctx.stroke();
    }
    ctx.globalAlpha = opacity;
    ctx.beginPath();
    ctx.moveTo(50, 50); ctx.lineTo(46.3, 26); ctx.lineTo(50, 18); ctx.lineTo(53.7, 26); ctx.closePath();
    ctx.fillStyle = atlasRgba(ATLAS_THEME.seal, 0.62); ctx.fill();
    ctx.beginPath();
    ctx.moveTo(50, 50); ctx.lineTo(46.3, 74); ctx.lineTo(50, 82); ctx.lineTo(53.7, 74); ctx.closePath();
    ctx.fillStyle = atlasRgba(ATLAS_THEME.ink, 0.48); ctx.fill();
    ctx.beginPath(); ctx.arc(50, 50, 2.6, 0, Math.PI * 2);
    ctx.fillStyle = atlasRgba(ATLAS_THEME.ink, 0.75); ctx.fill();
    ctx.restore();
  }

  function atlasTitleSpec() {
    const def = atlasDefaultTitle();
    const base = Object.assign({ x: 4.2, y: 8.8, size: 3.1, direction: 'vertical' }, ATLAS.title || {});
    const byLayer = (map2dLayer !== 'all' && ATLAS.titleByLayer) ? ATLAS.titleByLayer[map2dLayer] : null;
    const spec = Object.assign({}, base, byLayer || {});
    if (!spec.text) spec.text = def.text;
    return spec;
  }

  function atlasTitleBox(ctx, rect) {
    const spec = atlasTitleSpec();
    const fs = Math.max(11, Math.min((atlasNum(spec.size, 3.1) / 100) * rect.width, rect.height * 0.053));
    const text = spec.text || '山河舆图';
    const chars = Array.from(text);
    const vertical = spec.direction !== 'horizontal';
    const lineH = fs * 1.04;
    let w = fs * 1.65, h = chars.length * lineH + fs * 0.85;
    if (!vertical) {
      ctx.save();
      ctx.font = `600 ${fs}px "Songti SC","SimSun",serif`;
      w = ctx.measureText(text).width + fs * 1.7;
      h = fs * 1.65;
      ctx.restore();
    }
    let x = (atlasNum(spec.x, 4.2) / 100) * rect.width;
    let y = (atlasNum(spec.y, 8.8) / 100) * rect.height;
    // 左上角云纹的安全区：题签不压在纸底装饰上
    const cornerW = rect.width * 0.105, cornerH = rect.height * 0.18;
    if (x < cornerW && y < cornerH) y = cornerH + 4;
    return { x, y, w, h };
  }

  function drawAtlasCartouche(ctx, rect, spec) {
    const fs = Math.max(11, Math.min((atlasNum(spec.size, 3.1) / 100) * rect.width, rect.height * 0.053));
    const text = spec.text || '山河舆图';
    const chars = Array.from(text);
    const vertical = spec.direction !== 'horizontal';
    const lineH = fs * 1.04;
    let w = fs * 1.65, h = chars.length * lineH + fs * 0.85;
    if (!vertical) {
      ctx.save();
      ctx.font = `600 ${fs}px "Songti SC","SimSun",serif`;
      w = ctx.measureText(text).width + fs * 1.7;
      h = fs * 1.65;
      ctx.restore();
    }
    const x = (atlasNum(spec.x, 4.2) / 100) * rect.width;
    const y = (atlasNum(spec.y, 9) / 100) * rect.height;
    ctx.save();
    ctx.fillStyle = 'rgba(244,237,223,0.72)';
    ctx.shadowColor = 'rgba(90,70,40,0.12)';
    ctx.shadowBlur = 12;
    ctx.fillRect(x, y, w, h);
    ctx.shadowBlur = 0;
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.60);
    ctx.lineWidth = 1.6;
    ctx.strokeRect(x + 0.8, y + 0.8, w - 1.6, h - 1.6);
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.ink, 0.34);
    ctx.lineWidth = 1;
    ctx.strokeRect(x + 4.5, y + 4.5, w - 9, h - 9);
    ctx.strokeStyle = atlasRgba(ATLAS_THEME.accent, 0.55);
    ctx.lineWidth = 1;
    const c = Math.min(9, fs * 0.38);
    [[x + 7, y + 7, 1, 1], [x + w - 7, y + 7, -1, 1],
     [x + 7, y + h - 7, 1, -1], [x + w - 7, y + h - 7, -1, -1]].forEach(([px, py, dx, dy]) => {
      ctx.beginPath(); ctx.moveTo(px + dx * c, py); ctx.lineTo(px, py); ctx.lineTo(px, py + dy * c); ctx.stroke();
    });
    ctx.fillStyle = ATLAS_THEME.ink;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = `600 ${fs}px "Songti SC","SimSun",serif`;
    if (vertical) {
      chars.forEach((ch, i) => ctx.fillText(ch, x + w / 2, y + fs * 0.55 + i * lineH + fs * 0.42));
    } else {
      ctx.fillText(text, x + w / 2, y + h / 2 + 1);
    }
    ctx.restore();
    return {
      frame: { x, y, w, h },
      seal: {
        x: (atlasNum(spec.sealX, (x + w / 2) / rect.width * 100)),
        y: (atlasNum(spec.sealY, (y + h + fs * 0.72) / rect.height * 100)),
        size: atlasNum(spec.sealSize, 2.55),
        ch: spec.sealCh || chars[0] || '山',
        angle: atlasNum(spec.sealAngle, -0.035)
      }
    };
  }

  function drawAtlasSeal(ctx, rect, spec) {
    const size = Math.max(16, (atlasNum(spec.size, 2.5) / 100) * rect.width);
    const cx = (atlasNum(spec.x, 6) / 100) * rect.width;
    const cy = (atlasNum(spec.y, 28) / 100) * rect.height;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(atlasNum(spec.angle, 0));
    ctx.fillStyle = ATLAS_THEME.seal;
    ctx.globalAlpha = 0.92;
    ctx.fillRect(-size / 2, -size / 2, size, size);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = 'rgba(245,235,215,0.68)';
    ctx.lineWidth = 1.2;
    ctx.strokeRect(-size / 2 + size * 0.12, -size / 2 + size * 0.12, size * 0.76, size * 0.76);
    ctx.fillStyle = '#F5EBD7';
    ctx.font = `${Math.max(10, Math.round(size * 0.52))}px "SimSun",serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(Array.from(spec.ch || '山')[0], 0, 1);
    ctx.restore();
  }

  function drawAtlasDisclaimer(ctx, rect, spec) {
    const text = spec && spec.text ? spec.text : '示意舆图 · 方位与比例非精确';
    const y = (atlasNum(spec && spec.y, 95.5) / 100) * rect.height;
    const fs = Math.max(9, Math.min(12, rect.width / 120));
    ctx.save();
    ctx.font = `${fs}px -apple-system,"PingFang SC",sans-serif`;
    const textW = ctx.measureText(text).width;
    const left = rect.width * 0.5 - (textW + fs * 2.1) / 2;
    ctx.strokeStyle = 'rgba(166,106,69,0.50)';
    ctx.lineWidth = 1;
    ctx.strokeRect(left, y - fs * 0.9, fs * 1.45, fs * 1.6);
    ctx.strokeStyle = 'rgba(166,106,69,0.28)';
    ctx.strokeRect(left + 2.2, y - fs * 0.9 + 2.2, fs * 1.45 - 4.4, fs * 1.6 - 4.4);
    ctx.fillStyle = 'rgba(141,128,112,0.88)';
    ctx.textAlign = 'left';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, left + fs * 2.1, y);
    ctx.restore();
  }

  function atlasDefaultTitle() {
    const land = (mapModel.regions || []).find(r => r.shape === 'land' && r.name);
    const base = land ? land.name.replace(/(?:大陆|大洲|之洲)$/g, '') : '山河';
    return { text: `${base}舆图`, sealCh: Array.from(base)[0] || '山' };
  }

  // 罗盘默认落在左下方的留白里：四角是纸底云纹，压在角花上既看不清也互相打架
  function atlasCompassSpec() {
    return Object.assign({ x: 17, y: 81, size: 7.2, opacity: 0.72 }, ATLAS.compass || {});
  }

  function drawAtlasFixedUI(ctx, rect) {
    const titleSpec = atlasTitleSpec();
    const title = drawAtlasCartouche(ctx, rect, titleSpec);
    const sealSpec = Object.assign({}, title.seal, ATLAS.seal || {});
    if (map2dLayer !== 'all' && titleSpec.sealCh) sealSpec.ch = titleSpec.sealCh;
    drawAtlasSeal(ctx, rect, sealSpec);
    if (ATLAS.compass !== false) {
      const compass = atlasCompassSpec();
      drawAtlasCompass(ctx, (compass.x / 100) * rect.width, (compass.y / 100) * rect.height,
        (compass.size / 100) * rect.width, atlasNum(compass.opacity, 0.72));
    }
    drawAtlasDisclaimer(ctx, rect, ATLAS.disclaimer);
  }

  function drawMap2dLegend(ctx, rect, markerSize) {
    // 图例改由页脚文字承担；画布内不压地图，避免挡题签/罗盘
  }



/* Novel Atlas viewer · 地图场景合成
   职责：drawMap2d 的绘制顺序 / 标签避让 / 悬停提示 */
  function drawMap2d(ctx, rect) {
    const regions = mapModel.regions || [];
    const nodes = mapModel.nodes || [];
    const regionLayerIds = new Set(regions.map(r => r.layer).filter(Boolean));
    const nodesById = new Map(nodes.map(n => [n.id, n]));
    const zoomZ = mapView.fitKx ? (mapView.kx / mapView.fitKx) : 1;
    const markerSizes = {};
    const hideMarker = n => n.rank === 3 && zoomZ < 1.32;
    // 分层标注：缩放越远，留下的名字层级越高（L1 区域名 → 国/州 → 城镇 → 院落）。
    // 低于本层门槛的名字直接收起，不参与避让，也不会被挤到远处。
    // L3（城 / 岛 / 山）的门槛抬到 1.15×：100% 下十来个这样的名字挤在一起谁也读不出来；
    // rank1 的主要地点不受门槛限制，始终参与避让。
    const LABEL_ZOOM_FLOOR = { 1: 0, 2: 0.6, 3: 1.15, 4: 1.4 };

    // 1) 纸底 + 内框
    drawAtlasPaper(ctx, rect);

    // 地图内容统一裁到纸面内框，避免缩放时压到边框
    const framePad = Math.max(10, rect.width * 0.018);
    ctx.save();
    ctx.beginPath();
    ctx.rect(framePad, framePad, rect.width - framePad * 2, rect.height - framePad * 2);
    ctx.clip();

    // 2) 区域：L1 底形 + 海陆水洗；L2 在父级面内叠一层淡水洗表达包裹
    const l1Regions = regions.filter(r => (r.level || 1) === 1);
    const l2Regions = regions.filter(r => r.level === 2);
    l1Regions.filter(r => r.shape === 'land').forEach(r => { drawAtlasRegionBase(ctx, r, rect); drawAtlasLand(ctx, r, rect); });
    l1Regions.filter(r => r.shape === 'void').forEach(r => { drawAtlasRegionBase(ctx, r, rect); drawAtlasVoid(ctx, r, rect); });
    l1Regions.filter(r => r.shape === 'sea').forEach(r => { drawAtlasRegionBase(ctx, r, rect); drawAtlasSea(ctx, r, rect); });
    const regionById = new Map(regions.map(r => [r.id, r]));
    l2Regions.forEach(r => {
      const parent = r.parentId ? regionById.get(r.parentId) : null;
      drawAtlasSubRegion(ctx, r, rect, parent && parent.polygon);
    });

    // 3) 地形：山脊 / 河流 / 湖泊 / 岛链
    drawAtlasTerrain(ctx, rect);

    // 3.5) 势力面：叠在地理层上的政治色块，压在建筑、路线和文字之下
    drawAtlasPolitical(ctx, rect);

    // 4) 手绘 stamp：地形之外的建筑/植被/云水
    const stampResult = drawAtlasStamps(ctx, rect) || {};
    const stampBoxes = stampResult.boxes || [];

    // 5) 路线：数据点列 → Catmull-Rom 平滑，不用固定 PNG
    const routeLabels = drawAtlasRoutes(ctx, rect);

    // 6) 标签候选：区域 > rank1 > 航路 > rank2 > rank3
    const candidates = [];
    const safePad = framePad + 9;
    const onStage = (x, y, pad = 16) => x >= safePad - pad && x <= rect.width - safePad + pad && y >= safePad - pad && y <= rect.height - safePad + pad;
    const titleBox = atlasTitleBox(ctx, rect);
    const uiBoxes = [{ x: titleBox.x - 10, y: titleBox.y - 10, w: titleBox.w + 20, h: titleBox.h + 20 }];
    if (ATLAS.compass !== false) {
      const comp = atlasCompassSpec();
      const cs = (comp.size / 100) * rect.width;
      const cx = (comp.x / 100) * rect.width, cy = (comp.y / 100) * rect.height;
      uiBoxes.push({ x: cx - cs / 2 - 6, y: cy - cs / 2 - 6, w: cs + 12, h: cs + 12 });
    }
    const ds = ATLAS.disclaimer || {};
    const dsFs = Math.max(9, Math.min(12, rect.width / 120));
    // 免责小印由 drawAtlasDisclaimer 居中绘制；避让框要按同一算法算，否则标签会让开一个空位
    const dsText = ds.text || '示意舆图 · 方位与比例非精确';
    const dsY = (atlasNum(ds.y, 95.5) / 100) * rect.height;
    const dsW = dsText.length * dsFs * 1.02 + dsFs * 2.1;
    const dsX = rect.width * 0.5 - dsW / 2;
    uiBoxes.push({ x: dsX - 4, y: dsY - dsFs * 1.1, w: dsW + 8, h: dsFs * 2.2 });
    regions.forEach(r => {
      if (!r.name) return;
      const lv = r.level || 1;
      const tint = atlasRegionTint(r);
      // 缩小后收起子区域名，只留一级地区；门槛与节点名共用同一套层级阶梯
      if (zoomZ < (LABEL_ZOOM_FLOOR[Math.min(4, lv)] || 0)) return;
      const poly = (r.polygon || []).map(atlasWorldScreen);
      if (poly.length < 3) return;
      // 一级地区名必须使用地区实体的原名：不从 layer 名称派生、不补「大陆」、不截括号。
      const regionPlace = r.layer ? nodesById.get(r.layer) : null;
      const text = String((regionPlace && regionPlace.name) || r.name || '').trim();
      if (!text) return;
      // 一级地区名：疏排大字（字距 0.5 字）；二三级区域名略放大，与地点名拉开一档
      const font = lv === 1
        ? Math.max(20, Math.min(36, rect.width * 0.027)) * mapLabelScale()
        : Math.max(12, Math.min(17, rect.width * 0.0135)) * mapLabelScale();
      const tracking = lv === 1 ? 0.5 : 0;
      const h = font * 1.3;
      ctx.save();
      ctx.font = `500 ${font}px "Songti SC","SimSun",serif`;
      // 避让框按疏排后的实际宽度算
      const tw = ctx.measureText(text).width + 12 + tracking * font * Math.max(0, Array.from(text).length - 1);
      ctx.restore();
      const fitsStage = (x, y) => x - tw / 2 >= safePad && x + tw / 2 <= rect.width - safePad &&
        y - h / 2 >= safePad && y + h / 2 <= rect.height - safePad;
      // 区域名只定一个固定锚点：一级地区有 label_at 就用它，其余一律取面的视觉中心。
      // 不设备用位、不做逐帧避让——缩放或周围标签变化都不会让名字跳位置；
      // 固定位与别的文字/标记冲突时宁可隐藏，也不换地方。
      const center = (lv === 1 && r.label_at) ? null : atlas2dRegionLabelPoint(r.polygon);
      const anchor = (lv === 1 && r.label_at)
        ? atlasWorldScreen(r.label_at)
        : (center ? atlasWorldScreen(center) : null);
      if (!anchor || !fitsStage(anchor.x, anchor.y)) return;
      candidates.push({
        kind: 'region', text, tint, x: anchor.x, y: anchor.y, level: lv,
        w: tw, h, priority: 0, font, seq: 0, group: r.id, fixed: true
      });
    });

    nodes.forEach(n => {
      if (n.label === false || regionLayerIds.has(n.id)) return;
      const lvl = n.ref ? placeLevel(n.ref) : 4;
      // 分层标注：缩小后先收起低级别名字，只留区域名和主要地点
      if (n.rank !== 1 && zoomZ < (LABEL_ZOOM_FLOOR[Math.min(4, lvl)] || 0)) return;
      if (n.rank === 3 && zoomZ < 1.3) return;
      const s = atlasNodeScreen(n);
      const type = atlasMarkerTypeOf(n);
      const size = type === 'none' ? 10 * mapZoomScale() : atlasMarkerSizeOnScreen(n.rank || 2, rect);
      markerSizes[n.id] = size;
      if (!onStage(s.x, s.y, size)) return;
      const font = (n.rank === 1 ? Math.max(14.5, Math.min(17.5, rect.width / 68)) : Math.max(13, Math.min(15, rect.width / 80))) * mapLabelScale();
      ctx.save();
      ctx.font = `${n.rank === 1 ? '600 ' : ''}${font}px -apple-system,"PingFang SC",sans-serif`;
      const tw = ctx.measureText(n.name).width;
      ctx.restore();
      // 名字固定贴在建筑/标记底边下方，水平对齐中轴线。
      // 不提供上方等备用位：位置只由地物自身决定，缩放或避让都不会让名字换位；
      // 固定位被别的文字/标记占住时宁可隐藏。
      const sb = n._stampBox;
      const bottom = sb ? sb.y + sb.h : s.y + size / 2;
      const cx = sb ? sb.x + sb.w / 2 : s.x;
      const hh = font * 1.35, tw2 = tw + 10;
      const ly = bottom - 1 + font * 0.55;
      if (ly - hh / 2 >= framePad + 2 && ly + hh / 2 <= rect.height - framePad - 2 &&
          cx - tw2 / 2 >= framePad + 2 && cx + tw2 / 2 <= rect.width - framePad - 2) {
        candidates.push({
          kind: 'node', id: n.id, text: n.name, x: cx, y: ly,
          anchorY: bottom, w: tw2, h: hh, font, rank: n.rank, level: lvl, seq: 0,
          group: 'n_' + n.id,
          priority: n.rank === 1 ? 1 : (lvl >= 4 || n.rank === 3 ? 4 : 2)
        });
      }
    });
    routeLabels.forEach(l => { if (onStage(l.x, l.y, 12)) candidates.push(l); });

    // 标记 icon 的保留框：文字不得压住别的标记；rank3 在远景不占位；
    // 区域层节点不再画小点，不占标签位置。
    // 配了建筑素材的节点已由素材框占位，不再按放大的图标半径重复占位，
    // 否则缩放后图标框会把周围文字全部挤掉。
    const reserved = nodes.filter(n => !(n._hasStamp && n._stampBox) && !hideMarker(n) &&
      !regionLayerIds.has(n.id) && atlasMarkerTypeOf(n) !== 'none').map(n => {
      const s = atlasNodeScreen(n);
      const size = markerSizes[n.id] || atlasMarkerSizeOnScreen(n.rank || 2, rect);
      return { id: n.id, box: { x: s.x - size / 2 - 2, y: s.y - size / 2 - 2, w: size + 4, h: size + 4 } };
    });
    // 势力名是直接画在地图上的，不参与候选排序；把它的文字框并进障碍，
    // 让地点/区域标签避开它，避免两类文字互相压住。
    const politicalBoxes = (mapModel.political || []).filter(t => t.label_at && t.name).map(t => {
      const p = atlasWorldScreen(t.label_at);
      const fs = Math.max(11, Math.min(14, rect.width / 90));
      ctx.save();
      ctx.font = `600 ${fs}px "Songti SC","SimSun",serif`;
      const tw = ctx.measureText(t.name).width;
      ctx.restore();
      return { id: 'political_' + t.id, box: {
        x: p.x - tw / 2 - 4, y: p.y - fs * 0.82, w: tw + 8, h: fs * 1.64
      } };
    });
    const obstacles = reserved.concat(
      stampBoxes.map(sb => ({ id: sb.id || null, box: sb.box })),
      politicalBoxes
    );
    const boxHit = (a, b) => !(a.x + a.w < b.x || a.x > b.x + b.w || a.y + a.h < b.y || a.y > b.y + b.h);

    candidates.sort((a, b) => a.priority - b.priority || (a.seq || 0) - (b.seq || 0) || (a.y - b.y));
    const kept = [], dropped = [], keptGroups = new Set();
    candidates.forEach(c => {
      const box = { x: c.x - c.w / 2, y: c.y - c.h / 2, w: c.w, h: c.h };
      // 固定锚点的区域名只和同层文字、势力名比一次：不因建筑/标记/缩放换位置。
      // L1 是背景水印，不参与跨层避让；L2 之间确实叠住时按先后隐藏。
      if (c.fixed) {
        const hitPolitical = politicalBoxes.some(o => boxHit(box, o.box));
        if (hitPolitical || kept.some(k => k.level === c.level && boxHit(box, k.box))) {
          dropped.push(c); return;
        }
        kept.push(Object.assign({}, c, { box }));
        if (c.group) keptGroups.add(c.group);
        return;
      }
      // 同一地物/区域只落一个候选位，后面的位只是备份
      if (c.group && keptGroups.has(c.group)) { dropped.push(c); return; }
      const hitLabel = kept.some(k => boxHit(box, k.box));
      // 只放过「自己的标记」，绝不能因为双方都没有 id 就连建筑框也一起放过
      const hitMarker = obstacles.some(o => !(c.id && o.id === c.id) && boxHit(box, o.box));
      const hitUI = uiBoxes.some(u => boxHit(box, u));
      if (hitLabel || hitMarker || hitUI) { dropped.push(c); return; }
      kept.push(Object.assign({}, c, { box }));
      if (c.group) keptGroups.add(c.group);
    });

    // 7) 区域名
    kept.filter(c => c.kind === 'region').forEach(c => drawAtlasRegionLabel(
      ctx, c.box, c.text, c.font, c.level === 1
        // 一级地区名：淡墨疏排的背景大字，不与地点名抢注意力
        ? { weight: 500, tracking: 0.5, alpha: 0.62, halo: 'rgba(243,236,221,0.55)', color: ATLAS_THEME.ink }
        // 二三级区域名与区界同色（加深一档保证可读）
        : { weight: 500, color: c.tint ? atlasShade(c.tint, 0.72) : '#5B5145' }));

    // 8) 标记：区域层节点已由区域面承载，不再单独画小点
    nodes.forEach(n => {
      if (n.unknown || hideMarker(n) || regionLayerIds.has(n.id)) {
        n._markerR = 0; n._hidden = true; return;
      }
      const type = atlasMarkerTypeOf(n);
      n._hidden = type === 'none';
      if (type === 'none') { n._markerR = 0; return; }
      // 已配建筑素材的节点：圆点默认收起，指到素材上才显示在素材正中
      const stamped = n._hasStamp && n._stampBox;
      if (stamped && n !== mapHoverNode && n.id !== mapEditSelected) { n._markerR = 0; return; }
      const s = stamped
        ? { x: n._stampBox.x + n._stampBox.w / 2, y: n._stampBox.y + n._stampBox.h / 2 }
        : atlasNodeScreen(n);
      const size = markerSizes[n.id] || atlasMarkerSizeOnScreen(n.rank || 2, rect);
      if (!onStage(s.x, s.y, size)) { n._markerR = 0; n._hidden = true; return; }
      drawAtlasMarker(ctx, type, s.x, s.y, size, n === mapHoverNode || n.id === mapEditSelected);
      n._markerR = Math.max(12, size);
    });

    // 9) 节点名 / 航路名
    kept.filter(c => c.kind === 'node').forEach(c => {
      c.color = c.rank === 1 ? '#2B2A26' : (c.level >= 4 ? '#6B6154' : '#4A4234');
      drawAtlasNodeLabel(ctx, c);
    });
    kept.filter(c => c.kind === 'route').forEach(c => {
      ctx.save();
      ctx.font = `${c.font}px -apple-system,"PingFang SC",sans-serif`;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineWidth = Math.max(2, c.font * 0.18);
      ctx.strokeStyle = 'rgba(243,236,221,0.92)';
      ctx.strokeText(c.text, c.x, c.y);
      ctx.fillStyle = c.color;
      ctx.fillText(c.text, c.x, c.y);
      ctx.restore();
    });

    ctx.restore();

    // 10) 固定 UI：题签、印章、罗盘、免责小印
    drawAtlasFixedUI(ctx, rect);

    // 11) 统计与调试
    let overlapPairs = 0;
    for (let i = 0; i < kept.length; i++) for (let j = i + 1; j < kept.length; j++) {
      if (boxHit(kept[i].box, kept[j].box)) overlapPairs++;
    }
    let sx0 = 1e9, sy0 = 1e9, sx1 = -1e9, sy1 = -1e9;
    kept.forEach(b => {
      sx0 = Math.min(sx0, b.box.x); sy0 = Math.min(sy0, b.box.y);
      sx1 = Math.max(sx1, b.box.x + b.box.w); sy1 = Math.max(sy1, b.box.y + b.box.h);
    });
    const useW = rect.width > 0 && sx1 > -1e8 ? +((sx1 - sx0) / rect.width).toFixed(3) : 0;
    const useH = rect.height > 0 && sy1 > -1e8 ? +((sy1 - sy0) / rect.height).toFixed(3) : 0;
    const comp = atlasCompassSpec();
    const compR = comp.size / 100 * rect.width / 2;
    let compassGap = 1e9;
    nodes.forEach(n => {
      const s = atlasNodeScreen(n);
      const size = markerSizes[n.id] || (atlasMarkerTypeOf(n) === 'none' ? 10 * mapZoomScale() : atlasMarkerSizeOnScreen(n.rank || 2, rect));
      const d = Math.hypot(s.x - comp.x / 100 * rect.width, s.y - comp.y / 100 * rect.height);
      compassGap = Math.min(compassGap, d - compR - size / 2);
    });
    mapModel._stats = {
      overlapPairs,
      textTotal: candidates.length,
      textKept: kept.length,
      textDropped: dropped.length,
      keptLabels: kept.length,
      droppedLabels: dropped.length,
      iconSizes: { marker: markerSizes[nodes[0] && nodes[0].id] || 24, rank1: atlasMarkerSizeOnScreen(1, rect), rank2: atlasMarkerSizeOnScreen(2, rect), rank3: atlasMarkerSizeOnScreen(3, rect) },
      inlineImages: 23,
      atlasRasterCount: 21,
      vectorComponents: 9,
      baseLayout: 'atlas-cover',
      regionVisible: kept.filter(b => b.kind === 'region').length,
      compassBadgeMinGapPx: Math.round(compassGap),
      nodeCount: nodes.length,
      zoomZ: +zoomZ.toFixed(2),
      fitKx: +(mapView.fitKx || 0).toFixed(2),
      kx: +(mapView.kx || 0).toFixed(2),
      screenUse: { w: useW, h: useH },
      canvas: { w: Math.round(rect.width), h: Math.round(rect.height) }
    };
    let statsEl = document.getElementById('mapStats');
    if (!statsEl) {
      statsEl = document.createElement('div');
      statsEl.id = 'mapStats'; statsEl.hidden = true;
      document.body.appendChild(statsEl);
    }
    statsEl.textContent = JSON.stringify(mapModel._stats);

    // 12) 悬停提示
    if (mapHoverEdge) {
      const r = mapHoverEdge.ref;
      const ch = (r.evidence && r.evidence.ch) || r.first_ch || '—';
      drawMapTooltip(ctx, `${SPATIAL_KIND_CN[r.kind] || r.kind} · ${r.value || ''} · 第 ${ch} 章`);
    } else if (mapHoverNode) {
      const n = mapHoverNode;
      const badge = n.evidence ? '有原文方位证据' : '近似摆放';
      drawMapTooltip(ctx, `${n.name} · ${badge}`);
    }
  }


/* Novel Atlas viewer · 地图交互与编排器
   职责：命中 / 图层 / 时间切片 / 编排面板 / 缩放拖拽 */

  function drawMapTooltip(ctx, text) {
    const stage = document.getElementById('mapStage');
    if (!stage) return;
    ctx.font = '11px -apple-system, "PingFang SC", sans-serif';
    const tw = ctx.measureText(text).width;
    const bw = tw + 20, bh = 24;
    let left = mapPointer.x + 13, top = mapPointer.y - 32;
    if (left + bw > stage.clientWidth - 6) left = mapPointer.x - bw - 13;
    if (top < 6) top = mapPointer.y + 14;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(left, top, bw, bh, 5);
    else ctx.rect(left, top, bw, bh);
    ctx.fillStyle = 'rgba(255,255,255,0.97)';
    ctx.fill();
    ctx.strokeStyle = '#E3DFD5';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#2B2A26';
    ctx.textAlign = 'left';
    ctx.fillText(text, left + 10, top + 16);
  }

  function mapPickNode(px, py) {
    if (mapModel.map2d) {
      let best = null, bd = 1e9;
      mapModel.nodes.forEach(n => {
        if (n.unknown || n._hidden || atlasMarkerTypeOf(n) === 'none') return;
        // 已配素材的节点按素材矩形命中，圆点只是悬停时才出现的高亮
        const box = n._stampBox;
        if (box) {
          const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
          const inside = px >= box.x && px <= box.x + box.w && py >= box.y && py <= box.y + box.h;
          const d = Math.hypot(px - cx, py - cy);
          if (inside && d < bd) { bd = d; best = n; }
          return;
        }
        const s = atlasNodeScreen(n);
        const rad = Math.max(12, n._markerR || 12);
        const d = Math.hypot(px - s.x, py - s.y);
        if (d < rad && d < bd) { bd = d; best = n; }
      });
      return best;
    }
    const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
    const p = { x: (px - mapView.x) / kx, y: (py - mapView.y) / ky };
    let best = null, bd = Infinity;
    mapModel.nodes.forEach(n => {
      if (n.unknown) return;
      const d = Math.hypot(n.x - p.x, n.y - p.y);
      if (d < n.r + 5 && d < bd) { bd = d; best = n; }
    });
    return best;
  }
  function pointInPoly(pt, poly) {
    let inside = false;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
      if (((yi > pt.y) !== (yj > pt.y)) &&
          (pt.x < (xj - xi) * (pt.y - yi) / (yj - yi) + xi)) inside = !inside;
    }
    return inside;
  }
  function mapPoliticalAt(px, py) {
    if (!mapPoliticalOn || !mapModel || !mapModel.map2d) return null;
    const list = mapModel.political || [];
    if (!list.length) return null;
    const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
    const p = { x: (px - mapView.x) / kx, y: (py - mapView.y) / ky };
    for (let i = list.length - 1; i >= 0; i--) {
      if (pointInPoly(p, list[i].polygon)) return list[i];
    }
    return null;
  }
  function mapPickEdge(px, py) {
    let best = null, bd = 6;
    mapModel.edges.forEach(e => {
      const a = mapModel.nodes.find(n => n.id === e.s);
      const b = mapModel.nodes.find(n => n.id === e.t);
      if (!a || !b) return;
      const sa = mToScreen(a), sb = mToScreen(b);
      const vx = sb.x - sa.x, vy = sb.y - sa.y;
      const len2 = vx * vx + vy * vy || 1;
      const t = Math.max(0, Math.min(1, ((px - sa.x) * vx + (py - sa.y) * vy) / len2));
      const qx = sa.x + vx * t, qy = sa.y + vy * t;
      const d = Math.hypot(px - qx, py - qy);
      if (d < bd) { bd = d; best = e; }
    });
    return best;
  }

  /* ---------- 点位详情（复用右侧面板，补父级路径/子地点/空间关系） ---------- */
  function openMapPlace(id) {
    const p = placeById.get(id);
    if (!p) return;
    const path = placePath(p);
    const kids = placeChildren.get(id) || [];
    const rels = SPATIAL.filter(r => r.s === id || r.t === id);
    let coordNote = '', badgeNote = '', sourceNote = '层级拓扑，无坐标';
    if (mapMode === 'm2' && mapModel && !mapModel.fallback) {
      const n = mapModel.nodes.find(x => x.id === id);
      if (n) coordNote = n.unknown ? '方位未知（无方向/距离证据）'
        : `示意坐标（非真实经纬度）：(${n.x.toFixed(1)}, ${n.y.toFixed(1)})`;
      sourceNote = '约束求解示意坐标（非真实经纬度）';
    } else if (mapMode === 'map2d' && mapModel && !mapModel.fallback) {
      const n = mapModel.nodes.find(x => x.id === id);
      badgeNote = n ? (n.evidence ? ' · 有原文方位证据' : ' · 近似摆放') : '';
      sourceNote = '示意布局（非经纬度，叙事导航用近似摆放）';
    }

    panelBody.replaceChildren(cloneTpl('tpl-panel-map-place'));
    panelBody.querySelector('.ent-name-text').textContent = p.name;
    panelBody.querySelector('.ent-meta').textContent =
      `地点 · 第 ${p.first_ch || '—'} 章首现${coordNote ? ` · ${coordNote}` : ''}${badgeNote}`;
    panelBody.querySelector('.map-path-levels').textContent = `${path.length} 级层级`;
    panelBody.querySelector('.map-kids-count').textContent = `${kids.length} 个下级地点`;
    panelBody.querySelector('.map-source').textContent = sourceNote;
    const descEl = panelBody.querySelector('.ent-desc');
    descEl.textContent = p.desc || '暂无档案描述。';
    const descBadge = textSafetyBadge(p);
    if (descBadge) descEl.append(descBadge);

    const pathHost = panelBody.querySelector('.map-path');
    if (path.length) {
      path.forEach((x, i) => {
        if (i) pathHost.append(document.createTextNode(' › '));
        const b = tplEl('tpl-map-path-btn');
        b.dataset.mapGoto = x.id;
        b.querySelector('span').textContent = x.name;
        pathHost.append(b);
      });
    } else pathHost.textContent = '—';

    const kidsHost = panelBody.querySelector('.map-kids');
    if (kids.length) {
      kids.forEach(k => {
        const b = tplEl('tpl-map-child-chip');
        b.dataset.mapGoto = k.id;
        b.querySelector('.geo-chip-name').textContent = k.name;
        const ch = b.querySelector('.geo-chip-ch');
        ch.textContent = `第${k.first_ch || '—'}章`;
        ch.style.color = '#9A9488';
        kidsHost.append(b);
      });
    } else {
      const empty = tplEl('tpl-geo-empty-span');
      empty.textContent = '无下级地点记录';
      kidsHost.append(empty);
    }

    panelBody.querySelector('.map-rel-title').textContent = `相关空间关系 · ${rels.length}`;
    const relHost = panelBody.querySelector('.map-rels');
    if (rels.length) {
      rels.forEach(r => {
        const otherId = r.s === id ? r.t : r.s;
        const other = placeById.get(otherId);
        const ch = (r.evidence && r.evidence.ch) || r.first_ch || '—';
        const quote = (r.evidence && r.evidence.quote) || '';
        const frag = cloneTpl('tpl-map-rel-item');
        const item = frag.querySelector('.rel-item');
        item.dataset.mapGoto = otherId;
        item.querySelector('.rel-dot').style.background = CONF_COLOR[r.confidence] || '#9A9488';
        item.querySelector('.rel-name').textContent = other ? other.name : otherId;
        item.querySelector('.rel-label').textContent =
          `${SPATIAL_KIND_CN[r.kind] || r.kind} · ${r.value || ''} · ${CONF_CN[r.confidence] || r.confidence}`;
        frag.querySelector('.geo-ev-body').textContent =
          `第 ${ch} 章 · ${quote || '（无原文摘录）'}`;
        relHost.append(frag);
      });
    } else {
      const empty = tplEl('tpl-geo-ev-empty');
      empty.textContent = '没有记录在案的空间关系。';
      relHost.append(empty);
    }
    panel.classList.add('open');
    animatePanelBody();
    panelBody.querySelectorAll('[data-map-goto]').forEach(el => {
      el.addEventListener('click', () => {
        const t = el.getAttribute('data-map-goto');
        if (placeById.has(t)) openMapPlace(t);
        else if (byId.has(t)) select(t, { center: true });
      });
    });
  }

  /* ---------- 渲染 ---------- */
  function map2dLayerOptions() {
    if (!MAP_LAYOUT) return [];
    const layers = []; const seen = new Set();
    const push = id => { if (id && !seen.has(id)) { seen.add(id); layers.push(id); } };
    // 先按区域声明顺序，再补节点里出现但区域没列的 layer；不写死任何书的 place id
    (MAP_LAYOUT.regions || []).forEach(r => push(r.layer));
    (MAP_LAYOUT.nodes || []).forEach(n => push(n.layer));
    return layers;
  }
  function fillMapLayerOptions(sel) {
    const levels = { all: (D._mapLevels || {}).global };
    ((D._mapLevels || {}).layers || []).forEach(l => { levels[l.id] = l.level; });
    sel.replaceChildren();
    if (mapMode === 'map2d') {
      const avail = new Set(map2dLayerOptions());
      const eff = (map2dLayer === 'all' || avail.has(map2dLayer)) ? map2dLayer : 'all';
      const opts = map2dLayerOptions().map(id => [id, (placeById.get(id) || {}).name || id]);
      opts.push(['all', '全部']);
      opts.forEach(([v, n]) => {
        const o = tplEl('tpl-map-option');
        o.value = v;
        o.textContent = n + (levels[v] ? ` · ${levels[v]}` : '');
        o.selected = v === eff;
        sel.append(o);
      });
      return;
    }
    mapLayerList().forEach(l => {
      const o = tplEl('tpl-map-option');
      o.value = l.id;
      o.textContent = `${l.name}（${l.count}）${l.id !== 'all' && levels[l.id] ? ` · ${levels[l.id]}` : ''}`;
      o.selected = l.id === resolvedMapLayer();
      sel.append(o);
    });
  }
  function fillMapSlice(host) {
    const slices = mapTimeSlices();
    host.replaceChildren();
    if (!slices.length) return;
    const frag = cloneTpl('tpl-map-slice');
    const sel = frag.querySelector('select');
    const eff = (mapSlice === 'all' || slices.some(s => String(s.ch) === mapSlice)) ? mapSlice : 'all';
    sel.querySelector('option').selected = eff === 'all';
    slices.forEach(s => {
      const o = tplEl('tpl-map-option');
      o.value = String(s.ch);
      o.textContent = `第 ${s.ch} 章 · ${s.label || '切片'}`;
      o.selected = eff === String(s.ch);
      sel.append(o);
    });
    host.append(frag);
  }
  function syncMapInspector() {
    const host = document.getElementById('mapInspector');
    if (!host) return;
    if (!mapEditMode || mapMode !== 'map2d' || !MAP_LAYOUT) { host.hidden = true; return; }
    host.hidden = false;
    const place = mapEditSelected ? placeById.get(mapEditSelected) : null;
    const src = mapEditSelected
      ? ((MAP_LAYOUT && MAP_LAYOUT.nodes) || []).find(n => n.place === mapEditSelected)
      : null;
    host.querySelector('.mi-head b').textContent = place ? place.name : '未选中节点';
    const layerSel = document.getElementById('miLayer');
    layerSel.disabled = !place;
    layerSel.replaceChildren();
    const none = tplEl('tpl-map-option');
    none.value = '';
    none.textContent = '（无）';
    none.selected = !src || !src.layer;
    layerSel.append(none);
    map2dLayerOptions().forEach(id => {
      const o = tplEl('tpl-map-option');
      const p = placeById.get(id);
      o.value = id;
      o.textContent = p ? p.name : id;
      o.selected = !!(src && src.layer === id);
      layerSel.append(o);
    });
    const stampSel = document.getElementById('miStamp');
    stampSel.disabled = !place;
    stampSel.replaceChildren();
    ATLAS_STAMPS.forEach(a => {
      const o = tplEl('tpl-map-option');
      o.value = a.id;
      o.textContent = `${a.id} · ${a.type}`;
      stampSel.append(o);
    });
    document.getElementById('miAttach').disabled = !place;
    document.getElementById('miRemoveStamp').disabled = !place;
  }

  function setMapDirty(v) {
    mapDirty = v;
    const save = document.getElementById('mapEditSave');
    if (save) save.disabled = !v || mapMode !== 'map2d';
  }

  function refreshMapInspector() {
    syncMapInspector();
  }

  function bindMapInspector() {
    const layerSel = document.getElementById('miLayer');
    if (!layerSel) return;
    layerSel.addEventListener('change', () => {
      const src = ((MAP_LAYOUT || {}).nodes || []).find(n => n.place === mapEditSelected);
      if (!src) return;
      src.layer = layerSel.value || null;
      setMapDirty(true);
      mapModel = computeMapModel();
      drawMap();
    });
    const attach = document.getElementById('miAttach');
    if (attach) attach.addEventListener('click', () => {
      const assetId = document.getElementById('miStamp').value;
      const asset = ATLAS_STAMP_BY_ID[assetId];
      if (!asset || !MAP_LAYOUT || !mapEditSelected) return;
      const src = (MAP_LAYOUT.nodes || []).find(n => n.place === mapEditSelected);
      if (src) delete src.stamp;          // 显式指定后不再走自动兜底
      if (!MAP_LAYOUT.atlas) MAP_LAYOUT.atlas = ATLAS;
      if (!ATLAS.stamps) ATLAS.stamps = [];
      const defaults = { terrain: 14, water: 10, architecture: 8, vegetation: 6 };
      ATLAS.stamps.push({
        asset: assetId, attach: mapEditSelected, w: defaults[asset.type] || 8,
        markerOffset: asset.type === 'architecture' ? 2.2 : undefined
      });
      setMapDirty(true);
      drawMap();
    });
    const remove = document.getElementById('miRemoveStamp');
    if (remove) remove.addEventListener('click', () => {
      if (!mapEditSelected) return;
      const keep = (ATLAS.stamps || []).filter(s => s.attach !== mapEditSelected);
      ATLAS.stamps = keep;
      if (MAP_LAYOUT.atlas) MAP_LAYOUT.atlas.stamps = keep;
      // 只删显式条目会回落到自动素材，所以显式关掉这个点的兜底
      const src = (MAP_LAYOUT.nodes || []).find(n => n.place === mapEditSelected);
      if (src) src.stamp = false;
      setMapDirty(true);
      drawMap();
    });
  }

  function renderMap() {
    const wrap = views.map;
    if (!wrap) return;
    if (mapEditMode && !mapEditSelected && MAP_LAYOUT) {
      const first = (MAP_LAYOUT.nodes || []).find(n => placeById.has(n.place));
      mapEditSelected = first ? first.place : null;
    }
    wrap.replaceChildren(cloneTpl('tpl-map-page'));
    wrap.querySelectorAll('[data-map-mode]').forEach(b => {
      b.classList.toggle('on', b.dataset.mapMode === mapMode);
    });
    fillMapLayerOptions(document.getElementById('mapLayerSel'));
    fillMapSlice(wrap.querySelector('.map-slice'));
    const toggleBtn = document.getElementById('mapEditToggle');
    if (mapEditMode) toggleBtn.classList.add('on');
    toggleBtn.disabled = !(mapMode === 'map2d' && MAP_LAYOUT);
    document.getElementById('mapEditSave').disabled = !(mapDirty && mapMode === 'map2d');
    syncMapInspector();

    wrap.querySelectorAll('[data-map-mode]').forEach(b => b.addEventListener('click', () => {
      mapMode = b.dataset.mapMode;
      if (mapMode !== 'map2d') mapEditMode = false;
      renderMap();
    }));
    const sel = document.getElementById('mapLayerSel');
    sel.addEventListener('change', () => {
      if (mapMode === 'map2d') map2dLayer = sel.value; else mapLayer = sel.value;
      renderMap();
    });
    const sliceSel = document.getElementById('mapSliceSel');
    if (sliceSel) sliceSel.addEventListener('change', () => {
      mapSlice = sliceSel.value;
      renderMap();
    });
    const editToggle = document.getElementById('mapEditToggle');
    if (editToggle) editToggle.addEventListener('click', () => {
      mapEditMode = !mapEditMode;
      if (!mapEditMode) mapEditSelected = null;
      renderMap();
    });
    const editSave = document.getElementById('mapEditSave');
    if (editSave) editSave.addEventListener('click', () => {
      const layout = (D.map_layout || {});
      const payload = {
        schema: 'novel-atlas/map-layout',
        title: D.meta.title,
        exported_at: new Date().toISOString(),
        note: '节点坐标为示意布局；可用 atlas_map.py 导入或人工合并进 data.json 的 map_layout',
        map_layout: {
          nodes: layout.nodes || [],
          regions: layout.regions || [],
          routes: layout.routes || [],
          terrain: layout.terrain || {},
          atlas: layout.atlas || {},
          time_slices: layout.time_slices || []
        }
      };
      const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${(D.meta.title || 'atlas').replace(/[\\/:*?"<>|]/g, '_')}-map-layout.json`;
      a.click();
      URL.revokeObjectURL(a.href);
      mapDirty = false;
      renderMap();
    });
    const editReset = document.getElementById('mapEditReset');
    if (editReset) editReset.addEventListener('click', () => {
      if (mapDirty && !confirm('放弃本轮拖动并重新载入？')) return;
      location.reload();
    });
    bindMapInspector();
    document.querySelectorAll('[data-zoom]').forEach(b => b.addEventListener('click', () => {
      const act = b.dataset.zoom;
      if (act === 'in') zoomBy(1.25);
      else if (act === 'out') zoomBy(0.8);
      else if (act === 'reset') { mapFit(); drawMap(); }
      else {
        if (mapModel && mapModel.map2d) {
          mapView.kx = mapView.fitKx || mapView.kx;
          mapView.ky = mapView.fitKy || mapView.ky;
          mapView.k = Math.min(mapView.kx, mapView.ky);
          mapView.x = 0; mapView.y = 0;
        } else { mapView.k = 1; mapFit(); }
        drawMap();
      }
    }));

    document.querySelectorAll('[data-map-export]').forEach(b => b.addEventListener('click', () => {
      const c = document.getElementById('mapCanvas');
      if (!c) return;
      const title = (D.meta.title || 'atlas').replace(/[\\/:*?"<>|]/g, '_');
      if (b.dataset.mapExport === 'png') {
        const a = document.createElement('a');
        a.href = c.toDataURL('image/png');
        a.download = `${title}-${mapMode}.png`;
        a.click();
        return;
      }
      const png = c.toDataURL('image/png');
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${c.width}" height="${c.height}" viewBox="0 0 ${c.width} ${c.height}"><image href="${png}" width="${c.width}" height="${c.height}"/></svg>`;
      const blob = new Blob([svg], { type: 'image/svg+xml' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `${title}-${mapMode}.svg`;
      a.click();
      URL.revokeObjectURL(a.href);
    }));

    mapModel = computeMapModel();
    if (mapMode === 'map2d' && map2dLayer !== 'all' && !map2dLayerOptions().includes(map2dLayer)) {
      map2dLayer = 'all';
      mapModel = computeMapModel();
    }
    if (mapMode === 'map2d' && mapSlice !== 'all' && !mapTimeSlices().some(s => String(s.ch) === mapSlice)) {
      mapSlice = 'all';
      mapModel = computeMapModel();
    }
    mapHoverNode = null; mapHoverEdge = null;

    const note = document.getElementById('mapNote');
    const fallback = document.getElementById('mapFallback');
    const legend = document.getElementById('mapLegend');
    const tray = document.getElementById('mapTray');
    const trayHead = document.getElementById('mapTrayHead');
    const trayBody = document.getElementById('mapTrayBody');
    const footer = document.getElementById('mapFooter');

    if (mapModel.fallback) {
      const is2d = mapMode === 'map2d';
      note.textContent = is2d
        ? `地图 ${((D._mapLevels || {}).global || 'M1')} · 示意布局，不是精确经纬度；节点位置用于叙事导航`
        : `地图 ${((D._mapLevels || {}).global || 'M1')} · 层级/拓扑关系图 · 节点位置仅用于避让`;
      fallback.hidden = false;
      fallback.replaceChildren();
      const card = tplEl('tpl-map-fallback');
      card.querySelector('.fb-title').textContent = is2d ? '未提供示意布局' : '证据不足，已回退';
      card.querySelector('.fb-body').textContent = mapModel.fallback.reason;
      fallback.append(card);
      card.querySelector('#mapFallbackBtn').addEventListener('click', () => { mapMode = 'topo'; renderMap(); });
      legend.replaceChildren();
      tray.hidden = true;
      footer.replaceChildren(cloneTpl('tpl-map-footer-fallback'));
      return;
    }

    if (!mapModel.nodes.length && !(mapModel.regions && mapModel.regions.length)) {
      note.textContent = mapMode === 'map2d'
        ? '示意布局，不是精确经纬度；当前进度下没有可见地点'
        : '层级/拓扑关系图 · 当前进度下没有可见地点';
      fallback.hidden = false;
      fallback.replaceChildren(cloneTpl('tpl-map-fallback-empty'));
      legend.replaceChildren();
      tray.hidden = true;
      footer.replaceChildren();
      return;
    }

    if (mapMode === 'map2d') {
      const ml = D._mapLevels || {};
      const layer = (ml.layers || []).find(x => x.id === map2dLayer);
      const slice = activeMapSlice();
      note.textContent = `地图 ${ml.global || 'M1'}${layer ? ` · ${layer.name} ${layer.level}` : ''}${slice ? ` · ${slice.label || '时态切片'}（第 ${slice.ch} 章）` : ''} · 示意布局，不是精确经纬度；节点位置用于叙事导航${mapEditMode ? ' · 编排模式：拖拽节点后导出 JSON' : ''}`;
      // 图例直接画在 canvas 上（见 drawMap2dLegend），DOM 图例留空并隐藏，避免空纸卡残留
      legend.replaceChildren();
      legend.style.display = 'none';
      footer.replaceChildren(cloneTpl('tpl-map-footer-2d'));
      footer.querySelector('.map-help').textContent =
        `滚轮缩放 · 右键/单指拖拽平移 · 点节点看详情${mapEditMode ? ' · 拖拽节点改位置' : ''}`;
      footer.querySelector('.map-level').textContent =
        `地图证据等级 ${ml.global || 'M1'} · ${ml.reason || ''}`;
    } else if (mapMode === 'topo') {
      note.textContent = '层级/拓扑关系图 · 节点位置仅用于避让，不代表原文方位';
      legend.style.display = '';
      const lf = cloneTpl('tpl-map-legend-topo');
      lf.querySelector('.dot').style.background = PALETTE[0];
      legend.replaceChildren(lf);
      footer.replaceChildren(cloneTpl('tpl-map-footer-topo'));
    } else {
      note.textContent = '示意坐标，非真实经纬度；局部位置不可精确到里';
      legend.style.display = '';
      legend.replaceChildren(cloneTpl('tpl-map-legend-m2'));
      const s = mapModel.sat;
      const ff = cloneTpl('tpl-map-footer-m2');
      ff.querySelector('.sat-dir').textContent = `方向 ${s.direction}`;
      ff.querySelector('.sat-dist').textContent = `距离 ${s.distance}`;
      ff.querySelector('.sat-region').textContent = `区域 ${s.region}`;
      footer.replaceChildren(ff);
    }

    // 方位未知托盘
    if (mapMode === 'm2' && mapModel.unknown.length) {
      tray.hidden = false;
      const head = cloneTpl('tpl-map-tray-head');
      head.querySelector('.map-tray-note').textContent =
        ` · ${mapModel.unknown.length} 个节点无方向/距离证据，不进入四象限`;
      trayHead.replaceChildren(head);
      const chips = document.createDocumentFragment();
      mapModel.unknown.forEach(n => {
        const b = tplEl('tpl-map-tray-chip');
        b.dataset.mapGoto = n.id;
        b.textContent = n.name;
        chips.append(b);
      });
      trayBody.replaceChildren(chips);
      trayBody.querySelectorAll('[data-map-goto]').forEach(el => {
        el.addEventListener('click', () => openMapPlace(el.dataset.mapGoto));
      });
    } else {
      tray.hidden = true;
    }

    const polWrap = document.getElementById('mapPoliticalWrap');
    const polToggle = document.getElementById('mapPoliticalToggle');
    if (polWrap && polToggle) {
      const has = !!(MAP_LAYOUT && (MAP_LAYOUT.political_regions || []).length);
      polWrap.hidden = !has || mapMode !== 'map2d';
      polToggle.checked = mapPoliticalOn;
      polToggle.onchange = () => {
        mapPoliticalOn = polToggle.checked;
        drawMap();
      };
    }

    mapBindCanvas();
    mapResize(false);
  }

  function mapResize(preserveView) {
    const canvas = document.getElementById('mapCanvas');
    const stage = document.getElementById('mapStage');
    if (!canvas || !stage) return;
    const rect = stage.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    canvas.width = rect.width * DPR;
    canvas.height = rect.height * DPR;
    canvas.style.width = rect.width + 'px';
    canvas.style.height = rect.height + 'px';
    const old = preserveView && mapView.vw && mapView.vh
      ? {
        kx: mapView.kx, ky: mapView.ky, x: mapView.x, y: mapView.y,
        fitKx: mapView.fitKx, fitKy: mapView.fitKy, vw: mapView.vw, vh: mapView.vh
      }
      : null;
    mapFit();
    if (old) {
      // 窗口尺寸变化时保留当前缩放层级与画布中心对应的世界坐标
      const zx = old.fitKx ? old.kx / old.fitKx : 1;
      const zy = old.fitKy ? old.ky / old.fitKy : 1;
      mapView.kx = (mapView.fitKx || 1) * zx;
      mapView.ky = (mapView.fitKy || 1) * zy;
      mapView.k = Math.min(mapView.kx, mapView.ky);
      const wx = (old.vw / 2 - old.x) / (old.kx || 1);
      const wy = (old.vh / 2 - old.y) / (old.ky || 1);
      mapView.x = rect.width / 2 - wx * mapView.kx;
      mapView.y = rect.height / 2 - wy * mapView.ky;
    }
    mapView.vw = rect.width;
    mapView.vh = rect.height;
    if (Number.isFinite(bootZoomPending) && bootZoomPending > 0) {
      const z = bootZoomPending;
      bootZoomPending = 0;
      zoomBy(z);
      return;
    }
    drawMap();
  }

  const mapPointer = { x: 0, y: 0 };
  function mapEndDrag(canvas, pointerId, clientX, clientY) {
    canvas.classList.remove('dragging');
    try { canvas.releasePointerCapture(pointerId); } catch (err) { /* 指针已释放 */ }
    if (curView === 'map') {
      const rect = canvas.getBoundingClientRect();
      const mx = clientX - rect.left, my = clientY - rect.top;
      mapHoverNode = mapPickNode(mx, my);
      mapHoverEdge = mapHoverNode ? null : mapPickEdge(mx, my);
      canvas.style.cursor = (mapHoverNode || mapHoverEdge) ? 'pointer' : 'grab';
    }
  }
  function mapBindCanvas() {
    const canvas = document.getElementById('mapCanvas');
    if (!canvas) return;
    canvas.onpointerdown = e => {
      const mouse = e.pointerType === 'mouse';
      // 桌面：右键拖拽平移，和常见地图/图谱操作一致；左键用于点节点或编辑态拖节点。
      // 移动端：单指拖拽平移，轻点节点打开档案。
      if (mouse && e.button !== 0 && e.button !== 2) return;
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const px = e.clientX - rect.left, py = e.clientY - rect.top;
      mapPointer.x = px; mapPointer.y = py;
      const n = mapPickNode(px, py);
      mapPressNode = mouse && e.button === 2 ? null : n;
      mapMoved = false;
      mapLast = { x: e.clientX, y: e.clientY };
      if (mouse && e.button === 2) {
        mapDragNode = null;
        mapPanning = true;
      } else {
        mapDragNode = (mapEditMode && n) ? n : null;
        mapPanning = !mapDragNode;
      }
      canvas.classList.add('dragging');
      try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* 老浏览器忽略 */ }
    };
    canvas.onpointermove = e => {
      if (curView !== 'map') return;
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left, my = e.clientY - rect.top;
      if (mapDragNode) {
        if (!mapEditMode) return;
        if (mapLast && Math.hypot(e.clientX - mapLast.x, e.clientY - mapLast.y) > 3) mapMoved = true;
        const kx = mapView.kx || mapView.k, ky = mapView.ky || mapView.k;
        const p = {
          x: (mx - mapView.x) / kx,
          y: (my - mapView.y) / ky - (mapDragNode._markerDy || 0)
        };
        mapDragNode.x = p.x; mapDragNode.y = p.y;
        const src = ((MAP_LAYOUT || {}).nodes || []).find(n => n.place === mapDragNode.id);
        if (src) { src.x = p.x; src.y = p.y; }
        mapDirty = true;
        const saveBtn = document.getElementById('mapEditSave');
        if (saveBtn) saveBtn.disabled = false;
        drawMap();
        return;
      }
      if (mapPanning && mapLast) {
        const dx = e.clientX - mapLast.x, dy = e.clientY - mapLast.y;
        if (!mapMoved && Math.hypot(dx, dy) < 3) return;
        mapMoved = true;
        mapView.x += dx;
        mapView.y += dy;
        mapLast = { x: e.clientX, y: e.clientY };
        mapPointer.x = mx; mapPointer.y = my;
        canvas.style.cursor = 'grabbing';
        drawMap();
        return;
      }
      mapPointer.x = mx; mapPointer.y = my;
      mapHoverNode = mapPickNode(mx, my);
      mapHoverEdge = mapHoverNode ? null : mapPickEdge(mx, my);
      canvas.style.cursor = (mapHoverNode || mapHoverEdge) ? 'pointer' : 'grab';
      drawMap();
    };
    canvas.onpointerup = e => {
      if (mapDragNode) {
        if (mapEditMode) {
          mapEditSelected = mapDragNode.id;
          refreshMapInspector();
          drawMap();
        } else if (!mapMoved) {
          openMapPlace(mapDragNode.id);
        }
      } else if (mapPanning && !mapMoved) {
        const rect = canvas.getBoundingClientRect();
        const pol = mapPressNode ? null : mapPoliticalAt(e.clientX - rect.left, e.clientY - rect.top);
        if (pol) {
          const org = byId.get(pol.org);
          if (org) renderLite(org);
        } else if (mapPressNode) {
          openMapPlace(mapPressNode.id);
        }
      }
      mapDragNode = null; mapPanning = false; mapLast = null; mapPressNode = null;
      mapEndDrag(canvas, e.pointerId, e.clientX, e.clientY);
    };
    canvas.onpointercancel = e => {
      mapDragNode = null; mapPanning = false; mapLast = null; mapPressNode = null;
      mapEndDrag(canvas, e.pointerId, e.clientX, e.clientY);
    };
    canvas.oncontextmenu = e => e.preventDefault();
    canvas.onwheel = e => {
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      const mx = e.clientX - rect.left, my = e.clientY - rect.top;
      zoomMapBy(e.deltaY < 0 ? 1.1 : 0.9, mx, my);
      drawMap();
    };
  }

  window.addEventListener('resize', () => { if (curView === 'map') mapResize(true); });

  // 调试/验收桥：只读暴露模型、统计与画布，不参与界面交互
  window.__atlasMap = {
    getModel: () => mapModel,
    getView: () => ({ ...mapView }),
    stats: () => (mapModel && mapModel._stats) || null,
    canvas: () => document.getElementById('mapCanvas'),
    set2dLayer: l => { map2dLayer = l; renderMap(); },
    setMode: m => { mapMode = m; renderMap(); }
  };



/* Novel Atlas viewer · 版图、节奏、境界与伏笔
   职责：势力版图 / 章节节奏 / 境界表 / 伏笔 */
  /* ================= 势力版图 ================= */
  let powerOnlyOwned = false;

  function powerRowsData() {
    const tops = orgEntities.filter(o => {
      const parent = o.parent ? byId.get(o.parent) : null;
      return !parent || parent.type !== 'org';
    });
    return tops.map(o => {
      const subs = orgEntities.filter(x => x.id !== o.id && orgRootOf(x).id === o.id);
      const places = PLACES.filter(p => placeOwnerInfo(p).roots.some(r => r.id === o.id));
      const conflict = new Set(), alliance = new Set();
      D.relations.forEach(r => {
        if (r.type !== 'conflict' && r.type !== 'alliance') return;
        const so = orgRootOf(byId.get(r.s)), to = orgRootOf(byId.get(r.t));
        if (!so || !to || so.id === to.id) return;
        if (so.id === o.id) (r.type === 'conflict' ? conflict : alliance).add(to.name);
        if (to.id === o.id) (r.type === 'conflict' ? conflict : alliance).add(so.name);
      });
      const firsts = [o.first_ch, ...places.map(p => p.first_ch)].filter(x => typeof x === 'number');
      const first = firsts.length ? Math.min(...firsts) : null;
      return { org: o, subs, places, conflict: [...conflict], alliance: [...alliance], first };
    }).sort((a, b) => b.places.length - a.places.length ||
      (a.first || 9999) - (b.first || 9999) || a.org.name.localeCompare(b.org.name, 'zh'));
  }

  function renderPower() {
    const scrollTop = views.power.scrollTop;
    const rows = powerRowsData();
    const topCount = rows.length;
    const withPlaces = rows.filter(r => r.places.length).length;
    const disputed = PLACES.filter(p => placeOwnerInfo(p).disputed);
    const special = PLACES.filter(p => !placeOwnerInfo(p).roots.length && placeOwnerInfo(p).special);
    const unassigned = PLACES.filter(p => !placeOwnerInfo(p).roots.length && !placeOwnerInfo(p).special);
    const relEdges = D.relations.filter(r => {
      const so = orgRootOf(byId.get(r.s)), to = orgRootOf(byId.get(r.t));
      return so && to && so.id !== to.id && (r.type === 'conflict' || r.type === 'alliance');
    });
    const relPairs = [];
    const seenRel = new Set();
    relEdges.forEach(r => {
      const so = orgRootOf(byId.get(r.s)), to = orgRootOf(byId.get(r.t));
      const key = [r.type, ...[so.id, to.id].sort()].join('|');
      if (seenRel.has(key)) return;
      seenRel.add(key);
      relPairs.push({ type: r.type, a: so.name, b: to.name });
    });
    const visibleRows = powerOnlyOwned ? rows.filter(r => r.places.length) : rows;

    const placeChip = p => {
      const info = placeOwnerInfo(p);
      const direct = info.direct && info.roots[0] && info.direct.id !== info.roots[0].id
        ? ` · ${info.direct.name}辖` : '';
      const b = tplEl('tpl-power-place');
      b.dataset.powerPlace = p.id;
      b.title = p.desc || '';
      b.querySelector('.power-place-name').textContent = p.name;
      b.querySelector('small').textContent =
        `第${p.first_ch || '—'}章${direct}${info.disputed ? ' · 交界' : ''}`;
      return b;
    };
    const gapNode = text => {
      const el = tplEl('tpl-power-gap');
      el.textContent = text;
      return el;
    };

    views.power.replaceChildren(cloneTpl('tpl-power-page'));
    const metricDefs = [
      [topCount, '顶层势力'],
      [withPlaces, '有据点记录'],
      [placeRealCount(), '地点总数'],
      [unassigned.length, '未归属地点', unassigned.length ? 'var(--danger)' : 'var(--ink)'],
      [disputed.length + special.length, '交界/共管'],
      [relPairs.length, '势力关系边']
    ];
    const metrics = views.power.querySelector('.power-metrics');
    metricDefs.forEach(([v, k, color]) => {
      const m = tplEl('tpl-power-metric');
      m.querySelector('.v').textContent = String(v);
      if (color) m.querySelector('.v').style.color = color;
      m.querySelector('.k').textContent = k;
      metrics.append(m);
    });

    const scopeBtns = views.power.querySelectorAll('[data-power-scope]');
    scopeBtns[0].textContent = `全部 ${topCount}`;
    scopeBtns[1].textContent = `仅有据点 ${withPlaces}`;
    scopeBtns[powerOnlyOwned ? 1 : 0].classList.add('on');

    const tbody = views.power.querySelector('tbody');
    visibleRows.forEach(r => {
      const tr = tplEl('tpl-power-row');
      if (!r.places.length) tr.classList.add('power-gap-row');
      const orgBtn = tr.querySelector('.power-org');
      orgBtn.dataset.powerOrg = r.org.id;
      orgBtn.textContent = r.org.name;
      const ic = entityIcon(r.org.type, 'entity-icon-sm');
      if (ic) orgBtn.prepend(ic);
      const subEl = tr.querySelector('.power-sub');
      if (r.subs.length) {
        subEl.textContent = `下辖：${r.subs.slice(0, 4).map(x => x.name).join('、')}${r.subs.length > 4 ? '…' : ''}`;
      } else subEl.remove();
      const placesHost = tr.querySelector('.power-places');
      if (r.places.length) r.places.slice().sort(byFirstCh).forEach(pl => placesHost.append(placeChip(pl)));
      else placesHost.append(gapNode('未记录据点（数据缺口）'));
      tr.querySelector('.power-first').textContent = r.first ? '第 ' + r.first + ' 章' : '—';
      const status = tr.querySelector('.power-status');
      status.title = r.org.desc || '';
      status.textContent = (r.org.desc || '无档案').slice(0, 88);
      const relHost = tr.querySelector('.power-rel');
      if (r.conflict.length) {
        relHost.append(tplEl('tpl-power-enemy'), document.createTextNode(`：${r.conflict.join('、')}`));
      }
      if (r.conflict.length && r.alliance.length) relHost.append(document.createElement('br'));
      if (r.alliance.length) {
        relHost.append(tplEl('tpl-power-ally'), document.createTextNode(`：${r.alliance.join('、')}`));
      }
      if (!r.conflict.length && !r.alliance.length) {
        relHost.append(gapNode('未见同盟/敌对边'));
      }
      tbody.append(tr);
    });

    const extras = views.power.querySelectorAll('.power-extra-card');
    const disputeHost = extras[0].querySelector('.chips');
    if (disputed.length + special.length) {
      [...disputed, ...special].forEach(pl => disputeHost.append(placeChip(pl)));
    } else disputeHost.append(gapNode('无'));
    extras[1].querySelector('h3').textContent = `未归属地点（${unassigned.length}）`;
    const unassignedHost = extras[1].querySelector('.chips');
    if (unassigned.length) unassigned.slice().sort(byFirstCh).forEach(pl => unassignedHost.append(placeChip(pl)));
    else unassignedHost.append(gapNode('无'));
    const relHost = extras[2].querySelector('.chips');
    if (relPairs.length) {
      relPairs.forEach(x => {
        const badge = tplEl('tpl-power-rel-badge');
        const isConflict = x.type === 'conflict';
        badge.style.borderColor = isConflict ? '#EBC9C4' : '#CFE0D2';
        badge.style.color = isConflict ? 'var(--danger)' : 'var(--ok)';
        badge.textContent = `${isConflict ? '敌对' : '同盟'} · ${x.a} ↔ ${x.b}`;
        relHost.append(badge);
      });
    } else relHost.append(gapNode('无'));

    views.power.querySelectorAll('[data-power-scope]').forEach(b => b.addEventListener('click', () => {
      powerOnlyOwned = b.dataset.powerScope === 'owned';
      renderPower();
    }));
    views.power.querySelectorAll('[data-power-org]').forEach(b => b.addEventListener('click', () => select(b.dataset.powerOrg)));
    views.power.querySelectorAll('[data-power-place]').forEach(b => b.addEventListener('click', () => openPlace(b.dataset.powerPlace)));
    views.power.scrollTop = scrollTop;
  }


  function svgLine() {
    if (!CHAPTERS.length) return '';
    const W = 860, H = 190, P = 34;
    const minC = CHAPTERS[0].ch, maxC = CURRENT_CH;
    const X = c => P + ((c - minC) / Math.max(maxC - minC, 1)) * (W - P * 2);
    const Y = t => H - P - t * (H - P * 2 - 8);

    let path = '';
    CHAPTERS.forEach((c, i) => {
      path += (i === 0 ? 'M' : 'L') + X(c.ch).toFixed(1) + ' ' + Y(c.tension).toFixed(1) + ' ';
    });
    const area = path + `L${X(CHAPTERS[CHAPTERS.length - 1].ch).toFixed(1)} ${Y(0)} L${X(CHAPTERS[0].ch).toFixed(1)} ${Y(0)} Z`;

    return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block">
      <defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#A6314A" stop-opacity="0.18"/>
        <stop offset="100%" stop-color="#A6314A" stop-opacity="0"/>
      </linearGradient></defs>
      ${[0.25, 0.5, 0.75, 1].map(t => `
        <line x1="${P}" y1="${Y(t)}" x2="${W - P}" y2="${Y(t)}" stroke="#F0ECE2" stroke-width="1"/>
        <text x="${P - 8}" y="${Y(t) + 3}" font-size="9" fill="#B4B2A9" text-anchor="end">${t}</text>`).join('')}
      <path d="${area}" fill="url(#g1)"/>
      <path d="${path}" fill="none" stroke="#A6314A" stroke-width="1.6" stroke-linejoin="round"/>
      ${CHAPTERS.map(c => `
        <circle cx="${X(c.ch).toFixed(1)}" cy="${Y(c.tension).toFixed(1)}" r="3.2"
          fill="${EMOTION_COLOR[c.emotion] || '#B4B2A9'}" stroke="#fff" stroke-width="1.2">
          <title>第${c.ch}章 ${c.title} · 张力${c.tension}</title>
        </circle>`).join('')}
      <text x="${P}" y="${H - 8}" font-size="9" fill="#B4B2A9">第 1 章</text>
      <text x="${W - P}" y="${H - 8}" font-size="9" fill="#B4B2A9" text-anchor="end">第 ${CURRENT_CH} 章</text>
    </svg>`;
  }

  /* ================= 节奏 ================= */
  const CH_PAGE_SIZE = 30;
  let chPage = 0;

  function renderRhythm() {
    const hookRate = CHAPTERS.length ? CHAPTERS.filter(c => c.hook).length / CHAPTERS.length : 0;
    const avgWords = CHAPTERS.length
      ? Math.round(CHAPTERS.reduce((a, c) => a + c.words, 0) / CHAPTERS.length) : 0;
    const shuang = CHAPTERS.filter(c => c.emotion === '爽').map(c => c.ch);
    let gap = '—';
    if (shuang.length > 1) {
      const gs = [];
      for (let i = 1; i < shuang.length; i++) gs.push(shuang[i] - shuang[i - 1]);
      gs.sort((a, b) => a - b);
      gap = gs[Math.floor(gs.length / 2)] + ' 章';
    }
    const isFanqie = (D.meta.platform || '').includes('番茄');
    const hookWarn = isFanqie && hookRate < 0.8;
    const done = (D.meta.coverage && D.meta.coverage.chapters_done) || CHAPTERS.length;
    const sampled = CHAPTERS.length < done;
    const sortedCh = CHAPTERS.slice().sort((a, b) => b.tension - a.tension);
    const chPages = Math.max(1, Math.ceil(sortedCh.length / CH_PAGE_SIZE));
    chPage = Math.min(chPage, chPages - 1);
    const pageCh = sortedCh.slice(chPage * CH_PAGE_SIZE, (chPage + 1) * CH_PAGE_SIZE);

    views.rhythm.replaceChildren(cloneTpl('tpl-rhythm-page'));
    const sample = views.rhythm.querySelector('.sample-note');
    if (sampled) {
      sample.textContent =
        `章节数据为抽样（${CHAPTERS.length} / ${done} 章），爽点间隔与钩子率仅供参考；全量分析后指标才准确。`;
    } else sample.remove();

    const metricDefs = [
      ['章末钩子率', `${(hookRate * 100).toFixed(0)}%`, isFanqie ? '番茄基准 80%' : '起点基准 60%', hookWarn],
      ['爽点间隔', gap, isFanqie ? '番茄基准 3 章' : '起点基准 10 章', false],
      ['平均章字数', String(avgWords), isFanqie ? '番茄基准 4000' : '起点基准 6000', false],
      ['已分析章节', String(CHAPTERS.length), `全书 ${D.meta.chapters} 章`, false]
    ];
    const metricRow = views.rhythm.querySelector('.metric-row');
    metricDefs.forEach(([k, v, b, warn]) => {
      const m = tplEl('tpl-metric');
      if (warn) m.classList.add('warn');
      m.querySelector('.k').textContent = k;
      m.querySelector('.v').textContent = v;
      m.querySelector('.b').textContent = b;
      metricRow.append(m);
    });

    // 张力曲线是动态 SVG 路径，保留字符串生成
    views.rhythm.querySelector('.rhythm-wrap').innerHTML = svgLine();
    views.rhythm.querySelectorAll('h2 .n')[1].textContent =
      `按张力排序 · 第 ${chPage + 1} / ${chPages} 页`;
    const chList = views.rhythm.querySelector('.ch-list');
    pageCh.forEach(c => {
      const row = tplEl('tpl-ch-row');
      row.dataset.ch = c.ch;
      row.querySelector('.ch-no').textContent = `第 ${c.ch} 章`;
      row.querySelector('.ch-title').textContent = c.title;
      row.querySelector('.ch-hook').textContent = c.hook || '无钩子';
      const badge = row.querySelector('.ch-badge');
      badge.style.color = EMOTION_COLOR[c.emotion] || '#888';
      badge.textContent = `${c.emotion} · ${c.tension}`;
      chList.append(row);
    });
    const pager = pagerEl(sortedCh.length, chPage, CH_PAGE_SIZE, 'chpage');
    if (pager) views.rhythm.querySelector('.rhythm-pager').append(pager);
    views.rhythm.querySelectorAll('[data-ch]').forEach(row => {
      row.addEventListener('click', () => {
        const c = CHAPTERS.find(x => x.ch === +row.dataset.ch);
        if (c) showChapter(c);
      });
    });
    views.rhythm.querySelectorAll('[data-chpage]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      chPage = +b.dataset.chpage;
      renderRhythm();
      const h = [...views.rhythm.querySelectorAll('h2')].find(x => x.textContent.trim().startsWith('章节明细'));
      if (h) h.scrollIntoView({ block: 'start' });
    }));
  }

  function showChapter(c) {
    panelBody.replaceChildren(cloneTpl('tpl-panel-chapter'));
    panelBody.querySelector('.chapter-no').textContent = String(c.ch);
    panelBody.querySelector('.ent-meta').textContent =
      `${c.title} · ${c.words} 字 · 张力 ${c.tension}`;
    const emoChip = panelBody.querySelector('.chip-emotion');
    emoChip.style.color = EMOTION_COLOR[c.emotion] || '#888';
    emoChip.textContent = c.emotion;
    if (c.hook_type) {
      const chip = tplEl('tpl-chip');
      chip.textContent = `钩子：${c.hook_type}`;
      panelBody.querySelector('.chips').append(chip);
    }
    panelBody.querySelector('.ent-desc').textContent = c.summary;
    const hookSec = panelBody.querySelector('.chapter-hook');
    if (c.hook) hookSec.querySelector('.attrs').textContent = c.hook;
    else hookSec.remove();
    const battleSec = panelBody.querySelector('.chapter-battles');
    if ((c.battles || []).length) {
      const list = battleSec.querySelector('.chapter-battle-list');
      c.battles.forEach(b => {
        const row = tplEl('tpl-panel-battle');
        row.textContent =
          `${(byId.get(b.a || b.s) || {}).name || '未知'} vs ${(byId.get(b.b || b.t) || {}).name || '未知'}` +
          ` · 境界差 ${b.gap > 0 ? '+' : ''}${b.gap} · ${b.note}`;
        list.append(row);
      });
    } else battleSec.remove();
    panel.classList.add('open');
    animatePanelBody();
  }

  /* ================= 境界 ================= */
  const REALM_PAGE_SIZE = 15;
  const BATTLE_PAGE_SIZE = 15;
  let realmCharPage = 0;
  let realmBattlePage = 0;

  function renderRealms() {
    const scrollTop = views.realms.scrollTop;
    // 主角（关系最多者）置顶，其余按最终修为降序
    const mainId = [...deg.entries()].sort((a, b) => b[1] - a[1])[0]?.[0];
    // 没有 power_history 的角色用 attrs.修为 补一个「仅当前境界」的推定节点：
    // 否则百科 / 图谱里看得到境界，境界轨迹里却找不到这个人。
    function inferPower(e) {
      const text = String((e.attrs || {})['修为'] || '').trim();
      if (!text) return null;
      const realm = REALMS.find(r => text.includes(r.name)
        || (r.name === '练气' && text.includes('炼气')));
      if (!realm) return null;
      const stage = (realm.stages || []).find(s => text.includes(s)) || '';
      return { ch: e.first_ch || 1, realm: realm.id, stage,
               note: '按 attrs.修为 推定，未逐章考据' };
    }
    const chars = D.entities
      .filter(e => e.type === 'character')
      .map(e => {
        const own = e.power_history || [];
        const h = own.length ? own : [inferPower(e)].filter(Boolean);
        return h.length
          ? Object.assign({}, e, { power_history: h, _inferred: !own.length })
          : null;
      })
      .filter(Boolean)
      .sort((a, b) => {
        if (a.id === mainId) return -1;
        if (b.id === mainId) return 1;
        const pa = a.power_history[a.power_history.length - 1];
        const pb = b.power_history[b.power_history.length - 1];
        return levelNum(pb) - levelNum(pa);
      });

    const charPages = Math.max(1, Math.ceil(chars.length / REALM_PAGE_SIZE));
    realmCharPage = Math.min(realmCharPage, charPages - 1);
    const pageChars = chars.slice(realmCharPage * REALM_PAGE_SIZE, (realmCharPage + 1) * REALM_PAGE_SIZE);

    const ladder = document.createDocumentFragment();
    REALMS.forEach(r => {
      const st = r.stages || [];
      const base = realmBaseColor(r.id);
      const seen = st.length
        ? (D.entities.flatMap(e => e.power_history || []).filter(p => p.realm === r.id).length) : 0;
      const step = tplEl('tpl-realm-step');
      step.style.background = `linear-gradient(135deg,${shade(base, 95)},${shade(base, 89)})`;
      step.style.borderColor = shade(base, 66);
      step.style.borderLeft = `3px solid ${shade(base, 48)}`;
      const rn = step.querySelector('.rn');
      rn.style.color = shade(base, 32);
      rn.textContent = r.name + (r.kind === 'technique_tier' ? ' · 功法层级' : '');
      step.querySelector('.rs').textContent =
        `${st.length ? `${st.length} 个小阶` : '无细分'}${seen ? ` · ${seen} 条记录` : ''}`;
      const barHost = step.querySelector('.rbar');
      if (st.length) {
        st.forEach((s, j) => {
          const bar = tplEl('tpl-realm-bar');
          bar.style.background = realmTone(r.id, st.length > 1 ? j / (st.length - 1) : 0);
          bar.title = s;
          barHost.append(bar);
        });
      } else barHost.remove();
      ladder.append(step);
    });

    const W = 800, P = 4;
    const minC = 1, maxC = CURRENT_CH;
    const X = c => P + ((c - minC) / Math.max(maxC - minC, 1)) * (W - P * 2);

    // 同一境界的相邻记录做浅→深渐变；跨境界时当前段止于已知色阶，
    // 下一段换新色相并回到浅色，避免把未证实的“巅峰”画出来。
    function realmSegFill(p, next) {
      const a = realmColorOf(p);
      if (next && next.realm === p.realm) {
        const b = realmColorOf(next);
        if (b !== a) return `linear-gradient(90deg, ${a} 0%, ${b} 100%)`;
      }
      return a;
    }

    const rows = document.createDocumentFragment();
    pageChars.forEach(e => {
      const h = e.power_history;
      const inferred = e._inferred;
      const isMain = e.id === mainId;
      const row = tplEl('tpl-gantt-row');
      if (isMain) row.classList.add('main');
      const nameEl = row.querySelector('.gantt-name');
      nameEl.dataset.ent = e.id;
      nameEl.textContent = e.name + (isMain ? ' ★' : '');
      const track = row.querySelector('.gantt-track');
      h.forEach((p, i) => {
        const from = p.ch;
        const to = (i + 1 < h.length) ? h[i + 1].ch : (e.last_ch || CURRENT_CH);
        const seg = tplEl('tpl-gantt-seg');
        if (inferred) seg.classList.add('inferred');
        seg.dataset.ent = e.id;
        seg.style.left = (X(from) / W * 100).toFixed(2) + '%';
        seg.style.width = Math.max((X(to) - X(from)) / W * 100, 0.8).toFixed(2) + '%';
        seg.style.background = realmSegFill(p, h[i + 1]);
        seg.title = `${powerFull(p)} · 第${from}章${p.note ? ' · ' + p.note : ''}`;
        track.append(seg);
      });
      const latest = h[h.length - 1];
      row.querySelector('.gantt-now').textContent =
        powerFull(latest) + (inferred ? ' · 推定' : '');
      rows.append(row);
    });

    const battles = [];
    CHAPTERS.forEach(c => (c.battles || []).forEach(b => battles.push(Object.assign({ ch: c.ch }, b))));
    const battlePages = Math.max(1, Math.ceil(battles.length / BATTLE_PAGE_SIZE));
    realmBattlePage = Math.min(realmBattlePage, battlePages - 1);
    const pageBattles = battles.slice(realmBattlePage * BATTLE_PAGE_SIZE, (realmBattlePage + 1) * BATTLE_PAGE_SIZE);

    views.realms.replaceChildren(cloneTpl('tpl-realms-page'));
    const h2ns = views.realms.querySelectorAll('h2 .n');
    h2ns[0].textContent = `${REALMS.length} 级`;
    views.realms.querySelector('.realm-ladder').append(ladder);
    h2ns[1].textContent = `横轴为章号 · 第 ${realmCharPage + 1} / ${charPages} 页`;
    views.realms.querySelector('.gantt-rows').append(rows);
    const axis = views.realms.querySelector('.gantt-axis');
    [1, 30, 60, 90, CURRENT_CH].forEach(c => {
      const tick = tplEl('tpl-gantt-tick');
      tick.style.left = (X(c) / W * 100).toFixed(2) + '%';
      tick.textContent = String(c);
      axis.append(tick);
    });
    const realmPager = pagerEl(chars.length, realmCharPage, REALM_PAGE_SIZE, 'realmpage');
    if (realmPager) views.realms.querySelector('.realm-pager').append(realmPager);

    const battleSec = views.realms.querySelector('.battle-section');
    if (!battles.length) battleSec.remove();
    else {
      battleSec.querySelector('h2 .n').textContent =
        `负值为越级挑战 · 第 ${realmBattlePage + 1} / ${battlePages} 页`;
      const list = battleSec.querySelector('.battle-list');
      pageBattles.forEach(b => {
        const pa = powerAtCh(b.a || b.s, b.ch), pb = powerAtCh(b.b || b.t, b.ch);
        const diff = levelNum(pa) - levelNum(pb);
        const row = tplEl('tpl-battle-row');
        const chEl = row.querySelector('.ch-no');
        chEl.style.color = '#9A9488';
        chEl.textContent = `第 ${b.ch} 章`;
        row.querySelector('.battle-a-name').textContent = (byId.get(b.a || b.s) || {}).name || '未知';
        row.querySelector('.battle-a b').textContent = powerFull(pa);
        row.querySelector('.battle-b-name').textContent = (byId.get(b.b || b.t) || {}).name || '未知';
        row.querySelector('.battle-b b').textContent = powerFull(pb);
        const diffEl = row.querySelector('.battle-diff');
        diffEl.style.color = diff < 0 ? '#C0392B' : '#5A7A5E';
        diffEl.textContent = diff < 0
          ? `境界差 ${fbLayer(diff)} · 越级`
          : diff > 0 ? `境界差 +${fbLayer(diff)}` : '同阶';
        list.append(row);
      });
      const battlePager = pagerEl(battles.length, realmBattlePage, BATTLE_PAGE_SIZE, 'battlepage');
      if (battlePager) battleSec.querySelector('.battle-pager').append(battlePager);
    }
    views.realms.querySelectorAll('[data-ent]').forEach(el => {
      el.addEventListener('click', () => select(el.dataset.ent));
    });
    views.realms.querySelectorAll('[data-realmpage]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      realmCharPage = +b.dataset.realmpage;
      renderRealms();
      const h = [...views.realms.querySelectorAll('h2')].find(x => x.textContent.trim().startsWith('各角色境界轨迹'));
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.realms.querySelectorAll('[data-battlepage]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      realmBattlePage = +b.dataset.battlepage;
      renderRealms();
      const h = [...views.realms.querySelectorAll('h2')].find(x => x.textContent.trim().startsWith('战斗记录'));
      if (h) h.scrollIntoView({ block: 'start' });
    }));
    views.realms.scrollTop = scrollTop;
  }

  /* ================= 伏笔 ================= */
  const FS_PAGE_SIZE = 15;
  let fsPage = 0;
  let fsFilter = 'all';
  const FS_FILTER_LABEL = { all: '全部', overdue: '已超期', planted: '待回收', evergreen: '常驻设定', paid: '有回收章', dropped: '已放弃' };
  const chByCh = new Map(CHAPTERS.map(c => [c.ch, c]));

  function fsEvidence(f) {
    if (f.payoff_ch && f.payoff_ch !== f.plant_ch) {
      return {
        label: '回收章（抽取判定）', ch: f.payoff_ch,
        note: '看到第 ' + f.payoff_ch + ' 章有回收记录，正文语义仍需抽样复核'
      };
    }
    if (f.last_mention_ch && f.last_mention_ch !== f.plant_ch) {
      return {
        label: '最后提及 · 仅提及', ch: f.last_mention_ch,
        note: '之后再没出现，只能说明“又被提了一嘴”，不能视为已兑现'
      };
    }
    return { label: '无后续提及', ch: null, note: '埋下后未再出现，仍待回收或已被作者放弃' };
  }

  function fillFsEvidence(host, f) {
    const ev = fsEvidence(f);
    const c = ev.ch ? chByCh.get(ev.ch) : null;
    const el = tplEl('tpl-fs-evidence');
    el.querySelector('b').textContent = ev.label;
    el.querySelector('.fs-ev-main').textContent =
      `${ev.ch ? ` · 第 ${ev.ch} 章` : ''}${c ? `《${c.title}》` : ''} · ${ev.note}`;
    const summaryEl = el.querySelector('.fs-ev-summary');
    if (c && c.summary) {
      summaryEl.style.color = '#A9A397';
      summaryEl.textContent = `｜章节摘要：${c.summary.slice(0, 76)}`;
    } else summaryEl.remove();
    [['.fs-ev-quote-plant', f.plant_evidence], ['.fs-ev-quote-payoff', f.payoff_evidence]]
      .forEach(([sel, e]) => {
        const quoteEl = el.querySelector(sel);
        if (e && e.quote) {
          quoteEl.style.color = '#A9A397';
          quoteEl.textContent = `｜原文（${e.coordinate || ''}）：${e.quote}`;
        } else quoteEl.remove();
      });
    host.append(el);
  }

  function renderForeshadow() {
    const counts = { overdue: 0, planted: 0, evergreen: 0, paid: 0, dropped: 0 };
    FORESHADOWS.forEach(f => counts[fsStatus(f)]++);

    const order = { overdue: 0, planted: 1, evergreen: 2, dropped: 3, paid: 4 };
    const filtered = fsFilter === 'all'
      ? FORESHADOWS.slice()
      : FORESHADOWS.filter(f => fsStatus(f) === fsFilter);
    const sorted = filtered.sort((a, b) =>
      (order[fsStatus(a)] - order[fsStatus(b)]) || (b.importance - a.importance));
    const pages = Math.max(1, Math.ceil(sorted.length / FS_PAGE_SIZE));
    fsPage = Math.min(fsPage, pages - 1);
    const pageRows = sorted.slice(fsPage * FS_PAGE_SIZE, (fsPage + 1) * FS_PAGE_SIZE);
    const filterLabel = FS_FILTER_LABEL[fsFilter] || '全部';

    const maxC = Math.max(CURRENT_CH, ...FORESHADOWS.map(f => f.payoff_ch || 0));

    const doneTotal = (D.meta.coverage && D.meta.coverage.chapters_done) || CURRENT_CH;
    const partial = doneTotal < D.meta.chapters;
    const atCutoff = CURRENT_CH < doneTotal;
    views.foreshadow.replaceChildren(cloneTpl('tpl-foreshadow-page'));
    const sample = views.foreshadow.querySelector('.sample-note');
    if (partial || atCutoff) {
      sample.querySelector('.sn-cut').textContent = String(CURRENT_CH);
      sample.querySelector('.sn-cut2').textContent = String(CURRENT_CH);
      sample.querySelector('.sn-threshold').textContent = String(FS_THRESHOLD);
      sample.querySelector('.sn-done').textContent = atCutoff
        ? `（档案已分析到第 ${doneTotal} 章，后续默认锁定）`
        : `（全书 ${D.meta.chapters} 章中的前 ${doneTotal} 章）`;
    } else sample.remove();

    const summary = views.foreshadow.querySelector('.fs-summary');
    [
      ['all', FORESHADOWS.length, '全部', false],
      ['overdue', counts.overdue, `已超期（>${FS_THRESHOLD} 章未收）`, true],
      ['planted', counts.planted, '待回收', false],
      ['evergreen', counts.evergreen, '常驻设定', false],
      ['paid', counts.paid, '有回收章', false],
      ['dropped', counts.dropped, '已放弃', false]
    ].forEach(([key, value, label, alarm]) => {
      const card = tplEl('tpl-fs-stat');
      card.dataset.fsFilter = key;
      if (alarm) card.classList.add('alarm');
      if (fsFilter === key) card.classList.add('on');
      card.querySelector('.v').textContent = String(value);
      card.querySelector('.k').textContent = label;
      summary.append(card);
    });

    views.foreshadow.querySelector('h2 .n').textContent =
      `${filterLabel} · ${sorted.length} 条 · 第 ${fsPage + 1} / ${pages} 页`;
    const list = views.foreshadow.querySelector('.fs-list');
    if (!pageRows.length) list.append(cloneTpl('tpl-fs-empty'));
    else {
      pageRows.forEach(f => {
        const st = fsStatus(f);
        const meta = STATUS_META[st];
        const end = f.payoff_ch || CURRENT_CH;
        const leftPct = (f.plant_ch / maxC) * 100;
        const widthPct = Math.max(((end - f.plant_ch) / maxC) * 100, 1);
        const overPct = f.payoff_ch ? 0 : Math.max(((CURRENT_CH - f.plant_ch) / maxC) * 100 - widthPct, 0);
        const row = tplEl('tpl-fs-row');
        row.querySelector('.fs-content').textContent = f.content;
        const badge = row.querySelector('.fs-badge');
        badge.style.color = meta.color;
        badge.style.background = meta.bg;
        badge.textContent = meta.cn;
        row.querySelector('.fs-meta').textContent =
          `第 ${f.plant_ch} 章埋${f.payoff_ch
            ? ` · 第 ${f.payoff_ch} 章收 · 跨 ${f.payoff_ch - f.plant_ch} 章`
            : ` · 已过 ${CURRENT_CH - f.plant_ch} 章`}${!f.payoff_ch && f.last_mention_ch
            ? ` · 最后提及第 ${f.last_mention_ch} 章（沉默 ${fsSilent(f)} 章）`
            : !f.payoff_ch ? ' · 埋下后再未提及' : ''}${f.thread ? ` · 线索「${f.thread}」` : ''}`;
        fillFsEvidence(row.querySelector('.fs-evidence-host'), f);
        const bar = row.querySelector('.fs-bar .span');
        bar.style.left = leftPct + '%';
        bar.style.width = widthPct + '%';
        bar.style.background = meta.color;
        const over = row.querySelector('.fs-bar .over');
        if (overPct > 0 && st === 'overdue') {
          over.style.left = (leftPct + widthPct) + '%';
          over.style.width = overPct + '%';
        } else over.remove();
        list.append(row);
      });
    }
    const pager = pagerEl(sorted.length, fsPage, FS_PAGE_SIZE, 'fspage');
    if (pager) views.foreshadow.querySelector('.fs-pager').append(pager);
    views.foreshadow.querySelectorAll('[data-fs-filter]').forEach(card => {
      const apply = () => {
        const next = card.dataset.fsFilter;
        if (next === fsFilter) return;
        fsFilter = next;
        fsPage = 0;
        renderForeshadow();
        views.foreshadow.scrollTop = 0;
      };
      card.addEventListener('click', apply);
      card.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); apply(); }
      });
    });
    views.foreshadow.querySelectorAll('[data-fspage]').forEach(b => b.addEventListener('click', () => {
      if (b.disabled) return;
      fsPage = +b.dataset.fspage;
      renderForeshadow();
      views.foreshadow.scrollTop = 0;
    }));
  }



/* Novel Atlas viewer · 搜索与启动
   职责：全书搜索 / 启动参数 / loop 初始化 */
  /* ================= 全书搜索 ================= */
  const searchInput = document.getElementById('search');
  const searchPanel = document.getElementById('searchPanel');
  function searchText(obj, fields) {
    return fields.map(k => {
      const v = obj[k];
      if (Array.isArray(v)) return v.join(' ');
      return v == null ? '' : String(v);
    }).join(' ').toLowerCase();
  }
  function indexEntries(data, cutoffCh, all) {
    const out = [];
    (data.entities || []).forEach(e => {
      if (!all && typeof e.first_ch === 'number' && e.first_ch > cutoffCh) return;
      out.push({
        kind: e.type === 'character' ? '人物' : e.type === 'org' ? '势力' : e.type === 'item' ? '器物' : '妖兽',
        id: e.id, name: e.name, desc: e.desc || '',
        badgeItem: e,
        text: searchText(e, ['name', 'aliases', 'desc', 'group']),
        first: e.first_ch
      });
    });
    (data.places || []).forEach(p => {
      if (!all && typeof p.first_ch === 'number' && p.first_ch > cutoffCh) return;
      out.push({ kind: '地点', id: p.id, name: p.name, desc: p.desc || '',
        badgeItem: p,
        text: searchText(p, ['name', 'desc']), first: p.first_ch });
    });
    (data.concepts || []).forEach(c => {
      if (!all && typeof c.first_ch === 'number' && c.first_ch > cutoffCh) return;
      out.push({ kind: '设定', id: c.id, name: c.name, desc: c.desc || '',
        badgeItem: c,
        text: searchText(c, ['name', 'desc', 'rules', 'limits']), first: c.first_ch });
    });
    (data.foreshadows || []).forEach(f => {
      if (!all && typeof f.plant_ch === 'number' && f.plant_ch > cutoffCh) return;
      out.push({ kind: '伏笔', id: f.id, name: f.content || '未命名伏笔', desc: f.thread || '',
        text: searchText(f, ['content', 'thread', 'note']), first: f.plant_ch, foreshadow: f });
    });
    (data.anomalies || []).forEach(a => {
      out.push({ kind: '疑点', id: a.id, name: a.title || '', desc: a.kind_cn || '',
        text: searchText(a, ['title', 'detail', 'reader_note', 'kind_cn']),
        first: (a.chapter_range || [])[0], anomaly: a });
    });
    (data.chapters || []).forEach(c => {
      if (!all && c.ch > cutoffCh) return;
      out.push({ kind: '章节', id: String(c.ch), name: `第 ${c.ch} 章 ${c.title || ''}`,
        desc: c.summary || '', text: searchText(c, ['title', 'summary', 'hook']),
        first: c.ch, chapter: c });
    });
    return out;
  }
  let searchIndexCache = null;
  /** 切换进度后必须丢弃缓存，否则搜到的还是旧范围的实体 */
  function resetSearchIndex() { searchIndexCache = null; }
  function getSearchIndex() {
    if (!searchIndexCache) searchIndexCache = indexEntries(D, cutoff, false);
    return searchIndexCache;
  }
  function futureSearch(q) {
    const max = maxChapter(FULL_D);
    if (cutoff >= max) return [];
    const out = [];
    const visible = new Set(getSearchIndex().map(x => x.id));
    const full = indexEntries(FULL_D, max, true);
    full.forEach(x => {
      if (visible.has(x.id) || !x.text.includes(q)) return;
      const first = typeof x.first === 'number' ? x.first : null;
      if (!first || first <= cutoff) return;
      out.push({ kind: x.kind, first });
    });
    return out;
  }
  function hideSearch() {
    if (searchPanel) searchPanel.hidden = true;
  }
  function searchResultClick(item) {
    hideSearch();
    if (!item) return;
    if (item.chapter) { showChapter(item.chapter); return; }
    if (item.foreshadow) { setView('foreshadow'); return; }
    if (item.anomaly) { setView('anomalies'); return; }
    const rec = allById.get(item.id);
    if (!rec) return;
    if (rec._kind === 'entity') { setView('graph'); select(item.id, { center: true }); }
    else if (rec._kind === 'place') openPlace(item.id);
    else renderLite(rec);
  }
  function doSearch(raw) {
    const q = String(raw || '').trim().toLowerCase();
    if (!q) { hideSearch(); return; }
    const visible = getSearchIndex().filter(x => x.text.includes(q)).slice(0, 24);
    const future = futureSearch(q).slice(0, 10);
    searchPanel.replaceChildren(cloneTpl('tpl-search'));
    searchPanel.querySelector('.sp-title').textContent =
      `全书搜索 · ${visible.length + future.length} 条命中`;
    const rowsHost = searchPanel.querySelector('.sp-rows');
    if (visible.length || future.length) searchPanel.querySelector('.sp-empty').remove();
    visible.forEach(x => {
      const row = tplEl('tpl-sp-row');
      row.dataset.spId = x.id;
      row.dataset.spKind = x.kind;
      row.querySelector('.sp-kind').textContent = x.kind;
      row.querySelector('.sp-name').textContent = x.name;
      const descEl = row.querySelector('.sp-desc');
      descEl.textContent = (x.desc || '').slice(0, 90);
      const badge = textSafetyBadge(x.badgeItem);
      if (badge) descEl.append(badge);
      rowsHost.append(row);
    });
    future.forEach(x => {
      const row = tplEl('tpl-sp-locked');
      row.querySelector('.sp-kind').textContent = x.kind;
      row.querySelector('.sp-name').textContent = `第 ${x.first} 章后解锁`;
      rowsHost.append(row);
    });
    searchPanel.hidden = false;
    searchPanel.querySelectorAll('[data-sp-id]').forEach(el => {
      el.addEventListener('click', () => {
        const item = visible.find(x => x.id === el.dataset.spId && x.kind === el.dataset.spKind);
        searchResultClick(item);
      });
    });
  }
  if (searchInput && searchPanel) {
    searchInput.addEventListener('input', e => doSearch(e.target.value));
    searchInput.addEventListener('keydown', e => {
      if (e.key === 'Escape') { searchInput.value = ''; hideSearch(); searchInput.blur(); }
      if (e.key === 'Enter') {
        const first = searchPanel.querySelector('.sp-row:not(.sp-locked)');
        if (first) first.click();
      }
    });
    document.addEventListener('click', e => {
      if (!searchPanel.contains(e.target) && e.target !== searchInput) hideSearch();
    });
  }

  /* ================= 图例 ================= */
  /** 图例随进度重画：阵营集合与「无关系连线」的人数都会变 */
  function renderLegend() {
    const legend = document.getElementById('legend');
    legend.replaceChildren();
    const types = cloneTpl('tpl-legend-types');
    const iconHosts = types.querySelectorAll('.legend-icon');
    ['character', 'org', 'item', 'creature'].forEach((t, i) => {
      const ic = entityIcon(t);
      if (ic) iconHosts[i].append(ic);
    });
    legend.append(types);

    const relFrag = cloneTpl('tpl-legend-rel');
    const relHost = relFrag.querySelector('.rel-legend');
    Object.keys(REL_STYLE).forEach(k => {
      const st = REL_STYLE[k];
      const style = st.dash.length ? (st.dash[0] <= 2 ? 'dotted' : 'dashed') : 'solid';
      const item = tplEl('tpl-legend-rel-item');
      const i = item.querySelector('i');
      i.style.borderTopColor = st.color;
      i.style.borderTopStyle = style;
      item.querySelector('.legend-rel-name').textContent = REL_CN[k];
      relHost.append(item);
    });
    legend.append(relFrag);

    [...new Set(D.entities.map(e => e.group))].forEach(g => {
      const item = tplEl('tpl-legend-group');
      item.querySelector('i').style.background = GROUP_COLOR[g] || '#999';
      item.querySelector('.legend-group-name').textContent = g;
      legend.append(item);
    });
    if (isolatedCount) {
      const el = tplEl('tpl-legend-isolated');
      el.textContent = `另有 ${isolatedCount} 个角色无关系连线（见百科）`;
      legend.append(el);
    }
  }
  renderLegend();
  const legendToggle = document.getElementById('legendToggle');
  const legendEl = document.getElementById('legend');
  if (legendToggle && legendEl) {
    legendToggle.addEventListener('click', () => {
      const open = legendEl.classList.toggle('mobile-open');
      legendToggle.setAttribute('aria-expanded', String(open));
      legendToggle.textContent = open ? '收起图例' : '图例';
    });
  }

  /* ================= 启动 ================= */
  if (location.search.includes('debug=1')) {
    const d = document.createElement('div');
    d.style.cssText = 'position:fixed;left:8px;bottom:8px;z-index:99;background:#fff;border:1px solid #ccc;padding:6px 10px;font:11px monospace;white-space:pre';
    document.body.appendChild(d);
    setInterval(() => {
      const r = canvas.parentElement.getBoundingClientRect();
      let minX = 1e9, minY = 1e9, maxX = -1e9, maxY = -1e9;
      nodes.forEach(n => { minX = Math.min(minX, n.x); maxX = Math.max(maxX, n.x); minY = Math.min(minY, n.y); maxY = Math.max(maxY, n.y); });
      d.textContent = `W=${W|0} H=${H|0} dpr=${DPR} parent=${r.width|0}x${r.height|0}\nview k=${view.k.toFixed(3)} x=${view.x|0} y=${view.y|0}\nnodes ${nodes.length} bbox x[${minX|0},${maxX|0}] y[${minY|0},${maxY|0}]\translated center=(${((minX+maxX)/2*view.k+view.x)|0},${((minY+maxY)/2*view.k+view.y)|0})\ndoc ${document.documentElement.scrollWidth}x${document.documentElement.scrollHeight} inner ${innerWidth}x${innerHeight}`;
    }, 400);
    // 只读调试桥，供浏览器验收脚本读取布局与相机（与 window.__atlasMap 对齐）
    window.__atlasGraph = {
      nodes: () => nodes.map(n => ({ id: n.id, x: n.x, y: n.y, r: n.r })),
      view: () => ({ ...view }),
      screenOf: id => {
        const n = nodeById.get(id);
        return n ? toScreen(n) : null;
      }
    };
  }

  window.addEventListener('resize', resize);
  resize();
  updateGraphTools();
  renderWiki();
  const bootQuery = new URLSearchParams(location.search);
  let bootZoomPending = Number(bootQuery.get('zoom'));
  if (!Number.isFinite(bootZoomPending) || bootZoomPending <= 0) bootZoomPending = 0;
  if (bootQuery.get('edit') === '1') mapEditMode = true;
  if (bootQuery.get('slice')) mapSlice = bootQuery.get('slice');
  setView(readViewParam());
  requestAnimationFrame(loop);
  for (let i = 0; i < 900; i++) tick();
  spreadLayoutAspect();
  normalizeLayoutScale();
  fitView();
  alpha = 0.03;

})();
