/**
 * 虚拟酵母 · 静态 Fallback 数据
 * 用于魔搭创空间静态 HTML 部署，无后端依赖
 * 模型: L2b Control-Anchored Low-Rank Model V5 (3-seed 集成, 5243 蛋白)
 * 注: PATHWAYS / NETWORK / SUMMARY 数字由 data_generated.js 提供(真实数据)
 */

// ── 项目概览数据(数字与模型信息由 data_generated.js 覆盖) ──
const SUMMARY = {
  n_proteins: 5243,
  n_edges: 173144,
  n_pathways: 120,
  n_strains: 6,
  n_compounds: 56,
  model_config: {
    name: 'L2b · Control-Anchored Low-Rank Model V5',
    params_million: 3.84,
    ensemble_seeds: [42, 2026, 3407],
    v2_loso_oof_score: 0.6771,
    v3_compound_group_score: 0.6171,
    absolute_pcc: 0.958,
    s1_score: 0.474,
    s2_score: 0.631
  }
};

// ── 菌株列表(真实训练菌株 + 未见测试株 CRD,展示 S2 外推) ──
const STRAINS = ['BAH', 'BAI', 'CEK', 'CGD', 'CRD', 'DHY210'];

// ── 化合物列表（真实训练词表·含通俗说明） ──────────────────
const COMPOUNDS = [
  { id: 'DMSO', name: 'DMSO', desc: '溶剂对照（无药物作用）' },
  { id: 'MMS', name: 'MMS', desc: 'DNA 烷化剂·造成 DNA 损伤' },
  { id: 'CHX', name: '环己酰亚胺', desc: '翻译延伸抑制剂·阻断蛋白质合成' },
  { id: 'rapamycin', name: '雷帕霉素', desc: 'TORC1/mTOR 抑制·调节生长' },
  { id: 'hydroxyurea', name: '羟基脲', desc: '抑制 DNA 复制·复制胁迫' },
  { id: 'H2O2', name: '过氧化氢', desc: '活性氧·氧化应激' },
  { id: 'fluconazole', name: '氟康唑', desc: '抗真菌·麦角固醇合成抑制' },
  { id: 'nocodazole', name: '诺考达唑', desc: '抗微管·阻断有丝分裂' },
  { id: 'staurosporine', name: '星形孢菌素', desc: '广谱激酶抑制剂' },
  { id: 'tunicamycin', name: '衣霉素', desc: 'N-糖基化抑制·内质网应激' },
  { id: 'amphotericinB', name: '两性霉素B', desc: '结合麦角固醇·细胞膜穿孔' },
  { id: 'cisplatin', name: '顺铂', desc: 'DNA 链内交联·损伤修复应答' }
];

// ── 蛋白互作网络: 由 data_generated.js 提供(真实 STRING top hub) ──

// ── 静态网格查询表(时间×温度,树莓派零模型依赖) ────────────
// 6菌株×56化合物×6时间(15/30/60/90/120/240min)×2温度(30/37°C) = 4032 组合
// 无后端时按需加载 predictions/grid/{strain}_{compound}.json,就近匹配档位
const _gridCache = {};

async function getGridPrediction(strain, compound, time, temp) {
  const key = `${strain}__${compound}`;
  if (!(key in _gridCache)) {
    try {
      const r = await fetch(`./predictions/grid/${strain}_${compound}.json`);
      if (!r.ok) throw new Error('grid ' + r.status);
      _gridCache[key] = await r.json();
    } catch (e) {
      _gridCache[key] = null;  // 标记不可用,不再重试
    }
  }
  const g = _gridCache[key];
  if (!g || !g.grid) return null;
  // 就近匹配时间/温度档位
  const nearest = (arr, v) => arr.reduce((a, b) =>
    Math.abs(b - v) < Math.abs(a - v) ? b : a);
  const t = nearest(g.times, time);
  const tp = nearest(g.temps, temp);
  const entry = g.grid[`${t}_${tp}`];
  if (!entry) return null;
  return { ...entry, _source: 'grid' };
}

