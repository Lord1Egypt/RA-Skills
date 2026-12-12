"""
Y-01 虚拟酵母细胞 · Web 版混合推理服务(实时模型 + 静态查询表)
==========================================================
两级引擎,自动降级:
  1) 实时模型(可选): 若安装了 torch+numpy 且存在 models/l2b_seed42.pt,
     自动加载 L2b Control-Anchored Low-Rank Model V5 (seed42, 15.4MB),
     支持任意 菌株(6)×化合物(56)×时间×温度 连续取值实时推理 (~3-8ms)
  2) 静态查询表(默认): 纯 Python 标准库,零依赖部署,
     6菌株×56化合物×6时间×2温度 = 4032 组合离线预计算,就近匹配档位

启动:
  python3 rpi_server.py            # 默认 http://0.0.0.0:7860/
  # 无 torch 时自动使用静态查询表,无需安装任何包

接口:
  GET  /                          前端页面
  GET  /api/health                健康检查(报告当前引擎)
  GET  /api/summary               项目概览(真实规模)
  GET  /api/strains               菌株列表(6 株·含未见测试株 CRD)
  GET  /api/compounds             化合物列表(56 种·含分类)
  GET|POST /api/predict           预测 {strain, compound, time_point, temperature}
                                  实时模型 → 静态网格 → all_predictions 三级回退
"""
import os
import json
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ── 引擎探测:torch 可用则启用实时推理,否则纯静态 ──────────
try:
    import numpy as np
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

MODEL_PATH = os.path.join(PROJECT_DIR, 'models', 'l2b_seed42.pt')
VOCAB_PATH = os.path.join(PROJECT_DIR, 'models', 'l2b_vocab.json')
RT_ENABLED = HAS_TORCH and os.path.exists(MODEL_PATH) and os.path.exists(VOCAB_PATH)

if RT_ENABLED:
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    os.environ.setdefault("MKL_NUM_THREADS", "4")
    torch.set_num_threads(4)

# ── 静态网格查询表 ────────────────────────────────────────
_grid_cache = {}       # "{strain}_{compound}" -> grid doc
_grid_lock = threading.Lock()
_all_preds = None      # all_predictions.json 兜底索引
_vocab = None          # 词表(菌株/化合物/上下文默认值/通路注释)

DISPLAY_STRAINS = ['BAH', 'BAI', 'CEK', 'CGD', 'CRD', 'DHY210']
DISPLAY_COMPOUNDS = [
    ('DMSO', 'DMSO'), ('MMS', 'MMS'), ('CHX', '环己酰亚胺'),
    ('rapamycin', '雷帕霉素'), ('hydroxyurea', '羟基脲'), ('H2O2', '过氧化氢'),
    ('fluconazole', '氟康唑'), ('nocodazole', '诺考达唑'),
    ('staurosporine', '星形孢菌素'), ('tunicamycin', '衣霉素'),
    ('amphotericinB', '两性霉素B'), ('cisplatin', '顺铂'),
]
VEHICLE_CONTROLS = {'DMSO', 'water'}   # 溶剂对照:置空展示


def _load_vocab():
    """加载词表(静态元信息 + 实时推理配置)"""
    global _vocab
    try:
        with open(VOCAB_PATH, 'r', encoding='utf-8') as f:
            _vocab = json.load(f)
        print(f"[WEB] 词表加载完成 · 蛋白 {_vocab.get('n_proteins')} · "
              f"展示化合物 {len(_vocab.get('display_compounds', {}))}", flush=True)
    except Exception as e:
        _vocab = None
        print(f"[WEB] 词表不可用（仅影响元信息/实时推理）: {e}", flush=True)