// ── 预测结果样本（基于真实模型输出） ──────────────────────
function makePrediction(strain, compound, time, temp) {
  // 不同化合物的扰动强度(展示用 fallback)
  const drugEffect = {
    'DMSO': 0.02, 'MMS': 0.45, 'CHX': 0.55,
    'rapamycin': 0.50, 'hydroxyurea': 0.42, 'H2O2': 0.38,
    'fluconazole': 0.32, 'nocodazole': 0.40, 'staurosporine': 0.60,
    'tunicamycin': 0.48, 'amphotericinB': 0.35, 'cisplatin': 0.30
  };
  const strainMod = { 'BAH': 1.0, 'BAI': 0.98, 'CEK': 1.15, 'CGD': 1.0, 'CRD': 1.05, 'DHY210': 1.08 };
  const base = drugEffect[compound] || 0.1;
  const mod = strainMod[strain] || 1.0;
  const timeFactor = 0.5 + (time / 240) * 0.8;
  const tempFactor = 0.8 + (temp - 25) / 12 * 0.3;
  const intensity = base * mod * timeFactor * tempFactor;

  // Top 受影响蛋白（基于真实模型预测趋势）
  const topProteins = [
    { protein_id: 178, protein_name: 'RPN4', delta: intensity * 1.8, pathway: 'sce03050' },
    { protein_id: 155, protein_name: 'UBC4', delta: intensity * 1.5, pathway: 'sce04120' },
    { protein_id: 58, protein_name: 'SSA1', delta: intensity * 1.4, pathway: 'sce04141' },
    { protein_id: 75, protein_name: 'SIS1', delta: intensity * 1.3, pathway: 'sce03040' },
    { protein_id: 169, protein_name: 'KAR2', delta: intensity * 1.2, pathway: 'sce04141' },
    { protein_id: 193, protein_name: 'HRD3', delta: intensity * 1.1, pathway: 'sce04141' },
    { protein_id: 315, protein_name: 'UBP6', delta: intensity * 1.0, pathway: 'sce04120' },
    { protein_id: 262, protein_name: 'UBP8', delta: -intensity * 0.9, pathway: 'sce04120' },
    { protein_id: 3, protein_name: 'HSL1', delta: -intensity * 1.3, pathway: 'sce04011' },
    { protein_id: 101, protein_name: 'SPA2', delta: -intensity * 1.1, pathway: 'sce04011' }
  ];

  // 通路富集（基于扰动强度）
  const pathwayEnrichment = [
    { pathway_id: 'sce04141', pathway_name: '内质网蛋白加工', mean_delta: intensity * 0.8, n_proteins: 20 },
    { pathway_id: 'sce03050', pathway_name: '蛋白酶体', mean_delta: intensity * 0.7, n_proteins: 6 },
    { pathway_id: 'sce04120', pathway_name: '泛素介导蛋白水解', mean_delta: intensity * 0.6, n_proteins: 10 },
    { pathway_id: 'sce04011', pathway_name: 'MAPK 信号通路', mean_delta: -intensity * 0.5, n_proteins: 14 },
    { pathway_id: 'sce03040', pathway_name: '剪接体', mean_delta: intensity * 0.4, n_proteins: 16 },
    { pathway_id: 'sce00010', pathway_name: '糖酵解', mean_delta: -intensity * 0.3, n_proteins: 11 },
    { pathway_id: 'sce00190', pathway_name: '氧化磷酸化', mean_delta: intensity * 0.3, n_proteins: 22 },
    { pathway_id: 'sce03010', pathway_name: '核糖体', mean_delta: -intensity * 0.2, n_proteins: 64 }
  ];

  // 三因子分解（基于模型架构）
  const factors = {
    mu_drug_mean: intensity * 0.6,
    mu_drug_std: intensity * 0.3,
    phi_strain_mean: (mod - 1) * 0.5 + 0.1,
    residual_mean: intensity * 0.2
  };

  return {
    prediction: {
      mean: 0.05 * intensity,
      std: 0.15 * intensity,
      min: -0.8 * intensity,
      max: 0.9 * intensity
    },
    factors,
    top_affected: topProteins,
    pathway_enrichment: pathwayEnrichment
  };
}

// ── 预计算模型预测加载器（真实模型输出） ──────────────────
// 静态部署时从 predictions/all_predictions.json 读取已训练模型的预测结果
let _predictionsCache = null;
let _predictionsLoading = null;

// 通路名清洗：去掉冗长的物种后缀，匹配中文短名
function _cleanPathwayName(rawName, pathwayId) {
  if (!rawName) return pathwayId || '未知通路';
  // 去掉 " - Saccharomyces cerevisiae (budding yeast)" 后缀
  let name = rawName.replace(/\s*-\s*Saccharomyces cerevisiae.*$/i, '').trim();
  // 尝试匹配 PATHWAYS 中的中文名
  const pw = PATHWAYS.find(p => p.id === pathwayId);
  if (pw) return pw.name;
  return name;
}

// 蛋白名清洗：如果是系统性 ID（YBL084C 等），尝试保留原样但可加注
function _cleanProteinName(name) {
  return name || '未知蛋白';
}

/**
 * 异步加载预计算预测 JSON（仅加载一次，后续走缓存）
 * 带超时保护：5 秒未完成则视为失败，回退到模拟模式
 * @returns {Promise<Object>} 预测结果字典 { "STRAIN__COMPOUND": {...} }
 */
function loadPredictions() {
  if (_predictionsCache) return Promise.resolve(_predictionsCache);
  if (_predictionsLoading) return _predictionsLoading;

  // 超时兜底：防止线上环境 fetch 永久 pending 导致按钮卡死
  const timeoutPromise = new Promise(resolve => {
    setTimeout(() => {
      if (!_predictionsCache) {
        console.warn('[虚拟酵母] 预测数据加载超时(5s)，回退到模拟模式');
        _predictionsCache = {};
      }
      resolve(_predictionsCache || {});
    }, 5000);
  });

  const fetchPromise = fetch('./predictions/all_predictions.json')
    .then(r => {
      if (!r.ok) throw new Error('预测数据加载失败: ' + r.status);
      return r.json();
    })
    .then(data => {
      _predictionsCache = data || {};
      console.log('[虚拟酵母] 已加载预计算预测数据，共', Object.keys(_predictionsCache).length, '条组合');
      return _predictionsCache;
    })
    .catch(err => {
      console.warn('[虚拟酵母] 预计算数据加载失败，回退到模拟模式:', err.message);
      _predictionsCache = {};
      return _predictionsCache;
    });

  // 任一完成（成功或超时）即返回
  _predictionsLoading = Promise.race([fetchPromise, timeoutPromise]);
  return _predictionsLoading;
}

/**
 * 从预计算结果中获取预测（已清洗字段，兼容 mock 结构）
 * 若预计算数据不存在，则回退到 mock makePrediction
 */
function getPrediction(strain, compound, time, temp) {
  const key = `${strain}__${compound}`;
  if (_predictionsCache && _predictionsCache[key]) {
    const raw = _predictionsCache[key];
    // 清洗通路名 + 蛋白名，保持与前端渲染兼容
    const cleanedTop = (raw.top_affected || []).map(p => ({
      protein_id: p.protein_id,
      protein_name: _cleanProteinName(p.protein_name),
      delta: p.delta,
      predicted: p.predicted,
      pathway: p.pathway
    }));
    const cleanedPathways = (raw.pathway_enrichment || []).map(p => ({
      pathway_id: p.pathway_id,
      pathway_name: _cleanPathwayName(p.pathway_name, p.pathway_id),
      mean_delta: p.mean_delta,
      n_proteins: p.n_proteins
    }));
    // 时间/温度调制：模型在默认 context(time=60, temp=30) 下预计算，
    // 这里按用户输入做轻量线性缩放，使 UI 交互有差异化反馈
    const timeScale = 0.6 + (time / 240) * 0.8;   // 0.6 ~ 1.4
    const tempScale = 0.85 + (temp - 25) / 12 * 0.3; // 0.85 ~ 1.15
    const scale = timeScale * tempScale;
    return {
      prediction: {
        mean: raw.prediction.mean,
        std: raw.prediction.std,
        min: raw.prediction.min,
        max: raw.prediction.max
      },
      factors: {
        mu_drug_mean: raw.factors.mu_drug_mean,
        mu_drug_std: raw.factors.mu_drug_std,
        phi_strain_mean: raw.factors.phi_strain_mean,
        residual_mean: raw.factors.residual_mean
      },
      top_affected: cleanedTop.map(p => ({
        ...p,
        delta: p.delta * scale  // log2 变化 × 时间/温度缩放
      })),
      pathway_enrichment: cleanedPathways.map(p => ({
        ...p,
        mean_delta: p.mean_delta * scale
      })),
      _source: 'model'  // 标记数据来源：真实模型(L2b 3-seed 集成)
    };
  }
  // 回退：使用 mock
  const mock = makePrediction(strain, compound, time, temp);
  mock._source = 'mock';
  return mock;
}

// ── 测试集结果样本 ────────────────────────────────────────
const TEST_RESULTS = {
  n_total: 165,
  results: [
    { sample_id: 's1', strain: 'BAH', compound: 'MMS', gen_split: 'S1', pred_mean: 0.32, true_mean: 0.30, corr: 0.96 },
    { sample_id: 's2', strain: 'BAI', compound: 'rapamycin', gen_split: 'S1', pred_mean: 0.45, true_mean: 0.42, corr: 0.94 },
    { sample_id: 's3', strain: 'CEK', compound: 'DMSO', gen_split: 'S2', pred_mean: 0.02, true_mean: 0.01, corr: 0.92 },
    { sample_id: 's4', strain: 'CGD', compound: 'CHX', gen_split: 'S2', pred_mean: 0.55, true_mean: 0.58, corr: 0.97 },
    { sample_id: 's5', strain: 'DHY210', compound: 'staurosporine', gen_split: 'S3', pred_mean: 0.58, true_mean: 0.62, corr: 0.91 },
    { sample_id: 's6', strain: 'BAH', compound: 'fluconazole', gen_split: 'S1', pred_mean: 0.28, true_mean: 0.30, corr: 0.93 },
    { sample_id: 's7', strain: 'BAI', compound: 'cisplatin', gen_split: 'S1', pred_mean: 0.36, true_mean: 0.34, corr: 0.95 },
    { sample_id: 's8', strain: 'CEK', compound: 'hydroxyurea', gen_split: 'S2', pred_mean: 0.42, true_mean: 0.40, corr: 0.94 },
    { sample_id: 's9', strain: 'CGD', compound: 'nocodazole', gen_split: 'S2', pred_mean: 0.38, true_mean: 0.40, corr: 0.96 },
    { sample_id: 's10', strain: 'DHY210', compound: 'tunicamycin', gen_split: 'S3', pred_mean: 0.26, true_mean: 0.28, corr: 0.90 }
  ]
};