def _load_all_preds():
    """加载代表条件汇总(第三级回退)"""
    global _all_preds
    path = os.path.join(PROJECT_DIR, 'predictions', 'all_predictions.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            _all_preds = json.load(f)
        print(f"[WEB] 兜底预测索引加载完成 · {len(_all_preds)} 条代表条件", flush=True)
    except Exception as e:
        _all_preds = {}
        print(f"[WEB] 兜底预测索引不可用: {e}", flush=True)


# ── 实时模型(异步加载,避免阻塞服务启动) ──────────────────
_model = None
_model_loaded = False
_model_loading = False
_load_error = None
_protein_pw = None   # 蛋白索引 → 首个通路 id


def _load_model_async():
    """异步加载 L2b 模型(约需 3-6s)"""
    global _model, _model_loaded, _model_loading, _load_error, _protein_pw
    if _model_loaded or _model_loading:
        return
    _model_loading = True
    try:
        import sys
        sys.path.insert(0, PROJECT_DIR)
        from src.model_v5 import ControlAnchoredLowRankModelV5

        t0 = time.time()
        with open(VOCAB_PATH, 'r', encoding='utf-8') as f:
            v = json.load(f)
        _protein_pw = {}
        for pid, members in v['pathway_members'].items():
            for mi in members:
                if mi not in _protein_pw:
                    _protein_pw[mi] = pid

        mk = v['model_kwargs']
        _model = ControlAnchoredLowRankModelV5(
            n_proteins=v['n_proteins'],
            n_strains=v['n_strains'],
            n_compounds=v['n_compounds'],
            context_vocabs=v['context_vocabs'],
            context_emb_dims=v['context_emb_dims'],
            drug_embed_dim=mk['drug_embed_dim'],
            strain_embed_dim=mk['strain_embed_dim'],
            hidden_dim=mk['hidden_dim'],
            film_rank=mk['film_rank'],
            control_rank=mk['control_rank'],
            delta_rank=mk['delta_rank'],
            dropout=mk['dropout'],
        )
        state = torch.load(MODEL_PATH, map_location='cpu', weights_only=True)
        _model.load_state_dict(state)
        _model.eval()
        print(f"[WEB] L2b 实时模型加载耗时 {time.time()-t0:.1f}s · "
              f"CPU {torch.get_num_threads()} 线程 · seed42", flush=True)
        _model_loaded = True
    except Exception as e:
        _load_error = str(e)
        print(f"[WEB] 实时模型加载失败,回退静态查询表: {e}", flush=True)
        import traceback
        traceback.print_exc()
    finally:
        _model_loading = False


def _rt_predict(strain, compound, time_point=60, temperature=30):
    """L2b 实时模型预测(任意菌株×化合物×连续时间/温度)"""
    if not _model_loaded or _vocab is None or _model is None:
        return None, "model_not_loaded"
    v = _vocab
    if strain not in v['strain_to_idx']:
        return None, f"unknown_strain:{strain}"
    dc = v['display_compounds'].get(compound)
    if dc is None:
        return None, f"unknown_compound:{compound}"

    # 上下文:化合物的默认实验条件 + 用户覆盖的时间/温度
    ctx = dict(v['ctx_defaults'][compound])
    ctx['pert_time'] = float(time_point)
    ctx['Temperature'] = float(temperature)

    cv = v['context_vocabs']
    well = str(ctx['protein_well'])

    def t_long(x):
        return torch.tensor([x], dtype=torch.long)

    ctx_indices = {
        'data_source': t_long(cv['data_source'].get(str(ctx['data_source']), 0)),
        'Medium': t_long(cv['Medium'].get(str(ctx['Medium']), 0)),
        'instrument': t_long(cv['instrument'].get(str(ctx['instrument']), 0)),
        'Yeast_cell_plate': t_long(cv['Yeast_cell_plate'].get(str(ctx['Yeast_cell_plate']), 0)),
        'protein_well_row': t_long(cv['protein_well_row'].get(well[0], 0) if len(well) >= 1 else 0),
        'protein_well_col': t_long(cv['protein_well_col'].get(well[1:], 0) if len(well) >= 2 else 0),
    }
    time_feat = float(time_point) / 240.0
    temp_feat = float(temperature) / 37.0
    ctx_cont = torch.tensor(
        [[time_feat, float(np.log1p(time_feat)), temp_feat]], dtype=torch.float32)

    strain_idx = t_long(v['strain_to_idx'][strain])
    drug_idx = t_long(dc['idx'])
    dmso_idx = t_long(v['dmso_compound_idx'])

    t0 = time.time()
    with torch.no_grad():
        pred_drug, comp = _model(strain_idx, drug_idx, ctx_indices, ctx_cont)
        is_vehicle = compound in VEHICLE_CONTROLS
        if not is_vehicle:
            # 相对同上下文溶剂对照的变化
            pred_dmso, _ = _model(strain_idx, dmso_idx, ctx_indices, ctx_cont)
            delta = (pred_drug - pred_dmso)[0].numpy()
        pred_np = pred_drug[0].numpy()
        strain_mod = comp['strain_mod'][0].numpy()
    elapsed_ms = (time.time() - t0) * 1000

    result = {
        "strain": strain, "compound": compound,
        "conditions": {"time": time_point, "temperature": temperature},
        "prediction": {
            "mean": float(pred_np.mean()),
            "std": float(pred_np.std()),
            "min": float(pred_np.min()),
            "max": float(pred_np.max()),
        },
        "factors": {
            "mu_drug_mean": 0.0 if is_vehicle else float(np.mean(delta)),
            "mu_drug_std": 0.0 if is_vehicle else float(np.std(delta)),
            "phi_strain_mean": float(np.mean(strain_mod)),
            "residual_mean": 0.0,
        },
        "top_affected": [],
        "pathway_enrichment": [],
        "_source": "L2b-realtime",
        "_meta": {
            "source": "realtime_model",
            "model": "L2b Control-Anchored Low-Rank V5 (seed 42)",
            "elapsed_ms": round(elapsed_ms, 1),
            "device": "cpu",
            "threads": torch.get_num_threads(),
            "n_proteins": v['n_proteins'],
        }
    }
    if is_vehicle:
        # 溶剂对照:无显著变化(与静态展示语义一致)
        return result, None

    proteins = v['proteins']
    top_indices = np.argsort(np.abs(delta))[::-1][:20]
    result["top_affected"] = [{
        "protein_id": int(i),
        "protein_name": proteins[i] if i < len(proteins) else f"P{i}",
        "predicted": float(pred_np[i]),
        "delta": float(delta[i]),
        "pathway": _protein_pw.get(int(i)),
    } for i in top_indices]

    # 通路富集(真实 KEGG 注释)
    pathway_enrichment = []
    for pid, members in v['pathway_members'].items():
        mem = [i for i in members if i < len(delta)]
        if len(mem) < 3:
            continue
        scores = delta[mem]
        pathway_enrichment.append({
            "pathway_id": pid,
            "pathway_name": v['pathway_names'].get(pid, pid),
            "mean_delta": float(np.mean(scores)),
            "max_abs_delta": float(np.max(np.abs(scores))),
            "n_proteins": len(mem),
            "affected_count": int(np.sum(np.abs(scores) > 0.1)),
        })
    pathway_enrichment.sort(key=lambda x: abs(x['mean_delta']), reverse=True)
    result["pathway_enrichment"] = pathway_enrichment[:8]
    return result, None


# ── 静态网格查询 ──────────────────────────────────────────
def _load_grid(key):
    """按需加载并缓存网格文件 predictions/grid/{strain}_{compound}.json"""
    with _grid_lock:
        if key in _grid_cache:
            return _grid_cache[key]
    path = os.path.join(PROJECT_DIR, 'predictions', 'grid', f'{key}.json')
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            doc = json.load(f)
    except Exception:
        return None
    with _grid_lock:
        _grid_cache[key] = doc
    return doc


def _nearest(values, target):
    return min(values, key=lambda v: abs(v - target))


def _grid_predict(strain, compound, time_point=60, temperature=30):
    """静态网格查询:就近匹配时间/温度档位(15/30/60/90/120/240 min · 30/37°C)"""
    g = _load_grid(f"{strain}_{compound}")
    if g is None:
        return None
    t = _nearest(g['times'], time_point)
    tp = _nearest(g['temps'], temperature)
    entry = g['grid'].get(f"{int(t)}_{int(tp)}")
    if entry is None:
        return None
    result = dict(entry)
    result['_source'] = 'L2b-static-grid'
    result['_meta'] = {
        'source': 'static_grid',
        'model': 'L2b 3-seed ensemble (pre-computed 4032-combo grid)',
        'grid_time': int(t), 'grid_temp': int(tp),
        'requested_time': int(time_point), 'requested_temp': int(temperature),
        'elapsed_ms': 0.0,
    }
    return result


def _all_preds_predict(strain, compound):
    """第三级回退:代表条件(60min/30°C)汇总"""
    if not _all_preds:
        return None
    entry = _all_preds.get(f"{strain}__{compound}")
    if entry is None:
        return None
    result = dict(entry)
    result['_meta'] = {'source': 'static_fallback',
                       'model': 'L2b 3-seed ensemble', 'elapsed_ms': 0}
    return result


# ── HTTP 处理器 ──────────────────────────────────────────
class RPiHandler(BaseHTTPRequestHandler):
    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, content_type):
        if not os.path.exists(path):
            self.send_error(404, "Not found")
            return
        with open(path, 'rb') as f:
            body = f.read()
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self):
        length = int(self.headers.get('Content-Length', 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except Exception:
            return {}

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        # API
        if path == '/api/health':
            return self._json({
                "status": "ok",
                "engine": "hybrid-realtime" if _model_loaded else
                          ("hybrid-loading" if RT_ENABLED else "static-grid"),
                "torch_available": HAS_TORCH,
                "model_loaded": _model_loaded,
                "model_loading": _model_loading,
                "load_error": _load_error,
                "combos": "6菌株×56药物×6时间×2温度 = 4032",
            })
        if path == '/api/summary':
            v = _vocab or {}
            return self._json({
                "model": "L2b · Control-Anchored Low-Rank Model V5",
                "n_proteins": v.get('n_proteins', 5243),
                "n_edges": 173144,
                "n_pathways": len(v.get('pathway_members', {})) or 120,
                "n_strains_vocab": v.get('n_strains', 6),
                "n_compounds_vocab": v.get('n_compounds', 60),
                "n_strains_display": len(v.get('display_strains', DISPLAY_STRAINS)),
                "n_compounds_display": len(v.get('display_compounds', {})) or 56,
                "grid": "6×56×6×2 = 4032 pre-computed combos",
                "scores": v.get('scores', {
                    "v2_loso_oof": 0.6771, "v3_compound_group": 0.6171}),
            })
        if path == '/api/strains':
            if _vocab:
                strains = _vocab.get('display_strains', list(_vocab['strain_to_idx'].keys()))
            else:
                strains = DISPLAY_STRAINS
            return self._json([{'id': s, 'unseen': s == 'CRD'} for s in strains])
        if path == '/api/compounds':
            if _vocab and 'display_compounds' in _vocab:
                compounds = [{'id': k, 'cn': c['cn'], 'category': c.get('category', ''),
                              'mechanism': c.get('mechanism', '')}
                             for k, c in _vocab['display_compounds'].items()]
            else:
                compounds = [{'id': i, 'cn': cn, 'category': '', 'mechanism': ''}
                             for i, cn in DISPLAY_COMPOUNDS]
            return self._json(compounds)
        if path == '/api/predict':
            # GET 形式（兼容简单调用）
            strain = qs.get('strain', ['BAH'])[0]
            compound = qs.get('compound', ['DMSO'])[0]
            t = int(qs.get('time', ['60'])[0])
            temp = int(qs.get('temp', ['30'])[0])
            return self._handle_predict(strain, compound, t, temp)

        # 静态文件
        if path == '/' or path == '/index.html':
            return self._file(os.path.join(PROJECT_DIR, 'index.html'),
                              'text/html; charset=utf-8')
        if path.startswith('/data/'):
            name = path.replace('/data/', '')
            return self._file(os.path.join(PROJECT_DIR, 'data', name),
                              'application/javascript')
        if path.startswith('/predictions/'):
            name = path.replace('/predictions/', '')
            return self._file(os.path.join(PROJECT_DIR, 'predictions', name),
                              'application/json')
        if path.startswith('/assets/'):
            name = path.replace('/assets/', '')
            return self._file(os.path.join(PROJECT_DIR, 'assets', name),
                              'application/octet-stream')

        self.send_error(404, "Not found")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/predict':
            body = self._read_body()
            strain = body.get('strain', 'BAH')
            compound = body.get('compound', 'DMSO')
            t = int(body.get('time_point', body.get('time', 60)))
            temp = int(body.get('temperature', body.get('temp', 30)))
            return self._handle_predict(strain, compound, t, temp)
        self.send_error(404, "Not found")

    def _handle_predict(self, strain, compound, t, temp):
        # 1) 实时模型(任意连续时间/温度)
        if _model_loaded:
            result, err = _rt_predict(strain, compound, t, temp)
            if result:
                return self._json(result)
            # 模型无法处理此组合,回退静态层
        # 2) 静态网格(就近匹配档位)
        g = _grid_predict(strain, compound, t, temp)
        if g:
            return self._json(g)
        # 3) 代表条件汇总
        a = _all_preds_predict(strain, compound)
        if a:
            return self._json(a)
        return self._json({
            "error": "combo_not_found",
            "hint": f"可用组合: 6菌株×56化合物(CRD为未见测试株)",
        }, 404)

    def log_message(self, format, *args):
        # 简化日志
        msg = format % args
        if 'api/' in msg or 'error' in msg.lower():
            print(f"[WEB] {msg}", flush=True)


def main():
    port = int(os.environ.get('PORT', 7860))
    host = os.environ.get('HOST', '0.0.0.0')

    print("=" * 56, flush=True)
    print(" Y-01 · 虚拟酵母细胞 · Web 版混合推理服务", flush=True)
    print(" 模型: L2b Control-Anchored Low-Rank V5 · 5243 蛋白", flush=True)
    print(" 成绩: V2 LOSO OOF 0.6771 · V3 化合物分组 0.6171", flush=True)
    print("=" * 56, flush=True)
    print(f"[WEB] 监听: http://{host}:{port}", flush=True)
    print(f"[WEB] 项目目录: {PROJECT_DIR}", flush=True)

    _load_vocab()
    _load_all_preds()

    if RT_ENABLED:
        print(f"[WEB] 检测到 torch+模型 · 启用实时推理引擎(异步加载)", flush=True)
        t = threading.Thread(target=_load_model_async, daemon=True)
        t.start()
    else:
        print(f"[WEB] torch 不可用 · 使用静态查询表(纯标准库,零依赖)", flush=True)
        print(f"[WEB] 提示: pip install torch numpy 可启用实时推理", flush=True)

    server = HTTPServer((host, port), RPiHandler)
    print(f"[WEB] HTTP 服务已启动,浏览器访问 http://localhost:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[WEB] 服务已停止", flush=True)
        server.shutdown()


if __name__ == '__main__':
    main()