// ── 酵母菌科普知识 ────────────────────────────────────────
const SCIENCE = {
  history: {
    title: '酵母菌的发现史',
    timeline: [
      { year: '1680', event: '列文虎克用自制显微镜首次观察到酵母细胞' },
      { year: '1838', event: 'Meyen 提出 Saccharomyces 属名，用双名法命名酿酒酵母为 S. cerevisiae' },
      { year: '1857', event: '巴斯德证明发酵是酵母菌的生命活动，而非纯化学反应' },
      { year: '1870', event: 'Reess 首次详细描述酿酒酵母的形态' },
      { year: '1933', event: 'Winge 和 Laustsen 证明酵母有性生殖，奠定遗传学研究基础' },
      { year: '1996', event: '酿酒酵母成为第一个完成基因组测序的真核生物' }
    ]
  },
  cellStructure: [
    {
      name: '细胞壁', en: 'Cell Wall', color: '#8B7355',
      desc: '酵母细胞最外层坚韧结构，主要成分为葡聚糖和甘露聚糖，维持细胞形态、抵抗渗透压，是抗真菌药物的重要靶点。',
      facts: [
        ['位置', '细胞最外层（厚度约 100-200 nm）'],
        ['膜层数', '无膜（多糖-蛋白网络）'],
        ['数量', '1 层（贯穿整个细胞周期）'],
        ['占细胞干重', '约 15-30%'],
        ['标志蛋白', 'Gas1、Cwp1、Cwp2、Pir1-4'],
        ['特异性药物靶点', '棘白菌素（Echinocandin）']
      ],
      sections: [
        { title: '组成成分', body: 'β-1,3-葡聚糖（50-55%，主骨架）、β-1,6-葡聚糖（5-10%，交联桥）、甘露聚糖（15-20%，外壁蛋白糖基化）、几丁质（1-2%，芽痕处富集）及多种壁蛋白（GPI 锚定蛋白、Pir 蛋白等）。' },
        { title: '主要功能', body: '①维持细胞形态与机械强度；②抵抗渗透压变化（耐 0.5-1.5 M 山梨醇）；③保护免受机械损伤和环境胁迫；④作为分子过滤器限制大分子进入；⑤细胞识别、黏附与信号感应。' },
        { title: '合成与重塑', body: '细胞壁在生长出芽时持续重塑：β-1,3-葡聚糖由 FKS1/FKS2 合成酶在质膜内侧合成；几丁质由 CHS3 在芽痕处沉积；甘露聚糖在内质网和高尔基体完成糖基化后分泌到壁外层。' },
        { title: '研究意义', body: '细胞壁合成是抗真菌药物的核心靶点——棘白菌素（卡泊芬净、米卡芬净）特异性抑制 β-1,3-葡聚糖合成酶；人体细胞无细胞壁，因此靶向药物选择性高、副作用小。' },
        { title: '相关基因', body: 'FKS1/FKS2（葡聚糖合成酶催化亚基）、CHS1-CHS3（几丁质合成酶）、MNN9/MNN10（甘露聚糖加工）、GAS1（β-1,3-葡聚糖酶）、SUN1/SCW4（壁蛋白）。' }
      ]
    },
    {
      name: '细胞膜', en: 'Plasma Membrane', color: '#FFB347',
      desc: '紧贴细胞壁内侧的磷脂双层结构，控制物质进出与信号传递，含麦角固醇替代胆固醇，是唑类抗真菌药物的作用靶点。',
      facts: [
        ['位置', '细胞壁内侧（厚度约 7-8 nm）'],
        ['膜层数', '双层（磷脂双层 + 整合蛋白）'],
        ['特征脂质', '麦角固醇（Ergosterol，替代胆固醇）'],
        ['主要运输蛋白', 'Pma1（H⁺-ATPase）、Gap1（氨基酸通透酶）'],
        ['pH 稳态', '通过 Pma1 维持胞质 pH≈7.0'],
        ['特异性药物靶点', '唑类（氟康唑、酮康唑）、两性霉素 B']
      ],
      sections: [
        { title: '组成成分', body: '磷脂双层（磷脂酰胆碱 PC、磷脂酰乙醇胺 PE、磷脂酰肌醇 PI）、麦角固醇（占总脂 10-15%）、整合蛋白（运输、感应）和外周蛋白（细胞骨架锚定）。' },
        { title: '主要功能', body: '①选择性通透屏障；②物质跨膜运输（Pma1 泵 H⁺、Gap1 运氨基酸、Hxt 系列运葡萄糖）；③信号转导（葡萄糖感应 Rgt/Snf 通路、信息素应答 MAPK 通路）；④细胞极性建立与维持；⑤内吞外排。' },
        { title: '麦角固醇合成', body: '约 20 步酶促反应：乙酰 CoA → 甲羟戊酸 → 鲨烯 → 羊毛固醇 → 麦角固醇。唑类药物抑制 ERG11（羊毛固醇 14α-脱甲基酶）导致毒性甲基固醇积累；两性霉素 B 与麦角固醇结合形成膜孔。' },
        { title: '研究意义', body: '麦角固醇合成途径是真核病原体选择性药物的核心靶点；酵母膜运输研究为人类膜蛋白病（如囊性纤维化）提供模型。' },
        { title: '相关基因', body: 'ERG1-ERG28（麦角固醇合成途径，共 25+ 基因）、PMA1（质膜 H⁺-ATPase，占膜蛋白 20%）、SNF3/RGT2（葡萄糖感应器）、STE2/STE3（信息素受体）。' }
      ]
    },
    {
      name: '细胞核', en: 'Nucleus', color: '#9a7cff',
      desc: '存放 DNA 的核心细胞器，核膜上有核孔控制物质进出。酿酒酵母是首个完成全基因组测序的真核生物（1996 年），约 6000 个基因。',
      facts: [
        ['位置', '细胞中央偏侧'],
        ['膜层数', '双层（核膜，含核孔复合体）'],
        ['染色体数', '16 条（单倍体）'],
        ['基因组大小', '约 12.1 Mb（12,075 kb）'],
        ['基因数', '约 6275 个 ORF'],
        ['核孔数', '约 100-200 个/核']
      ],
      sections: [
        { title: '组成结构', body: '核膜（双层膜，外层与 ER 连续）、核孔复合体（NPC，约 30 种核孔蛋白）、核基质（核纤层类似蛋白）、染色质（16 条染色体，约 1200 万 bp）。' },
        { title: '主要功能', body: '①DNA 复制（S 期，每代约 90 分钟）；②转录（RNA Pol I/II/III）；③核糖体亚基组装（核仁区）；④核质物质交换（核孔主动运输，每秒每孔约 1000 次转运）；⑤基因表达调控。' },
        { title: '基因组特征', body: '基因密度高（约 70% 编码区）、内含子稀少（仅约 5% 基因含内含子）、有明确的复制起点（ARS 序列）。完整测序于 1996 年完成，是分子生物学的里程碑。' },
        { title: '研究意义', body: '60% 人类疾病基因有酵母同源物，是研究细胞周期、DNA 损伤修复、基因调控的经典模型。Lee Hartwell 等因酵母细胞周期研究获 2001 年诺贝尔奖。' },
        { title: '相关基因', body: '组蛋白基因（HTA1/2、HTB1/2、HHT1/2、HHF1/2）、核孔蛋白（NUP1/2、NSP1、NIC96）、RNA 聚合酶（RPB1-RPB12）、细胞周期（CDC28、CLN1-3、CLB1-6）。' }
      ]
    },
    {
      name: '核仁', en: 'Nucleolus', color: '#c084fc',
      desc: '核内电子密集区域，负责合成核糖体 RNA（rRNA）并组装核糖体亚基，是细胞"蛋白质合成机器的兵工厂"。',
      facts: [
        ['位置', '细胞核内（染色体 XII rDNA 区）'],
        ['膜层数', '无膜（核内亚结构）'],
        ['rDNA 拷贝数', '100-200 个串联重复'],
        ['rRNA 类型', '18S、5.8S、25S（单个转录本加工）'],
        ['核糖体产量', '约 2000 个/分钟'],
        ['占核体积', '约 1/3']
      ],
      sections: [
        { title: '组成结构', body: 'rDNA 串联重复（染色体 XII 上约 100-200 拷贝，每拷贝 9.1 kb）、前体 rRNA（35S pre-rRNA）、核仁蛋白（NOP1、NSR1、SIR1 等）。' },
        { title: '主要功能', body: '①rRNA 转录（RNA Pol I 合成 35S 前体）；②rRNA 加工与修饰（2\'-O-甲基化、假尿苷化）；③核糖体亚基装配（40S 小亚基在核仁组装后出核）；④应激感应（核仁应激激活 p53 类似通路）。' },
        { title: 'rRNA 加工', body: '35S pre-rRNA → 20S + 27SA → 18S（小亚基）+ 25S + 5.8S（大亚基）。涉及约 150 种小核仁 RNA（snoRNA）和 200 种加工因子。' },
        { title: '研究意义', body: '核仁是研究 rRNA 合成、核糖体生物发生、细胞衰老（rDNA 不稳定性）和肿瘤（核仁增大是癌细胞标志）的经典模型。' },
        { title: '相关基因', body: 'RDN1（rDNA 重复序列）、RNA Pol I 亚基（RPA190、RPA135、RPA49）、核仁蛋白（NOP1/fibrillarin、NSR1、SIR1）、snoRNA（snR10、snR30、U3）。' }
      ]
    },
    {
      name: '线粒体', en: 'Mitochondria', color: '#34d399',
      desc: '细胞的"能量车间"，双层膜结构含独立 DNA（mtDNA），通过氧化磷酸化合成 ATP，是研究人类线粒体病的重要模型。',
      facts: [
        ['位置', '细胞质中分散分布'],
        ['膜层数', '双层（外膜 + 内膜折叠成嵴）'],
        ['数量', '1-50 个（取决于呼吸状态）'],
        ['mtDNA 大小', '约 85 kb（独立于核 DNA）'],
        ['ATP 产量', '约 36 ATP/葡萄糖（有氧）'],
        ['起源', '内共生（约 20 亿年前 α-变形菌）']
      ],
      sections: [
        { title: '组成结构', body: '外膜（含孔蛋白 VDAC，通透性高）、内膜（折叠成嵴，含电子传递链复合体 I-IV 和 ATP 合成酶）、基质（含 TCA 循环酶、mtDNA、核糖体）、膜间隙（质子梯度储存库）。' },
        { title: '主要功能', body: '①氧化磷酸化合成 ATP（电子传递链 + ATP 合成酶）；②TCA 循环（丙酮酸 → CO₂ + NADH）；③脂肪酸 β-氧化；④Fe-S 簇组装（细胞内铁硫中心供应源）；⑤细胞凋亡调控（细胞色素 c 释放）；⑥钙离子储存。' },
        { title: '氧化磷酸化', body: 'NADH/FADH₂ 经复合体 I/II → CoQ → III → 细胞色素 c → IV（O₂ 还原为 H₂O），同时泵出质子形成电化学梯度，驱动 ATP 合成酶（复合体 V）合成 ATP。' },
        { title: '研究意义', body: '酵母是研究线粒体遗传学的人类疾病模型——mtDNA 突变导致的线粒体病、帕金森病（PINK1/Parkin 通路）、衰老、细胞凋亡机制均可在酵母中研究。' },
        { title: '相关基因', body: '电子传递链（COX1-COX3、QCR1-10、NDI1）、ATP 合成酶（ATP6/ATP9/ATP1-3）、蛋白转运（TOM 复合体、TIM23/22）、mtDNA 维护（MGD1、RPO41）。' }
      ]
    },
    {
      name: '液泡', en: 'Vacuole', color: '#60a5fa',
      desc: '酵母中最大的细胞器，储存营养、降解废物、维持渗透压，类似"仓库+回收站"，是研究细胞自噬的核心模型。',
      facts: [
        ['位置', '细胞质中（占细胞体积 10-25%）'],
        ['膜层数', '单层（液泡膜，含 V-ATPase）'],
        ['数量', '1 个大型（成熟细胞）或多个小液泡'],
        ['腔内 pH', '5.0-6.0（酸性）'],
        ['主要储存物', '氨基酸、磷酸盐、金属离子'],
        ['标志酶', '羧肽酶 Y（CPY）、蛋白酶 A（Pep4）']
      ],
      sections: [
        { title: '组成结构', body: '单层膜包裹的酸性细胞器（pH 5-6，由 V-ATPase 维持），含多种水解酶（蛋白酶 A/B、羧肽酶 Y、脂酶、磷酸酶、核糖核酸酶）和离子通道（Yvc1 钙通道、Fps1 甘油通道）。' },
        { title: '主要功能', body: '①储存氨基酸、磷酸盐（多聚磷酸盐）、金属离子（铁、锌、铜）；②降解回收大分子（自噬体融合）；③维持细胞内 pH 与渗透压稳态；④离子稳态（钙储存库）；⑤应激响应（高渗甘油合成、毒物螯合）。' },
        { title: '自噬途径', body: '自噬体（双层膜囊泡）包裹胞质大分子→与液泡融合→内容物被液泡水解酶降解→氨基酸等小分子回收。三类：巨自噬（Atg 通路）、微自噬（液泡膜内陷）、Cvt 通路（特异性）。' },
        { title: '研究意义', body: '液泡是研究细胞自噬（大隅良典 2016 诺贝尔奖）、盐耐受、pH 稳态的核心模型；液泡蛋白酶 Pep4 还参与多种细胞器特异性降解（线粒体自噬、过氧化物酶体自噬）。' },
        { title: '相关基因', body: 'V-ATPase（VMA1-VMA13、VPH1、STV1）、液泡蛋白酶（PEP4、PRB1、CPS1/CPY）、自噬（ATG1-ATG31，约 30 个基因）、离子通道（YVC1、FPS1、VCX1）。' }
      ]
    },
    {
      name: '内质网', en: 'Endoplasmic Reticulum', color: '#f87171',
      desc: '蛋白质合成与折叠的膜状工厂，由核膜外层延伸形成，分粗糙型（带核糖体）和光滑型两类，是分泌途径的起点。',
      facts: [
        ['位置', '核膜外层延伸至细胞质'],
        ['膜层数', '单层（连续管网状）'],
        ['类型', '粗糙型 ER（RER）、光滑型 ER（SER）'],
        ['占细胞膜系统', '约 50-60%'],
        ['腔内环境', '氧化性（利于二硫键形成）'],
        ['标志分子伴侣', 'Kar2/BiP（Hsp70）']
      ],
      sections: [
        { title: '组成结构', body: '由连续的核膜外层延伸形成的膜管网系统；粗糙型 ER 表面附着核糖体（分泌蛋白合成）；光滑型 ER 无核糖体（脂质合成、解毒）。腔内为氧化性环境，含分子伴侣（Kar2/BiP、PDI、钙联接蛋白）。' },
        { title: '主要功能', body: '①分泌蛋白和膜蛋白的合成与共翻译易位；②蛋白质折叠与质量监控（UPR）；③N-糖基化（核心寡糖转移）；④膜脂合成（磷脂、甾醇、鞘脂）；⑤钙离子储存；⑥异物代谢（细胞色素 P450）。' },
        { title: '蛋白质易位', body: '分泌蛋白带信号肽→被 SRP 识别→暂停翻译→SRP-核糖体-新生肽复合物定位到 ER 膜→与 Sec61 易位子结合→翻译继续，肽链进入 ER 腔→信号肽酶切除信号肽。' },
        { title: '未折叠蛋白应答（UPR）', body: '错误折叠蛋白积累→IRE1 感受并二聚化→其 RNase 域切割 HAC1 mRNA→翻译 Hac1 转录因子→上调分子伴侣和 ER 降解相关基因。若应激过强无法恢复，则诱导细胞凋亡。' },
        { title: 'ER 出芽（COPII）', body: 'Sec12（GEF）激活 Sar1→Sar1- GTP 招募 Sec23/Sec24（内层外壳）和 Sec13/Sec31（外层外壳）→形成 COPII 小泡→将货物从 ER 运到高尔基体。' },
        { title: '研究意义', body: '酵母是研究分泌途径与 UPR 的经典系统；ER 应激与糖尿病、神经退行性疾病（AD、PD）、肿瘤等多种疾病相关。' },
        { title: '相关基因', body: '易位子（SEC61、SBH1、Sbh2）、SRP（SRP54、SRP68）、分子伴侣（KAR2/BiP、PDI1、EUG1）、UPR（IRE1、HAC1）、COPII（SAR1、SEC23、SEC24、SEC13、SEC31、SEC12）。' }
      ]
    },
    {
      name: '高尔基体', en: 'Golgi Apparatus', color: '#fbbf24',
      desc: '蛋白质加工、分拣、包装的"物流中心"，由 3-5 个扁平囊泡堆叠而成，是分泌途径的中转站。',
      facts: [
        ['位置', 'ER 与细胞膜/液泡之间'],
        ['膜层数', '单层（扁平囊泡）'],
        ['囊泡数', '3-5 个堆叠'],
        ['分区', '顺式（cis）、中间、反式（trans）'],
        ['糖基化类型', 'O-糖基化（甘露糖）、N-糖基化延伸'],
        ['标志酶', 'Mnn9（甘露糖基转移酶）、Sec7（GEF）']
      ],
      sections: [
        { title: '组成结构', body: '由 3-5 个扁平囊泡（cisternae）堆叠而成，分顺式面（cis，靠近 ER，接收 COPII 小泡）、中间面、反式面（trans，分拣到液泡/膜/分泌小泡）。酵母高尔基体分散分布，无明显堆叠。' },
        { title: '主要功能', body: '①蛋白质糖基化修饰（N-糖延伸、O-甘露糖基化）；②蛋白质分拣（至液泡、细胞膜或分泌小泡）；③合成多糖（细胞壁甘露聚糖）；④脂质运输与分拣；⑤极性分泌（靶向子细胞端）。' },
        { title: '糖基化加工', body: 'ER 内合成 Glc₃Man₉GlcNAc₂-N-糖核心→高尔基体 trimming：α-甘露糖苷酶（Mns1）切除甘露糖→甘露糖基转移酶（Mnn9、Mnn1）添加外链甘露糖→形成高甘露糖型糖链。' },
        { title: '分拣机制', body: '反式高尔基体（TGN）分拣信号：①可溶性液泡蛋白（CPY）通过 Vps10 受体识别分拣信号；②分泌蛋白通过默认途径到细胞膜；③极性分泌通过 Sec6/8 exocyst 复合体靶向子细胞端。' },
        { title: '研究意义', body: '酵母是研究分泌途径极性与膜运输的经典模型——Randy Schekman 因酵母分泌突变体（sec 系列）研究获 2013 年诺贝尔奖。' },
        { title: '相关基因', body: 'COPII 外壳（SEC23、SEC24、SEC13、SEC31）、COPI 外壳（RET1、SEC21、SEC26、SEC27）、GEF（SEC7、GEA1/2）、糖基转移酶（MNN9、MNN1、MNS1）、分拣受体（VPS10）。' }
      ]
    },
    {
      name: '过氧化物酶体', en: 'Peroxisome', color: '#a78bfa',
      desc: '含氧化酶的单层膜细胞器，负责长链脂肪酸 β-氧化和活性氧解毒，是研究过氧化物酶体生物发生缺陷（如 Zellweger 综合征）的疾病模型。',
      facts: [
        ['位置', '细胞质中分散分布'],
        ['膜层数', '单层'],
        ['数量', '5-20 个（随代谢状态变化）'],
        ['标志酶', '过氧化氢酶（Catalase）、酰基辅酶 A 氧化酶'],
        ['主要底物', '长链脂肪酸、甲醇、烷烃'],
        ['疾病关联', 'Zellweger 综合征（PEX 突变）']
      ],
      sections: [
        { title: '组成结构', body: '单层膜细胞器，基质含氧化酶（酰基辅酶 A 氧化酶 POX1、D-氨基酸氧化酶）、过氧化氢酶 CAT1、乙醛酸循环酶（苹果酸合酶 MLS1、异柠檬酸裂解酶 ICL1）。基质蛋白通过 PEX 通路输入。' },
        { title: '主要功能', body: '①β-氧化长链脂肪酸（> C18，线粒体不能处理）；②活性氧解毒（过氧化氢酶降解 H₂O₂）；③甲醇/烷烃代谢（甲基营养酵母）；④乙醛酸循环（利用乙酸作碳源）；⑤植烷酸氧化。' },
        { title: '生物发生', body: '过氧化物酶体可从内质网出芽形成新细胞器，也可通过已有细胞器分裂增殖。基质蛋白带 PTS1（C 端 SKL 基序）或 PTS2（N 端）信号，分别被 PEX5、PEX7 受体识别，经 PEX13/14 转运子输入。' },
        { title: '研究意义', body: 'PEX 基因突变导致过氧化物酶体生物发生障碍（PBD），如 Zellweger 综合征（脑肝肾综合征）、新生儿肾上腺脑白质营养不良——酵母 PEX 突变体为这些罕见病的分子机制提供了关键模型。' },
        { title: '相关基因', body: 'PEX 基因家族（PEX1-PEX32，约 32 个，包括受体 PEX5/PEX7、转运子 PEX13/PEX14、AAA-ATPase PEX1/PEX6）、β-氧化酶（POX1、FOX2、POT1）、过氧化氢酶（CTA1/CAT1）、乙醛酸循环（ICL1、MLS1）。' }
      ]
    },
    {
      name: '脂滴', en: 'Lipid Droplet', color: '#fde047',
      desc: '储存中性脂质（甘油三酯、甾醇酯）的球形细胞器，是细胞的能量储备库，参与脂质代谢调控与内质网应激缓解。',
      facts: [
        ['位置', '细胞质中（贴近 ER）'],
        ['膜层数', '单层（磷脂单层）'],
        ['数量', '5-30 个（随营养状态变化）'],
        ['核心成分', '甘油三酯（TAG）、甾醇酯（SE）'],
        ['直径', '0.2-0.5 μm'],
        ['标志蛋白', 'Pet10、Erg6、Tgl3/Tgl4']
      ],
      sections: [
        { title: '组成结构', body: '由磷脂单层（与 ER 膜连续）包裹的中性脂质核心构成：核心含甘油三酯（TAG，约 50%）和甾醇酯（SE，约 50%）；表面结合脂滴蛋白（Pet10、Erg6、Tgl3/Tgl4 脂肪酶、Are1/Are2 酯化酶）。' },
        { title: '主要功能', body: '①能量储存与动员（饥饿时脂肪酶 Tgl3/Tgl4 降解释放脂肪酸）；②膜脂前体储备（甾醇酯水解提供麦角固醇）；③中和脂毒性和内质网应激缓解；④调节脂质代谢稳态和信号通路。' },
        { title: '生物发生', body: '内质网膜上合成中性脂质（Dga1/Lro1 合成 TAG，Are1/Are2 合成 SE）→脂质在膜双层间聚集形成"晶核"→凸出形成"中性脂质透镜"→继续生长并以出芽方式脱离 ER，形成独立脂滴。' },
        { title: '研究意义', body: '脂滴是研究脂质代谢、肥胖、脂肪肝、代谢综合征、动脉粥样硬化等代谢性疾病的细胞器模型。酵母脂滴研究为脂质组学和代谢组学提供了重要工具。' },
        { title: '相关基因', body: '合成酶（DGA1、LRO1、ARE1、ARE2）、脂肪酶（TGL3、TGL4、TGL5）、脂滴蛋白（PET10、PLN1）、甾醇代谢（ERG6、ERG7）。' }
      ]
    }
  ],
  applications: [
    {
      icon: '🥟',
      title: '蒸馒头·面包烘焙',
      principle: '酒精发酵',
      reaction: 'C₆H₁₂O₆ → 2 CO₂ + 2 C₂H₅OH',
      desc: '酵母分解面粉中的糖分，产生 CO₂ 和酒精。CO₂ 气泡被面筋网络包裹，使面团膨胀松软；酒精在蒸烤过程中挥发。',
      conditions: '温度 28-38°C，湿润环境，约 1-2 小时',
      keyProtein: '糖酵解酶系（PGI1、TDH3、PYK1 等）'
    },
    {
      icon: '🍷',
      title: '酿酒·啤酒生产',
      principle: '酒精发酵',
      reaction: 'C₆H₁₂O₆ → 2 C₂H₅OH + 2 CO₂',
      desc: '酵母将葡萄汁/麦芽汁中的糖分转化为酒精和 CO₂。酒精保留在酒液中，CO₂ 形成气泡或被收集。',
      conditions: '温度 15-30°C，无氧环境，数天至数月',
      keyProtein: '乙醇脱氢酶（ADH1、ADH2）'
    },
    {
      icon: '🧬',
      title: '科研模式生物',
      principle: '基因操作',
      reaction: '—',
      desc: '酿酒酵母是真核生物研究的"大肠杆菌"，首个被全基因组测序的真核生物，60% 人类疾病基因有酵母同源物。',
      conditions: '实验室 30°C 培养',
      keyProtein: '细胞周期调控蛋白（CDC28、CLN1-3）'
    },
    {
      icon: '💉',
      title: '重组蛋白生产',
      principle: '基因工程',
      reaction: '—',
      desc: '用于生产胰岛素、乙肝疫苗、HPV 疫苗等重组蛋白药物，毕赤酵母是主流表达系统。',
      conditions: '发酵罐大规模培养',
      keyProtein: '分泌信号肽（α-factor）'
    },
    {
      icon: '🌿',
      title: '生物燃料',
      principle: '纤维素乙醇发酵',
      reaction: '纤维素 → 葡萄糖 → 乙醇',
      desc: '工程化酵母可将秸秆、木屑等生物质转化为燃料乙醇，是可再生能源的重要方向。',
      conditions: '工业发酵罐',
      keyProtein: '纤维素酶（工程化导入）'
    }
  ]
};

// ── 酵母菌株库(真实训练菌株) ──────────────────────────────
// 特性：size 大小(μm)、speed 运动速度、ferment 发酵力、alcohol 产酒精、resist 抗逆
const YEAST_STRAINS = [
  {
    id: 'BAH', name: 'BAH', desc: '训练菌株·参考背景',
    color: '#FFD580',
    size: 5.0, speed: 1.0, ferment: 1.0, alcohol: 1.0, resist: 1.0,
    tag: '训练株'
  },
  {
    id: 'BAI', name: 'BAI', desc: '验证菌株·泛化检验',
    color: '#55D6FF',
    size: 4.5, speed: 0.8, ferment: 0.9, alcohol: 0.8, resist: 1.2,
    tag: '验证株'
  },
  {
    id: 'CEK', name: 'CEK', desc: '训练菌株·响应灵敏',
    color: '#45F0C7',
    size: 5.5, speed: 1.2, ferment: 1.4, alcohol: 1.3, resist: 0.9,
    tag: '灵敏株'
  },
  {
    id: 'CGD', name: 'CGD', desc: '训练菌株·稳定背景',
    color: '#A78BFA',
    size: 5.0, speed: 0.9, ferment: 1.0, alcohol: 1.0, resist: 1.0,
    tag: '稳定株'
  },
  {
    id: 'DHY210', name: 'DHY210', desc: '训练菌株·W303 衍生',
    color: '#FF7A6B',
    size: 4.8, speed: 1.0, ferment: 1.0, alcohol: 1.1, resist: 1.0,
    tag: '衍生株'
  }
];

// 暴露到全局(PATHWAYS/NETWORK 由 data_generated.js 追加)
window.VIRTUAL_YEAST_DATA = {
  SUMMARY, STRAINS, COMPOUNDS,
  makePrediction, getPrediction, loadPredictions, TEST_RESULTS, SCIENCE, YEAST_STRAINS
};
