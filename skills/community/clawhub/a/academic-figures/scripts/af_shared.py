# -*- coding: utf-8 -*-
"""af_shared — 生成器与主流程共享的底层工具（v4.0.0 模块化第四刀）。

叶模块：不依赖 gen_figure/af_draw，被两者共同导入。
"""
import json
import os
import re
import sys

from matplotlib.transforms import BboxBase  # v4.5 P0-1：_ensure_ylabel_clear 依赖（缺失致 KM-ylabel/dual_axis/composite 硬崩溃）

_STYLE_NO_GRID = [False]  # v3.3 --style nature-clean：图型级网格关闭开关
_SKETCH_MODE = [False]    # v7.6 --style sketch：手绘模式全局旗标（数值黑粗/标签不旋转/皇冠立体）

# v3.0.0 模块化：wizard 与异常诊断系统拆至独立模块（原名在此命名空间可用）
from af_wizard import _run_wizard
from af_diagnostics import (_EXIT_DATA_CLASSES, _EXIT_ENV_CLASSES,
                            _classify_exit_code, _diagnose_exception,
                            _print_v3_error, _EXC_ZH_V3, _DIAG_PATTERNS,
                            _KNOWN_DATA_FIELDS)

try:
    import af_v23_stats as _afstats
    import af_v23_charts as _afcharts
except ImportError:  # v2.3 新图型/统计模块不在同目录时降级
    _afstats = None
    _afcharts = None

HATCH_PATTERNS = ['//', '\\\\', '||', '--', '++', 'xx', '..', 'oo', '**', 'oo']

def has_cjk(text):
    """Check if text contains CJK characters (incl. supplementary-plane ideographs)."""
    if not text:
        return False
    for ch in str(text):
        o = ord(ch)
        if 0x4e00 <= o <= 0x9fff or 0x3400 <= o <= 0x4dbf:  # BMP: CJK Unified + Ext-A
            return True
        if 0x3000 <= o <= 0x303f or 0xff00 <= o <= 0xffef:  # CJK 标点 + 全角形式（（）：等）
            return True
        if 0x20000 <= o <= 0x2ebef:  # Ext-B..F (rare, but real ideographs)
            return True
        if 0x30000 <= o <= 0x3134f:  # Ext-G
            return True
    return False


# v7.9.0 AF3：CJK 探测脚本路径（与 af_shared 同目录；gen_figure 委托本模块加载）
DETECT_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "detect_cjk_font.py")
_CJK_CACHE = None  # v8.4.4：进程内缓存（MCP 常驻多图渲染免重复探测/扫描）


def load_cjk_font(font_path=None):
    """Load CJK font. Returns (FontProperties, font_name) or (None, None).

    v7.9.0 AF3：探测链重构——进程内加载探测模块优先（agent 嵌套/嵌入式解释器场景
    sys.executable 可能为空串，旧 subprocess 路径失败曾被 except 静默吞掉→rc=0 中文
    全豆腐块）；进程内失败再回退子进程（sys.executable 非空 → python3）。"""
    if font_path is None:
        global _CJK_CACHE
        if _CJK_CACHE is not None:
            return _CJK_CACHE
        try:
            import importlib.util as _ilu
            _sp = _ilu.spec_from_file_location("af_detect_cjk", DETECT_SCRIPT)
            _md = _ilu.module_from_spec(_sp)
            _sp.loader.exec_module(_md)
            font_path = _md.detect_cjk_font()
        except Exception:
            font_path = None
        if not font_path:
            import subprocess
            for _py in ([sys.executable] if sys.executable else []) + ["python3"]:
                try:
                    _r = subprocess.run([_py, DETECT_SCRIPT], capture_output=True,
                                        text=True, timeout=10)
                    _i = json.loads(_r.stdout)
                    font_path = _i.get("path") if _i.get("found") else None
                    if font_path:
                        break
                except Exception:
                    continue
    if font_path and os.path.exists(font_path):
        from matplotlib import font_manager as _fm
        _fm.fontManager.addfont(font_path)
        fp = _fm.FontProperties(fname=font_path)
        _CJK_CACHE = (fp, fp.get_name())
        return _CJK_CACHE
    return None, None


def ensure_figure_fit(fig, pad=0.004):
    """v8.4.4：journal 精确画布保存前，把越界内容（底部旋转刻度/xlabel、左右标签）
    拉回画布内。matplotlib 的 fig.get_tightbbox 对旋转刻度会截短（实测 -0.01 vs -1.4px），
    故按图上全部可见 Text/Legend 的窗口包围盒联合计算；最多迭代 2 次收紧 subplots
    边距（只动受影响的边，pad 兜底净空）。返回 True=发生调整。永不抛异常。"""
    try:
        from matplotlib.legend import Legend
        from matplotlib.text import Text
        moved = False
        for _ in range(2):
            fig.canvas.draw()
            ren = fig.canvas.get_renderer()
            inv = fig.transFigure.inverted()
            boxes = []
            for art in fig.findobj(match=lambda a: isinstance(a, (Text, Legend))):
                try:
                    if not art.get_visible():
                        continue
                    if isinstance(art, Text) and not (art.get_text() or "").strip():
                        continue
                    bb = art.get_window_extent(ren)
                    if bb.width > 0 and bb.height > 0:
                        boxes.append(bb)
                except Exception:
                    continue
            if not boxes:
                return moved
            from matplotlib.transforms import Bbox
            box = Bbox.union(boxes).transformed(inv)
            dl = max(0.0, pad - box.x0)
            db = max(0.0, pad - box.y0)
            dr = max(0.0, box.x1 - (1.0 - pad))
            dt = max(0.0, box.y1 - (1.0 - pad))
            if not (dl or db or dr or dt):
                return moved
            axes = [a for a in fig.axes if a.get_visible()]
            if not axes:
                return moved
            x0 = min(a.get_position().x0 for a in axes)
            y0 = min(a.get_position().y0 for a in axes)
            x1 = max(a.get_position().x1 for a in axes)
            y1 = max(a.get_position().y1 for a in axes)
            if x1 - x0 - dl - dr <= 0.1 or y1 - y0 - db - dt <= 0.1:
                return moved
            for a in axes:  # GridSpec 手工轴不接受 subplots_adjust——逐轴收缩
                p = a.get_position()
                a.set_position([p.x0 + dl, p.y0 + db, p.width - dl - dr, p.height - db - dt])
            print(f"[fit] 画布内容越界已收紧边距（L{dl:.3f} B{db:.3f} R{dr:.3f} T{dt:.3f}）",
                  file=sys.stderr)
            moved = True
        return moved
    except Exception:
        return False


def advise_colorblind(theme, n_series, stream=None):
    """v7.9.0 AF29：非色盲安全主题×≥3 系列时 stderr 一行提示（默认主题 glm-brand
    为品牌钦定不动，仅提示不强制；色盲安全场景建议 --theme okabe-ito）。永不抛异常。"""
    try:
        if n_series is not None and n_series >= 3 and not theme.get("colorblind_safe"):
            print("NOTICE: 当前主题未按色盲安全设计（红绿对/相近明度在 3+ 系列下风险升高）——"
                  "投稿或色盲读者场景建议 --theme okabe-ito", file=stream or sys.stderr)
    except Exception:
        pass


def cell_text_color(bg):
    """v7.9.1 AF32/AF38：按底色选黑/白文字（WCAG 对比度判据，单一真源）。

    bg 接受 hex 字符串（"#RRGGBB"）或 0~1 (r, g, b[, a]) 元组；返回 "#000000"
    或 "#ffffff"。判据=相对亮度（WCAG 2.x 线性化），选对比度更高的一侧——
    heatmap 格内数值（按格底色而非数值阈值）与 diagram 块内文字共用。"""
    try:
        if isinstance(bg, str):
            bg = bg.strip()
            if bg.startswith("#") and len(bg) >= 7:
                bg = tuple(int(bg[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
            else:
                return "#000000"
        r, g, b = (float(v) for v in bg[:3])

        def _lin(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        lum = 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)
        # 对白文字对比度 = (1.05)/(lum+0.05)；对黑文字 = (lum+0.05)/0.05
        return "#ffffff" if (1.05 / (lum + 0.05)) >= ((lum + 0.05) / 0.05) else "#000000"
    except Exception:
        return "#000000"


_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def parse_palette(spec):
    """v7.9.1 G1：--palette 外部配色注入解析——逗号/分号分隔的 hex 序列
    （"#C1121F,#669BBC,..."，3~6 位 hex 均可）。非法即抛 ValueError（exit 3）。
    分类图=按序替换主题色；heatmap=构建连续色阶（浅端对齐低值=按给定顺序）。"""
    if not spec or not str(spec).strip():
        raise ValueError("palette: 需要 hex 序列（如 \"#C1121F,#669BBC,#003049\"）")
    out = []
    for tok in re.split(r"[,;]", str(spec)):
        t = tok.strip()
        if not t:
            continue
        if not _HEX_RE.match(t):
            raise ValueError(f"palette: 非法颜色 '{t}'——请给 #RRGGBB 或 #RGB hex")
        out.append(t if len(t) == 7 else "#" + "".join(c * 2 for c in t[1:]))
    if len(out) < 2:
        raise ValueError("palette: 至少 2 个颜色（分类系列或色阶两端）")
    return out



def _ensure_ylabel_clear(ax, fig=None, max_pad=24.0):
    """Mechanism-level: auto-increase y-label labelpad until it clears tick labels.

    Rotated (90°) y-axis titles -- especially long CJK+English mixes like
    "最高研发阶段 (max phase)" -- can collide with the top/bottom tick labels
    even when tick-vs-tick overlaps are handled. Measures real rendered
    bounding boxes; only grows the pad when a collision exists, so figures
    that already look right are left untouched.
    """
    fig = fig or ax.figure
    label = ax.yaxis.get_label()
    if not label.get_text().strip():
        return
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    label_bb = label.get_window_extent(renderer)
    tick_bbs = [t.get_window_extent(renderer) for t in ax.get_yticklabels()
                if t.get_text().strip() and t.get_visible()]
    if not tick_bbs:
        return
    cur = ax.yaxis.labelpad

    def collides():
        for tb in tick_bbs:
            inter = BboxBase.intersection(label_bb, tb)
            if inter is not None and inter.width > 0 and inter.height > 0:
                return True
        return False

    while collides() and cur <= max_pad:
        cur += 1.0
        ax.yaxis.labelpad = cur
        fig.canvas.draw()
        label_bb = label.get_window_extent(renderer)
    if collides():
        # Pad exhausted: shrink the label font as a last resort.
        label.set_fontsize(max(5, label.get_fontsize() - 1))
        fig.canvas.draw()
        print(f"WARNING: y-label '{label.get_text()[:20]}...' still near ticks "
              f"after pad={cur:.0f}, font shrunk", file=sys.stderr)



# ── v5.6 自 gen_figure.py 迁入的纯数据表（编排逻辑留主文件，行预算纪律） ──

_INLINE_DATA_RE = re.compile(r"^\s*[^=,]+=[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?(\s*,\s*[^=,]+=[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)*\s*$")


def load_json_data(path, chart_type=None):
    """v9.7.0 数据源扩展：JSON 加载+子树下钻+宽表 melt 一体化（自 gen_figure.load_data
    行预算纪律下沉）。path 支持 file.json#api.v1.results 点路径下钻（数组用序号）；
    chart_type 在 grouped_bar/line/bar/stacked_bar 时宽表自动 melt（values:{列:数组}→series）。"""
    _hash = ''
    if '#' in path:
        path, _hash = path.split('#', 1)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            d = json.load(f)
    except UnicodeDecodeError:
        raise ValueError("文件不是 UTF-8 编码（疑似 GBK/Excel 另存）——请用文本编辑器"
                         "另存为 UTF-8 后重试，或 iconv -f GBK -t UTF-8 转换")
    if _hash:  # v9.7.0：点路径下钻（数组用序号）
        for _k in _hash.split('.'):
            d = d[int(_k)] if isinstance(d, list) else d[_k]
    if chart_type in ("grouped_bar", "line", "bar", "stacked_bar"):
        d = _wide_melt(d)
    return d


def _wide_melt(data):
    """v9.7.0 数据源扩展：宽表自动 melt——'values' 为 {列名: 数组} 时自动转 series
    （grouped_bar/line/bar/stacked_bar 直吃宽表，无需手工重排）；labels 缺省补序号。"""
    vals = data.get("values")
    if isinstance(vals, dict) and vals and all(isinstance(v, list) for v in vals.values()):
        data.setdefault("series", {k: v for k, v in vals.items()})
        if not data.get("labels") and not data.get("x"):
            n = max((len(v) for v in vals.values()), default=0)
            data.setdefault("labels", [f"R{i + 1}" for i in range(n)])
        data.pop("values", None)
    return data


def parse_inline_data(path):
    """v7.7.2 AF1：--data inline 简写 "A=10,B=8,C=5" → 单系列） bar 数据 dict。

    规则收紧=整体匹配「名称=数值(,名称=数值)*」才当 inline（数值=严格十进制/
    科学计数，正则字符类不含点号乱序），不匹配返回 None（调用方走原文件路径，
    坏文件名的原报错保持不变）。系列名固定 value；int/float/负数/中文名均可。
    """
    if not _INLINE_DATA_RE.match(path.strip()):
        return None
    labels, values = [], []
    for _item in path.strip().split(","):
        _k, _v = _item.split("=", 1)
        labels.append(_k.strip())
        values.append(float(_v))
    return {"labels": labels, "series": {"value": values}}


def fmt_ratio_ci(est, lo, hi, measure="RR"):
    """v7.8.1 AF11：效应量 CI 自适应格式化（临床判读保护门）。

    比值类（RR/OR/HR）无效值=1；CI 边界舍入到 2 位若恰成 1.00，读者会把
    「上界 0.997=CI 不含 1=显著」误读成「含 1=不显著」（Fleiss93 实锤：RR
    上界 0.997 被印成 1.00，与引擎自身结论相反）。连续类（MD/SMD/RD）无效
    值=0，round==0.00 同理升位。规则：任一边界 round(·,2)==无效值且本身不
    等于无效值 → 三位小数；否则维持两位。第 4 元=CI 是否不含无效值（显著）。
    返回 (est_s, lo_s, hi_s, sig)。
    """
    null_v = 0.0 if str(measure).upper() in ("MD", "SMD", "RD") else 1.0
    dec = 2
    for v in (lo, hi):
        if round(v, 2) == null_v and abs(v - null_v) >= 1e-12:
            dec = 3
    sig = (lo > null_v + 1e-12) or (hi < null_v - 1e-12)
    return (f"{est:.{dec}f}", f"{lo:.{dec}f}", f"{hi:.{dec}f}", sig)


def hero_panel_mode(data, panels):
    """v7.8.0 composite hero 模式判定：返回 (ok, idx)。

    合法 = hero_panel 为 0 起始整数面板序号且在界内，且面板数 3-6（hero 规格）。
    非法/缺省返回 (False, None)——调用方回退均等网格（af_draw 打 WARNING，validate 跳过占位检测）。
    """
    hp = data.get("hero_panel")
    if isinstance(hp, int) and not isinstance(hp, bool) \
            and 0 <= hp < len(panels) and 3 <= len(panels) <= 6:
        return True, hp
    return False, (hp if isinstance(hp, int) and not isinstance(hp, bool) else None)


from af_selfaudit import self_audit, add_selfaudit_args  # v9.3.0 视觉自审管线（re-export）

CHART_NOTES = {
    "bar": "bar/hbar: JSON 或 CSV 均可；CSV 首列为 X 标签；labels+datasets/series+可选 significance 显著性列。inline 简写：-d \"A=10,B=8\" 免文件（单系列）。误差棒：JSON errors 字段，或 CSV 后缀列（weight_sd/weight_se 等 v6.0+ 自动配对）。x_label/y_label 数据级轴标题可选（v8.2.5，bar 族横竖两态同契约）。单系列竖向 bar 在 atlas 默认主题下不加竞技场（v8.3.6 编辑风净柱，--arena on 可启用；其他主题仍默认启用；负面指标 --arena off）；基准榜单场景推荐 --arena on --style sketch。--hatch 斜纹适合打印/黑白场景。（show_values 直标数值）",
    "grouped_bar": "同 bar（labels 类别+datasets/series 多系列自动分组，可选 errors 误差棒/significance 列）；--show-ratio 显示比值标注；x_label/y_label 轴标题可选。（show_values 直标数值）",
    "hbar": "同 bar（horizontal）；labels+datasets/series（可选 errors 误差棒），x_label（数值轴）等轴标题可选。标签过长时 horizontal 模式更合适。（show_values 直标数值）",
    "stacked_bar": "stacked_bar: 构成比堆叠；JSON percentage=true 归一化为 100%，show_total 显示合计柱，x_label/y_label 轴标题可选；CSV 每列为一个 series。",
    "heatmap": "heatmap: JSON matrix 必填+row_labels/col_labels（行列标签）+cbar_label（色标标题）；--cmap/--vmin/--vmax/--annot/--cell-edge/--discrete；大矩阵建议 PNG/SVG。",
    "scatter": "scatter: JSON 或 CSV；groups 字段区分颜色；--no-trend 关闭趋势线；x_label/y_label 数据级轴标题可选（v8.2.5）。",
    "line": "line: JSON series 或多列 CSV；x 轴标签 JSON labels 或 CSV 首列；series 可带 errors 误差带；y_label/x_label 轴标题可选。",
    "dual_axis": "dual_axis: 需要 JSON 含 left/right 两个 series 定义；CSV 不支持双轴。",
    "box": "box: 箱线图；CSV 每列一分布，或 JSON datasets/series={组名: 数值数组}+labels 组名列表；x_label/y_label 数据级轴标题可选（v8.2.4）。",
    "forest": "forest: meta 分析森林图；JSON estimates/ci_low/ci_high 必填，可选 weights/overall/heterogeneity/events。",
    "km": "km: Kaplan-Meier；groups={组名:[[时间,事件0/1],...]} 患者级原始数据（≥2 组自动 log-rank+风险表+中位生存）或 {组名:[[时间,生存率],...]} 预计算曲线（此形态跳过自动统计并提示）；可选 log_rank={\"p\":...}/risk_table/median_survival 直接提供。",
    # af-doc（skill_eval_7 DEEP-R2 P2）：schema 与引擎对齐——引擎只认 curves=[{fpr,tpr,label}]
    # 或 fpr+tpr 数组（按 explain 的 scores/labels 构造实测被拒 rc=1）
    "roc": "roc: ROC 曲线；JSON 需 curves=[{fpr:[...],tpr:[...],label}] （可多曲线自动对比）或顶层 fpr+tpr 数组，diagonal=对角参照线，AUC 自动标注。",
    "violin": "violin: 小提琴图；JSON datasets/series={组名: 数值数组}+labels 组名列表，或 CSV 每列一分布；x_label/y_label 数据级轴标题可选（v8.2.4）。",
    "composite": "composite: 多面板组合图；JSON panels 数组（每面板 type+data，可选 layout/span/pos/hero_panel 主面板索引/panel_labels/suptitle 总标题），参考文档 §组合图。",
    "diagram": "diagram: 架构/流程图（CONSORT 式）；JSON blocks [{id,label,x,y,w,h,color,sublabel}]+arrows、background=light。",
    "flow": "flow: 语义流程图（v8.0 第 41 号图型；v8.0.6 形状/边型/泳道/mermaid 导入；v8.1.9 --to-mermaid 双向导出）——只给语义不给坐标：nodes=[{id,label,sublabel,color,shape}]+edges=[{from,to,label,dashed,thick,bidirectional,open,color}]、layout=chain|layered|snake(+columns)|swimlane(+lanes 多角色，v8.0.9 转正；TB 纵列+LR 横行带 v8.1.0)、direction=TB|LR、font_size 数据级字号、groups/annotations 可选；--from-mermaid 导入 / --to-mermaid 导出标准 mermaid 源；14 种语义形状（diamond 决策/cylinder 数据库/io 输入输出/hexagon 准备/terminal 起止/predefined 子流程/document/stored-data 等）；角色化配色（明度阶梯+终点唯一强调）；引擎自动布局+磁吸逐段箭头+回边 lane 绕行+标签避让+文本自适应+画布裁剪；legend=true|false 边样式图例（缺省混合样式自动，v8.1.0）；--flow-hops on 交叉处画跳线弧号（默认 off，v8.1.5）；--gate strict=三层 bbox 断言+面积占比闸（违规 exit 2）。",
    "lollipop": "lollipop: 棒棒糖图（v8.2.0 第 42 号图型）——基线细杆+端点圆的排序数值展示（阅读密度优于等价条形图）；"
                "JSON 需 values 数组，可选 labels（等长）、sizes（等长正值→气泡大小映射，富集 GeneCount/特征重要性）、"
                "group（等长字符串→着色+图例）、base（基线，默认 0，正负发散对比）、horizontal（默认 true 横向）、"
                "sort（value|input|abs，默认 value 降序）、show_values（默认 true 端点直标）、x_label/y_label；"
                "场景：GO/KEGG 富集分析、特征重要性排名、差异表达发散展示。",
    "prisma": "prisma: PRISMA 2020 系统综述流程图；JSON 需 records_identified/studies_included，"
              "数字自洽性自动校验（对不上报 ERROR 拒绝出图）；lang=zh 输出中文标准版；"
              "records_identified_other + reports_assessed_other/studies_included_other "
              "启用「其他方法」独立评估通道（官方双列形态，纳入框合计两条通道）；"
              "参考文档 §PRISMA 流程图。",
    "funnel": "funnel: Meta 漏斗图；JSON studies（每项 name/effect/se，效应建议 log 尺度）；"
              "自动 DL 随机效应合并线+95% 伪置信漏斗；--egger 加不对称回归线（<5 研究警告）。",
    "bland_altman": "bland_altman: 一致性分析；JSON methods 恰好两项系列或 a/b 数组；"
                    "自动均值差线与 ±1.96SD 一致性界线。",
    "pca": "pca: PCA 得分图；JSON matrix（行=样本 列=特征），可选 groups（分组椭圆±2SD）、"
           "row_labels（逐样本名）与 feature_names（载荷箭头 top5）；默认标准化（相关矩阵），列上限 200。",
    "paired": "paired: 配对前后图；JSON before/after 或 series 恰好两项（等长）；"
              "每受试者一条配对线，差值的配对检验（配对 t / Wilcoxon）请在统计部分报告；y_label 数据级覆盖可选（默认「测量值」；x 轴=条件名不设 xlabel）。",
    "venn": "venn: 韦恩图（2~4 集合；4 集合为椭圆布局 v2.8）；JSON sets 为元素列表（自动求交并）或全部区域计数；"
            "默认等圆示意、区域数字精确；--area 按计数比例绘制（Euler，2 集合解析解/"
            "3 集合最优拟合）。",
    "cluster_heatmap": "cluster_heatmap: 聚类热图；数据格式同 heatmap（matrix），行列按 Ward 层次"
                       "聚类重排（顺序写入 stderr/alt）；行数上限 3000；v2.3 暂不含树状图面板。",
    "upset": "upset: UpSet 交集图（≥5 集合推荐，venn 2~4 集合的标准后继；组学多基因集/"
             "多标签共现）；JSON sets 为元素列表（自动求交并）；top_n 展示前 N 个交集"
             "（默认 12，取 1~50）、sort=size|degree、min_size 过滤小交集；标题放 JSON "
             "title 字段；未展示交集只计入 stderr 事实行。",
    "raincloud": "raincloud: 雨云图（v4.9，第 27 号图型；分布三合一：KDE 半小提琴云+箱线五数概括+"
                 "抖动原始点雨）；schema 同 violin；x_label/y_label 数据级轴标题可选（v8.2.4）；--stats 通用；jitter(0~0.3)/cloud_scale(0~2.0，0=藏云)；零方差/单点组云退化并告知。",
    "slope": "slope: 斜率图（两时点/两组对比）；JSON items={名称:[前值,后值]}+left_label/right_label；title 可选（子集展示时必须写明抽样口径，如『增量最大的 4 只（全组 16 只）』）；--show-gap 标差值。",
    "volcano": "volcano: 火山图；JSON log2fc+pvalue 两数组必填（names/fc_cut/p_cut/top/highlight_genes 可选）；highlight_genes 指定必标靶基因（加粗+描边突出，与 Top-N 合并并自动二维碰撞避让，v8.2.1）；阈值线与基因标注自动；轴标默认组学口径（log2 fold change / -log10 p-value），其他数据域可用 --xlabel/--ylabel 覆盖。",
    "rmst": "rmst: RMST 限制平均生存时间；JSON groups={臂名: [[时间,事件 0/1]...]} 恰好两臂（契约同 km）+time_unit 时间单位；--rmst-tau 指定 τ（缺省=最小最大随访之半，与 stderr 披露一致）；自动输出每臂 RMST(95%CI)+ΔRMST。",
    "labbe": "labbe: L'Abbé 图（Meta 四件套）；JSON studies=[{name,events_t,n_t,events_c,n_c}...]（2x2 四格，非 trials）；est_measure=RR/OR；气泡面积∝研究权重；合并线=DL 随机效应。",
    "dumbbell": "dumbbell: 哑铃图（v5.1，第 30 号图型；每行两点 from→to+连接线，横向形态，"
                 "强调逐条目差距）；JSON from/to 必填等长、labels 可选、from_label/to_label 图例名；"
                 "sort=gap|input|to；show_values/show_gap 可选；严格两时点，>2 用 slope/line。",
    "calibration": "calibration: 校准曲线（v5.2，第 31 号图型；临床预测模型三件套之一，与 ROC/DCA 同生态）；"
                   "JSON bins=[{predicted,observed,n?,ci_lo?,ci_hi?}] 或 predicted/observed 平行数组；"
                   "hl_p 标注 Hosmer-Lemeshow p；smooth=true 插值参考线；等比坐标+理想对角线。",
    "dca": "dca: 决策曲线分析（v5.2，第 32 号图型；净收益 vs 阈值概率）；JSON thresholds 严格升序"
           "(0,1)+models=[{name,net_benefit}]（1~6 个）；prevalence 画理论全部干预线或 treat_all "
           "显式数组；show_none 默认画不干预 0 线；净收益定义 Vickers。",
    "nomogram": "nomogram: 列线图（v5.3，第 33 号图型；预测模型查表尺：变量计分→Total Points→结局概率）；"
                "JSON variables=[{name,ticks[2~12],labels?,points_at?}]（points_at 缺省线性 0~100）+outcome_scales="
                "[{label,ticks,points_at}]（1~3，总积分口径）；total_points_max 可选；引擎只可视化不拟合，"
                "points 请来自已拟合模型（R rms::nomogram 等）。",
    "rcs": "rcs: 限制性立方样条/非线性剂量反应曲线（v5.4，第 34 号图型）；JSON points=[{value,est,ci_lo,ci_hi}]"
           "（≥5 网格点，来自已拟合样条模型，引擎不拟合）；ref 参照值、log_y 默认对数轴（HR/OR）、"
           "hline_at 覆盖参照水平、hist=false 关底部 rug；曲线偏离参照水平=存在非线性关联。",
    "subgroup": "subgroup: 亚组分析森林图（v5.5，第 35 号图型；各层效应+P 交互一图呈现）；"
                "JSON subgroups=[{name,p_interaction?,levels=[{name,est,ci_low,ci_high,n?,p?}]}]"
                "（1~12 组×2~8 层）+overall 可选（底部菱形）；est_label 定无效线（HR/OR/RR=1，MD/SMD=0）；"
                "log_x 默认 true；引擎只可视化不拟合。",
    "ridgeline": "ridgeline: 山脊图/joyplot（v5.0，第 29 号图型；多组 KDE 密度纵向堆叠部分重叠，"
                 "一屏看分布逐组移动/变形）；JSON: {\"labels\": [组名自上而下], \"datasets\": "
                 "{组名: [数值数组]}}（datasets=组名→数组的字典，与 violin 系列字典同构）；"
                 "overlap(0~0.95) 调重叠、sort=median 按中位数排；单值组退化为标记线并告知。",
    "swimmer": "swimmer: 游泳图（v4.10，第 28 号图型；临床试验逐例时长）；JSON end 必填（>0，单位自定）、"
               "start/names/group 可选（RECIST 类别着色同 waterfall）、milestones 里程碑圆点（可晚于条端）、"
               "ongoing 端部箭头（持续中）、ref_lines 地标虚线；sort=duration|input。",
    "waterfall": "waterfall: 肿瘤缓解瀑布图（v4.8，第 26 号图型；每例自基线最佳变化%）；"
                 "JSON change 必填（缩小为负）、names/group 可选（RECIST 类别着色+图例）、"
                 "pr_cut=-30/pd_cut=20 阈值虚线（仅无 group 分桶模式绘制）、sort=desc|input、y_label 可选；--show-values 柱端数值；"
                 "着色未给 group 时按阈值分桶（缓解蓝/稳定灰/进展橙）。",
    "galbraith": "galbraith: Galbraith 径向图（Meta 异质性，漏斗图姊妹图）；JSON 同 funnel（studies name/effect/se，效应取 log 值）；est_label=OR/HR/RR 默认画效应量弧线，MD/SMD 自动关；stderr 报固定效应 b/DL 合并/I²/离群名单。",
    "rob": "rob: 偏倚风险交通灯图（v6.1，第 39 号图型；robvis 同款）；JSON 需 studies=[{name, judgements:{域: 判定}}]（2~50 项，判定 Low/Some concerns/High/No information 中英均可），domains 可选（缺省取自首研究键序），weights 可选各域摘要权重；Overall 列只入网格不入摘要；stderr 报各域加权占比。真实示例 examples/realworld/evidence_rob2_metformin.json。",
    "cif": "cif: 竞争风险累计发生率（Aalen-Johansen）；JSON 需 time+event 两等长数组（0=删失 1=目标事件 ≥2=竞争事件编号），cause_labels 命名各因、time_unit 时间单位；compare_km（auto=有竞争事件才画）叠加 1−KM 高估对照虚线，percent 百分轴；多臂分组请用 -t km。",
    "beeswarm": "beeswarm: 蜂群散点（v8.4.1 第 43 号图型）——groups={组名:[数值...]}；点按值排布并水平错位避免重叠，show_median 画中位横线，sort=median|name|none；小样本分布对比优于箱线（保留全部原始点）。",
    "bump": "bump: 排名变迁图（v8.4.1 第 44 号图型）——labels=[期...]、ranks={系列:[名次...]}（1=顶部）、x_label/y_label 轴题可配；折线+圆点、两端直标系列名；适合榜单/排名随时间的升降叙事。",
    "dotplot": "dotplot: 气泡点阵图（v8.5.0 第 45 号图型）——rows×cols 网格，size=面积（如表达比例）、color=颜色（如 z-score）；threshold 隐藏过小点；size_label/value_label 图例标题；row_side=left/right 行标签侧；italic_rows 斜体；col_groups=[{label,cols(连续),color?}] 列分组带（v8.5.3）；row_groups=[{label,rows(连续),color?}] 行分组带（v8.5.4）；复合图例（色条+尺寸）。",
    "dendrogram": "dendrogram: 层次聚类树状图；matrix 或 linkage_matrix（scipy linkage）",
    "treemap": "treemap: 矩形树图（v9.2.0 第 47 号）——labels+values[/groups] 或 items（面积=数值占比，group/value 两种着色）",
    "hexbin": "hexbin: 六边形密度箱图（v9.2.0 第 48 号）——x+y（≥30 点，色深=六边形网格计数）",
}


DEMO_DATA = {
    "bar": {"labels": ["TNF抑制剂", "IL-6抑制剂", "JAK抑制剂", "IL-1抑制剂", "CTLA-4融合"], "series": {"应答率(%)": [62, 55, 48, 40, 35], "缓解率(%)": [28, 22, 20, 15, 10]}},
    "hbar": {"labels": ["TNF抑制剂", "IL-6抑制剂", "JAK抑制剂", "IL-1抑制剂", "CTLA-4融合"], "series": {"ACR50应答率(%)": [62, 55, 48, 40, 35]}},
    "stacked_bar": {"labels": ["队列A", "队列B", "队列C"], "percentage": True, "series": {"缓解": [45, 38, 30], "部分缓解": [25, 30, 28], "无缓解": [30, 32, 42]}},
    "heatmap": {"rows": ["IL-6", "TNF-α", "CRP", "ESR"], "cols": ["IL-6", "TNF-α", "CRP", "ESR"],
                "matrix": [[1.0, 0.72, 0.85, 0.68], [0.72, 1.0, 0.65, 0.60], [0.85, 0.65, 1.0, 0.75], [0.68, 0.60, 0.75, 1.0]]},
    "line": {"labels": ["0周", "4周", "8周", "12周", "16周"], "series": {"TNF抑制剂": [5.8, 4.2, 3.5, 3.0, 2.6], "联合治疗": [5.9, 3.8, 2.8, 2.2, 1.8]}},
    "scatter": {"x": [2, 4, 8, 12, 16, 20, 24, 28], "y": [45, 38, 28, 22, 18, 15, 12, 10], "groups": ["应答者"] * 4 + ["非应答者"] * 4},
    "forest": {"labels": ["Smith 2023", "Tanaka 2023", "Brown 2022", "王明 2024"], "estimates": [0.72, 0.80, 0.75, 0.65], "ci_low": [0.55, 0.62, 0.56, 0.48], "ci_high": [0.94, 1.03, 1.00, 0.84], "overall": {"estimate": 0.73, "ci_low": 0.6, "ci_high": 0.88}},
    "km": {"groups": {"治疗组": [[0, 1], [6, 0.8], [12, 0.7], [18, 0.6], [24, 0.55]], "对照组": [[0, 1], [6, 0.9], [12, 0.75], [18, 0.6], [24, 0.45]]}, "log_rank": {"p": 0.03}, "x_label": "随访时间（月）", "y_label": "生存概率"},
    "roc": {"curves": [{"fpr": [0.0, 0.1, 0.2, 0.4, 0.6, 1.0], "tpr": [0.0, 0.6, 0.8, 0.9, 0.95, 1.0], "label": "模型A", "auc": 0.92}, {"fpr": [0.0, 0.2, 0.4, 0.6, 0.8, 1.0], "tpr": [0.0, 0.4, 0.6, 0.75, 0.85, 1.0], "label": "模型B", "auc": 0.85}], "x_label": "假阳性率", "y_label": "真阳性率"},
    "violin": {"datasets": {"组A": [1.2, 2.3, 2.1, 3.0, 2.8, 3.5], "组B": [2.0, 2.4, 3.1, 3.8, 4.2, 4.0], "组C": [3.0, 3.2, 3.8, 4.5, 4.8, 5.2]}, "y_label": "测量值"},
    "box": {"datasets": {"组A": [1.2, 2.3, 2.1, 3.0, 2.8, 3.5], "组B": [2.0, 2.4, 3.1, 3.8, 4.2, 4.0]}, "y_label": "测量值"},
    "slope": {"left_label": "基线", "right_label": "12 周", "title": "两药与对照组 12 周对比", "items": {"药物A": [72, 85], "药物B": [65, 61], "对照": [70, 71]}},
    "volcano": {"log2fc": [-2.3, -1.4, -1.1, -0.4, 0.2, 0.6, 1.2, 1.6, 2.4], "pvalue": [3e-4, 0.012, 0.04, 0.5, 0.8, 0.3, 0.02, 3e-5, 8e-7], "names": ["SLC6A4", "MAOA", "FKBP5", "NR3C1", "CRH", "AVP", "BDNF", "COMT", "HTR1A"]},
    "raincloud": {"labels": ["活动期", "低活动", "对照"], "y_label": "测量值", "datasets": {"活动期": [12.1, 14.2, 15.8, 13.4, 16.1, 12.9, 14.8, 13.9], "低活动": [6.2, 7.1, 5.8, 6.9, 7.5, 6.4, 5.5, 7.0], "对照": [3.1, 2.8, 3.5, 3.0, 2.6, 3.3, 3.2, 2.9]}},
    "upset": {"title": "五组学平台差异基因交集", "sets": {
        "转录组": ["TP53", "KRAS", "EGFR", "BRCA1", "MYC", "PTEN", "NRAS", "PIK3CA", "ALK"], "蛋白组": ["TP53", "EGFR", "MYC", "AKT1", "KRAS", "ERBB2", "PTEN"],
        "甲基化": ["TP53", "BRCA1", "CDKN2A", "MGMT", "PTEN", "RB1"], "eQTL": ["KRAS", "PIK3CA", "PTEN", "AKT1", "MAP2K1", "EGFR"], "GWAS": ["TP53", "BRCA1", "ERBB2", "ATM", "CHEK2", "PALB2"]}},
    "dumbbell": {"labels": ["中心A", "中心B", "中心C", "中心D", "中心E", "中心F"], "from": [32, 41, 28, 45, 38, 24], "to": [58, 63, 49, 66, 60, 47], "from_label": "基线", "to_label": "12周", "show_gap": True},
    "calibration": {"predicted": [0.06, 0.14, 0.24, 0.35, 0.47, 0.58, 0.71, 0.85], "observed": [0.08, 0.11, 0.28, 0.33, 0.51, 0.55, 0.76, 0.81],
                    "ci_lo": [0.02, 0.05, 0.19, 0.24, 0.40, 0.43, 0.63, 0.67], "ci_hi": [0.19, 0.21, 0.40, 0.45, 0.62, 0.67, 0.86, 0.90], "n": [58, 64, 71, 77, 69, 61, 52, 38], "hl_p": 0.42},
    "dca": {"thresholds": [0.05, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85],
            "models": [{"name": "模型A+年龄", "net_benefit": [0.152, 0.133, 0.124, 0.112, 0.095, 0.073, 0.048, 0.022, -0.001]},
                       {"name": "模型B", "net_benefit": [0.148, 0.126, 0.110, 0.093, 0.072, 0.050, 0.027, 0.006, -0.011]}],
            "prevalence": 0.18, "x_label": "阈值概率"},
    "nomogram": {"variables": [
        {"name": "年龄（岁）", "ticks": [40, 50, 60, 70, 80]}, {"name": "肿瘤大小（cm）", "ticks": [1, 2, 3, 5, 8], "points_at": [0, 25, 45, 70, 100]},
        {"name": "分化程度", "ticks": ["高", "中", "低"], "points_at": [0, 35, 100]}, {"name": "淋巴结转移", "ticks": ["无", "有"], "points_at": [0, 60]}],
        "outcome_scales": [
        {"label": "3 年无病生存", "ticks": [0.9, 0.7, 0.5, 0.3], "points_at": [55, 120, 190, 260]},
        {"label": "5 年无病生存", "ticks": [0.9, 0.7, 0.5, 0.3], "points_at": [45, 100, 160, 230]}],
        "total_points_max": 320, "x_label": "Points 点数"},
    "rcs": {"points": [{"value": 40, "est": 1.02, "ci_lo": 0.72, "ci_hi": 1.45}, {"value": 45, "est": 0.94, "ci_lo": 0.74, "ci_hi": 1.19}, {"value": 50, "est": 0.88, "ci_lo": 0.76, "ci_hi": 1.02}, {"value": 55, "est": 1.05, "ci_lo": 0.93, "ci_hi": 1.19}, {"value": 60, "est": 1.38, "ci_lo": 1.15, "ci_hi": 1.66}, {"value": 65, "est": 1.79, "ci_lo": 1.36, "ci_hi": 2.36}],
            "ref": 50, "x_label": "年龄（岁）", "y_label": "HR（对数轴）"},
    "subgroup": {"subgroups": [
        {"name": "年龄", "p_interaction": 0.48, "levels": [
            {"name": "<65 岁", "n": 120, "est": 0.72, "ci_low": 0.55, "ci_high": 0.94, "p": 0.015}, {"name": "≥65 岁", "n": 98, "est": 0.81, "ci_low": 0.58, "ci_high": 1.13, "p": 0.22}]},
        {"name": "性别", "p_interaction": 0.71, "levels": [
            {"name": "男", "n": 126, "est": 0.69, "ci_low": 0.52, "ci_high": 0.91, "p": 0.008}, {"name": "女", "n": 92, "est": 0.84, "ci_low": 0.60, "ci_high": 1.18, "p": 0.32}]},
        {"name": "PD-L1 表达", "p_interaction": 0.03, "levels": [
            {"name": "TPS≥50%", "n": 84, "est": 0.55, "ci_low": 0.39, "ci_high": 0.78, "p": 0.001}, {"name": "TPS<50%", "n": 134, "est": 0.86, "ci_low": 0.67, "ci_high": 1.10, "p": 0.23}]}],
        "overall": {"n": 218, "est": 0.75, "ci_low": 0.61, "ci_high": 0.92, "p": 0.007}, "est_label": "HR", "x_label": "PFS HR（免疫治疗 vs 化疗）"},  # subgroup 已带 x_label
    "ridgeline": {"labels": ["基线", "4周", "8周", "12周"], "overlap": 0.55, "x_label": "测量值", "y_label": "组别",
                  "datasets": {"基线": [42, 48, 52, 55, 58, 60, 63, 65, 68, 72, 78, 85, 42, 50, 56, 61, 66, 70, 74, 80], "4周": [28, 33, 38, 41, 45, 48, 52, 55, 58, 62, 68, 30, 36, 43, 49, 54, 60, 65], "8周": [18, 22, 26, 30, 33, 37, 41, 45, 49, 54, 20, 25, 31, 39, 47, 52], "12周": [12, 15, 19, 23, 27, 31, 36, 41, 46, 14, 18, 24, 33, 43]}},
    "waterfall": {"change": [-72.4, -65.1, -58.9, -52.0, -41.8, -32.1, -24.5, -15.2, -8.9, -3.4, 0.8, 12.6, 25.3, 41.7, 52.0],
                   "names": [f"P{i:03d}" for i in range(1, 16)],
                   "group": ["PR", "CR", "PR", "PR", "PR", "PR", "SD", "SD", "SD", "SD", "SD", "SD", "PD", "PD", "PD"]},
    "swimmer": {"end": [38.9, 34.2, 30.5, 26.1, 22.4, 18.7, 15.9, 12.3, 9.8, 6.4, 4.1, 2.2],
                "names": [f"P{i:03d}" for i in range(1, 13)],
                "group": ["CR", "CR", "PR", "PR", "PR", "PR", "SD", "SD", "SD", "PD", "PD", "PD"],
                "milestones": [[8.2], [9.5], [6.1], [7.0], [10.2], [], [5.5], [], [], [], [], []], "ongoing": [True, True, True, False, True, False, False, False, False, False, False, False], "ref_lines": [12, 24]},
    "dual_axis": {"labels": ["0周", "4周", "8周", "12周"], "left": {"DAS28": [5.8, 4.2, 3.5, 3.0]}, "right": {"CRP(mg/L)": [42, 30, 22, 16]}},
    "flow": {"layout": "chain", "nodes": [{"id": "A", "label": "纳入", "sublabel": "n=240", "color": "#2E5E8F"}, {"id": "B", "label": "随机分组", "sublabel": "1:1", "color": "#FFB627"}, {"id": "C", "label": "干预", "sublabel": "12 周", "color": "#6BA776"}, {"id": "D", "label": "随访", "sublabel": "48 周", "color": "#5BA0A0"}], "edges": [{"from": "A", "to": "B"}, {"from": "B", "to": "C", "label": "ITT"}, {"from": "C", "to": "D"}, {"from": "D", "to": "B", "label": "脱落再入组", "dashed": True}]},
    "prisma": {"records_identified": 128, "duplicates_removed": 23, "records_excluded": 61, "reports_not_retrieved": 3, "exclusion_reasons": {"人群不符": 5, "干预不符": 7, "数据不可用": 4}, "studies_included": 25},
    "lollipop": {"values": [64, 51, 43, 38, 31, 27, 22, 18], "labels": ["IL-6 信号通路", "TNF 信号通路", "JAK-STAT", "TLR 受体", "补体级联", "抗原呈递", "NK 细胞毒性", "中性粒细胞脱颗粒"], "sizes": [86, 64, 52, 47, 38, 33, 28, 21], "group": ["免疫核心"]*4 + ["辅助通路"]*4, "base": 0, "horizontal": True, "sort": "value", "show_values": True, "x_label": "−log10(P) 富集显著性"},
}


# ── v6.7.0：旗标域注册表（--list-flags 数据源；与 limits.md 冲突表同源对齐） ──
# 域内=旗标对该图型生效；域外=传了会被 [ignored] 显式告知或拒绝（见 limits §〇/§二）。
def add_sig_auto_arg(parser):
    """
    v7.0.0：--sig-auto 注册（两两全自动检验+bracket；封装在 af_shared 同 sig-bracket）。
    """
    parser.add_argument("--sig-auto", action="store_true",
                        help="全自动组间显著性（box/violin/raincloud）：自动两两检验（Shapiro 判常态 → Welch t / Mann-Whitney U）并画分层 bracket；bar 等聚合图请用 comparisons + --sig-bracket")

def add_sig_bracket_arg(parser):
    """
    v6.9.0：--sig-bracket 旗标注册（封装在 af_shared，gen_figure 行预算零压力）。
    """
    parser.add_argument("--sig-bracket", action="store_true",
                        help="组间显著性括号（bar/grouped_bar/box/violin）：数据携带 comparisons=[{a,b,p}] 时自动画分层 bracket+星号")


def add_to_mermaid_arg(parser):
    """v8.1.9：--to-mermaid 双向导出注册（封装在 af_shared 守 gen_figure 行预算）。"""
    parser.add_argument("--to-mermaid", default=None, metavar="FILE.mmd|-",
                        help="将 -t flow 语义 JSON 导出为标准 Mermaid flowchart 语法（'-' 输出到 stdout，可省略 -o；v8.1.9）")

_FLAG_DOMAINS = {
    "--stats": (("box", "violin", "raincloud", "forest", "subgroup"),
                "box/violin/raincloud=auto|multi|bootstrap；forest/subgroup=cox"),
    "--compare": (("roc",), None),
    "--egger": (("funnel",), None),
    "--hatch": (("bar", "grouped_bar", "stacked_bar", "hbar"), "bar 系"),
    "--order": (("bar", "grouped_bar", "stacked_bar", "hbar", "line", "scatter"), "按族"),
    "--normalize": (("bar", "grouped_bar", "hbar", "horizontal_bar", "stacked_bar", "line"), "bar 系/line"),
    "--arena": (("bar",), "仅单系列竖向 bar；atlas 默认主题下默认关闭（v8.3.6），其他主题 v7.7 默认启用；--arena on 启用（冠军=最高柱）、off 关闭、\"名称\" 指定冠军"),
    "--sig-auto": (("box", "violin", "raincloud"), "全自动两两检验+bracket（原始分布数据）"),
    "--sig-bracket": (("bar", "grouped_bar", "box", "violin"), "组间显著性括号（comparisons 字段）"),
    "--peak-label": (("line",), None),
    "--cmap": (("heatmap", "cluster_heatmap", "dotplot"), None),
    "--vmin": (("heatmap", "cluster_heatmap", "dotplot"), None),
    "--vmax": (("heatmap", "cluster_heatmap", "dotplot"), None),
    "--annot": (("heatmap",), "on|auto|off：格内数值标注（auto=大矩阵自动隐藏，v7.9.1）"),
    "--cell-edge": (("heatmap",), "格线描边（v7.9.1；低对比色阶下保结构）"),
    "--discrete": (("heatmap",), "离散色阶（ListedColormap+BoundaryNorm，有序离散标度；v7.9.1）"),
    "--trend": (("scatter",), None),
    "--show-ratio": (("grouped_bar",), None),
    "--ratio-base": (("grouped_bar",), None),
    "--downsample": (("cluster_heatmap",), None),
    "--rmst-tau": (("rmst",), None),
    "--gate": (("diagram", "flow"), "basic|strict：strict=三层 bbox 断言（节点×边标签×箭头），违规 exit 2"),
    "--flow-hops": (("diagram", "flow"), "on|off：交叉处画跳线弧号（默认 off；v8.1.5）"),
    "--from-mermaid": (("flow",), "mermaid flowchart 源文件直通导入（可省 -d；v8.0.6）"),
    "--to-mermaid": (("flow",), "flow 语义 JSON 导出标准 mermaid flowchart 语法（可省 -o；v8.1.9）"),
    "--cox-time": (("forest", "subgroup"), None),
    "--cox-event": (("forest", "subgroup"), None),
    "--cox-cols": (("forest", "subgroup"), None),
    "--subgroup-vars": (("subgroup",), None),
    "--treatment": (("subgroup",), None),
    "--cut": (("subgroup",), None),
    "--no-risk-table": (("km",), None),
    "--risk-times": (("km",), None),
    "--no-median": (("km",), None),
}
_FLAGS_UNIVERSAL = ("--title --xlabel --ylabel --subtitle --source --style --theme --journal "
                    "--column --size --width --height --dpi --format --multi-format --cjk "
                    "--legend/--no-legend --legend-loc --legend-outside --show-values --summary "
                    "--verify --doctor --audit --repro --pub-ready --timeout --retries --debug --palette "
                    "--semantic --font --palette-family "
                    "--explain --suggest --list-types --list-themes --batch --pipeline")


_ALIAS_TO_CANON = {"horizontal_bar": "hbar", "boxplot": "box", "survival": "km"}


def list_flags_query(chart_type, valid_types):
    """--list-flags：输出某图型的专属旗标（域内）与域外旗标（[ignored] 预告）。

    chart_type=None 时输出全图型专属旗标速览；未知图型抛 ValueError（调用方 exit 1）。
    valid_types=引擎注册表清单（GENerators 键），由调用方传入避免循环依赖。"""
    if chart_type is None:
        lines = ["各图型专属旗标（通用旗标对所有图型可用：" + _FLAGS_UNIVERSAL + "）："]
        for f, (dom, note) in _FLAG_DOMAINS.items():
            lines.append(f"  {f}: {'/'.join(dom)}" + (f"（{note}）" if note else ""))
        return "\n".join(lines)
    canon = _ALIAS_TO_CANON.get(chart_type, chart_type)
    if chart_type not in valid_types:
        raise ValueError(f"未知图型 '{chart_type}'——用 --list-types 查看全部图型")
    mine, others = [], []
    for f, (dom, note) in _FLAG_DOMAINS.items():
        if canon in dom:
            mine.append(f + (f"（{note}）" if note else ""))
        else:
            others.append(f"{f}[{'/'.join(dom)}]")
    lines = [f"图型 {chart_type} 的旗标域：",
             f"  专属/生效：{' '.join(mine) if mine else '（无专属旗标）'}",
             "  域外（传入会被 [ignored] 显式告知，不生效）：",
             f"    {' '.join(others)}",
             f"  通用旗标：{_FLAGS_UNIVERSAL}"]
    return "\n".join(lines)



_FLAG_CHART_TYPES = tuple({t for dom, _ in _FLAG_DOMAINS.values() for t in dom})


# ── v8.3.8 字体栈与字号层级 ──────────────────────────────────────────
# 字体家族按「优先→度量兼容回退」顺序解析；--font 只改家族，不改字号。
FONT_STACKS = {
    "sans": ["DejaVu Sans", "Noto Sans", "Liberation Sans"],
    "helvetica": ["Helvetica", "Nimbus Sans", "Liberation Sans", "DejaVu Sans"],
    "arial": ["Arial", "Liberation Sans", "Nimbus Sans", "DejaVu Sans"],
    "serif": ["DejaVu Serif", "Liberation Serif", "Times New Roman"],
}


def resolve_font_family(name):
    """返回 (可用家族, 回退链, 是否发生回退)。matplotlib 缺字体时 findfont 会告警。"""
    from matplotlib import font_manager as fm
    key = str(name or "sans").strip().lower()
    stack = FONT_STACKS.get(key, FONT_STACKS["sans"])
    for i, fam in enumerate(stack):
        try:
            fm.findfont(fam, fallback_to_default=False)
            return fam, stack, i > 0
        except Exception:
            continue
    return "DejaVu Sans", stack, True


def apply_font_choice(font):
    """v8.3.8：--font 落地（auto/None 不动作）；自动首选缺失时回退并 stderr 披露。"""
    if not font or str(font).strip().lower() == "auto":
        return None, False
    import matplotlib.pyplot as plt
    fam, stack, fell = resolve_font_family(font)
    if fam in FONT_STACKS["serif"]:
        cur = [f for f in plt.rcParams.get("font.serif", []) if f != fam]
        plt.rcParams["font.serif"] = [fam] + cur
        plt.rcParams["font.family"] = ["serif"]
    else:
        cur = [f for f in plt.rcParams.get("font.sans-serif", []) if f != fam]
        plt.rcParams["font.sans-serif"] = [fam] + cur
    if fell:
        print(f"[font] {font} 首选不可用，回退 {fam}（{'→'.join(stack)}）", file=sys.stderr)
    return fam, fell


def apply_palette_spec(args, data, theme, pal):
    """v8.4.3：--palette-file 品牌/自定义配色 + --export-palette 导出。

    文件 schema：{"name": "...", "colors": ["#..", ...],
                  "roles": {"treatment": "#..", ...},   # 角色→品牌 hex
                  "charts": {"line": ["#.."], ...}}     # 按图型覆盖
    优先级：显式 --palette > charts[当前图型] > colors > 主题；roles 作为
    语义角色的品牌覆盖（仅 atlas 语义层使用）。导出写 `<file>` JSON（色板+度量）。"""
    import json as _json
    import os as _os
    import sys as _sys
    path = getattr(args, "palette_file", None)
    cli_pal = bool(pal)  # 显式 --palette：整份文件（含 roles）让位
    if path:
        if cli_pal:
            print("[ignored] --palette-file 被显式 --palette 覆盖（CLI 优先）", file=_sys.stderr)
        try:
            with open(path, encoding="utf-8") as f:
                spec = _json.load(f)
        except Exception as e:
            print(f"ERROR: --palette-file 读取失败：{e}", file=_sys.stderr)
            raise SystemExit(2)
        _re = __import__("re")
        _hexok = lambda c: isinstance(c, str) and bool(_re.fullmatch(r"#[0-9a-fA-F]{6}", c))
        if not isinstance(spec, dict):
            print("ERROR: --palette-file 顶层必须是 JSON 对象", file=_sys.stderr)
            raise SystemExit(2)
        charts = spec.get("charts") or {}
        if not isinstance(charts, dict):
            print("ERROR: --palette-file 的 charts 必须是对象（{图型: [hex,...]}）", file=_sys.stderr)
            raise SystemExit(2)
        for _k, _v in charts.items():
            if not isinstance(_v, list) or not _v or not all(_hexok(c) for c in _v):
                print(f"ERROR: --palette-file 的 charts.{_k} 必须是 #RRGGBB 列表", file=_sys.stderr)
                raise SystemExit(2)
        _cols = spec.get("colors")
        if _cols is not None and (not isinstance(_cols, list) or not _cols
                                  or not all(_hexok(c) for c in _cols)):
            print("ERROR: --palette-file 的 colors 必须是 #RRGGBB 列表", file=_sys.stderr)
            raise SystemExit(2)
        use = charts.get(getattr(args, "type", "")) or _cols
        if use and not cli_pal:
            pal = [str(c) for c in use]
            theme = dict(theme)
            theme["colors"] = pal
            print(f"[palette-file] {spec.get('name', _os.path.basename(path))}："
                  f"{getattr(args, 'type', '?')} 使用 {len(pal)} 色", file=_sys.stderr)
        if charts and not cli_pal and getattr(args, "type", "") not in charts:
            print(f"[palette-file] charts 无 {getattr(args, 'type', '?')} 键"
                  f"（可用: {', '.join(sorted(charts))}），回落 colors", file=_sys.stderr)
        roles = spec.get("roles")
        if roles is not None:
            if not isinstance(roles, dict) or not all(
                    isinstance(k, str) and _hexok(v) for k, v in roles.items()):
                print("ERROR: --palette-file 的 roles 必须是 {角色: #RRGGBB}", file=_sys.stderr)
                raise SystemExit(2)
        if isinstance(roles, dict) and roles and not cli_pal:
            theme = dict(theme)
            theme["role_overrides"] = {str(k): str(v) for k, v in roles.items()}
            print(f"[palette-file] 语义角色品牌覆盖 {len(roles)} 项", file=_sys.stderr)
    exp = getattr(args, "export_palette", None)
    if exp:
        try:
            import af_palette as _pf
            cols = [str(c) for c in (pal or theme.get("colors") or [])]
            _pm = _pf.palette_metrics(cols) if cols else {}
            rep = {"name": theme.get("theme_key"), "colors": cols,
                   "grayscale_min_delta_l": round(_pm["grayscale"]["delta_l"], 1) if _pm else None,
                   "cvd": _pm.get("cvd", {}) if _pm else {},
                   "roles": dict(_pf.SEMANTIC_ROLES, **(theme.get("role_overrides") or {}))}
            with open(exp, "w", encoding="utf-8") as f:
                _json.dump(rep, f, ensure_ascii=False, indent=1)
            print(f"[palette-export] {exp}（{len(cols)} 色 + 度量）", file=_sys.stderr)
        except Exception as e:
            print(f"WARNING: --export-palette 写入失败：{e}", file=_sys.stderr)
    return theme, pal, data


def audit_accessibility(fig, theme, args=None):
    """v8.4.0：--a11y-report 可访问性报告（写 <out>.a11y.json + stderr 摘要）。

    文本对比：渲染一次画布，按文本 bbox **外扩 3px 的外环**采样真实底色再算
    WCAG（外环避开字形笔画；白底 4.5:1；≥18pt 或 ≥14pt 粗体 3:1）。
    文本按 (内容, 颜色, 位置) 去重；画布外的幻影文本跳过。
    色板：主题声明色板的全对灰度最小 ΔL* 与 CVD 最小 ΔE00（Machado-2009 模拟）；
    `used_colors` 列本图数据层实际颜色（patch/collection/LineCollection + 图像
    按格采样），热图另报 `cmap`。"""
    if args is None or not getattr(args, "a11y_report", False):
        return None
    import json as _json
    import os as _os
    import sys as _sys
    from matplotlib.text import Text as _Txt
    from matplotlib.colors import to_hex
    import numpy as _np
    try:
        import af_palette as _pf
    except ImportError:
        return None
    arr = None
    renderer = None
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        arr = _np.asarray(fig.canvas.buffer_rgba())[:, :, :3].astype(float) / 255.0
    except Exception:
        arr = None
    fw, fh = (fig.get_size_inches() * fig.dpi) if renderer is not None else (0, 0)

    def _sample_bg(tx):
        if arr is None or renderer is None:
            return None
        try:
            bb = tx.get_window_extent(renderer)
        except Exception:
            return None
        h, w = arr.shape[0], arr.shape[1]
        pts = []
        pad = 3.0
        for fx in (0.0, 0.25, 0.5, 0.75, 1.0):
            for fy in (0.0, 0.5, 1.0):
                px = int(bb.x0 - pad + (bb.x1 - bb.x0 + 2 * pad) * fx)
                py = int(h - (bb.y0 - pad + (bb.y1 - bb.y0 + 2 * pad) * fy))
                if 0 <= px < w and 0 <= py < h:
                    patch = arr[max(0, py - 1):py + 2, max(0, px - 1):px + 2].reshape(-1, 3)
                    pts.append(_np.median(patch, axis=0))
        if not pts:
            return None
        med = _np.median(_np.array(pts), axis=0)
        return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in med)

    probs, texts, seen = [], [], set()
    for ax in getattr(fig, "axes", []):
        try:
            _fc = ax.get_facecolor()
            axbg = to_hex(_fc) if _fc[3] > 0.1 else "#ffffff"
        except Exception:
            axbg = "#ffffff"
        for tx in ax.findobj(_Txt):
            s = (tx.get_text() or "").strip()
            if not s or not tx.get_visible():
                continue   # 空文本 / 隐藏刻度（matplotlib 预置的不可见 label）
            try:
                bb = tx.get_window_extent(renderer) if renderer is not None else None
            except Exception:
                bb = None
            if bb is not None and (bb.width <= 0.1 or bb.height <= 0.1):
                continue   # 未渲染/零尺寸文本（matplotlib 内部占位）
            if bb is not None and fw > 0 and (bb.x1 < 0 or bb.y1 < 0 or bb.x0 > fw or bb.y0 > fh):
                continue   # 画布外幻影文本（被裁掉的刻度等）
            key = (s, str(tx.get_color()), round((bb.x0 if bb else 0) / 4), round((bb.y0 if bb else 0) / 4))
            if key in seen:
                continue
            seen.add(key)
            try:
                c = to_hex(tx.get_color())
            except Exception:
                continue
            bg = _sample_bg(tx) or axbg
            cr = _pf.contrast_ratio(c, bg)
            fs = float(tx.get_fontsize())
            _fw = tx.get_fontweight()
            bold = str(_fw).lower() in ("bold", "heavy", "black")
            if not bold and isinstance(_fw, (int, float)):
                bold = _fw >= 600
            need = 3.0 if (fs >= 18 or (fs >= 14 and bold)) else 4.5
            rec = {"text": s[:40], "color": c, "bg": bg, "size": round(fs, 1),
                   "contrast": round(cr, 2), "need": need,
                   "x": round(bb.x0, 1) if bb else None, "y": round(bb.y0, 1) if bb else None}
            if _pf._rel_lum(c) > 0.8:
                rec["on_dark_fill"] = True
            texts.append(rec)
            if cr < need:
                probs.append(f"文本 {s[:24]!r} 对比 {cr:.2f} < {need}（{c} on {bg}）")
    pal_stats = {}
    key = theme.get("theme_key") if isinstance(theme, dict) else None
    pal = (_pf.PALETTES.get(key) if key else None)
    if pal:
        _pm = _pf.palette_metrics(pal)
        pal_stats = {"scope": "theme", "grayscale_min_delta_l": round(_pm["grayscale"]["delta_l"], 1),
                     "grayscale_worst_pair": _pm["grayscale"]["pair"],
                     "grayscale_warning": _pm["grayscale"]["delta_l"] < 6.0,
                     "cvd_problems": _pm["cvd_problems"], "cvd": _pm["cvd"],
                     "cvd_metric": _pm["cvd_metric"]}
        if pal_stats["grayscale_min_delta_l"] < 5.0:
            probs.append(f"色板全对灰度最小 ΔL* {pal_stats['grayscale_min_delta_l']} < 5")
    used, cmap_name = [], None
    for ax in getattr(fig, "axes", []):
        for im in getattr(ax, "images", []):
            try:
                cmap_name = getattr(im.get_cmap(), "name", cmap_name)
            except Exception:
                pass
            if arr is None:
                continue
            try:
                _ext = im.get_extent()
                (_x0, _y0) = ax.transData.transform((_ext[0], _ext[2]))
                (_x1, _y1) = ax.transData.transform((_ext[1], _ext[3]))
                h, w = arr.shape[0], arr.shape[1]
                nx = min(6, max(2, int(abs(_x1 - _x0) // 30)))
                ny = min(4, max(2, int(abs(_y1 - _y0) // 30)))
                for i in range(nx):
                    for j in range(ny):
                        px = int(min(_x0, _x1) + abs(_x1 - _x0) * (i + 0.5) / nx)
                        py = int(h - (min(_y0, _y1) + abs(_y1 - _y0) * (j + 0.5) / ny))
                        if 0 <= px < w and 0 <= py < h:
                            v = arr[py, px]
                            used.append("#%02x%02x%02x" % tuple(int(round(t * 255)) for t in v))
            except Exception:
                continue
        for pt in getattr(ax, "patches", []):
            try:
                used.append(to_hex(pt.get_facecolor()))
            except Exception:
                pass
        for col in getattr(ax, "collections", []):
            try:
                for fc in list(col.get_facecolor()):
                    used.append(to_hex(fc))
            except Exception:
                pass
        for ln in getattr(ax, "lines", []):
            try:
                used.append(to_hex(ln.get_color()))
            except Exception:
                pass
    seen_u, used_list = set(), []
    for hx in used:
        if hx in seen_u:
            continue
        seen_u.add(hx)
        try:
            if _pf._rel_lum(hx) > 0.97:
                continue
        except Exception:
            continue
        used_list.append({"color": hx, "contrast_white": round(_pf.white_contrast(hx), 2)})
    rep = {"version": (args.__dict__.get("version") if hasattr(args, "__dict__") else None),
           "theme": key, "unique_texts": len(texts), "texts": texts[:300],
           "palette": pal_stats, "used_colors": used_list[:40], "cmap": cmap_name,
           "problems": probs,
           "note": "文本对比按渲染后 bbox 外环采样底色（避开字形）；已按内容/颜色/位置去重并跳过画布外幻影文本；palette.scope=theme 为声明色板（未必全部用在本图）"}
    out = getattr(args, "out", None)
    path = None
    if out:
        path = _os.path.splitext(out)[0] + ".a11y.json"
        try:
            with open(path, "w", encoding="utf-8") as f:
                _json.dump(rep, f, ensure_ascii=False, indent=1)
        except OSError:
            path = None
    print(f"[a11y] {len(texts)} 处文本审计，{len(probs)} 个问题"
          + (f"；报告 {path}" if path else ""), file=_sys.stderr)
    for p in probs[:6]:
        print(f"[a11y] {p}", file=_sys.stderr)
    return rep


def apply_xtick_rotation(fig, rot):
    """v8.3.9：--xtick-rotate 固定 x 刻度角度（auto=不动作）；锁定后禁用自动降级。"""
    if rot in (None, "", "auto"):
        return
    try:
        r = int(rot)
    except (TypeError, ValueError):
        return
    for ax in getattr(fig, "axes", []):
        for l in ax.get_xticklabels():
            l.set_rotation(r)
            l.set_ha("right" if r in (30, 45) else "center")
        ax._af_xtick_locked = True




def _tm_containment_drop(ax):
    """v9.2.0 AF-4 后防线：treemap 文本 bbox ⊆ 宿主格 bbox ±0.5px 终检（post-layout 精确判据，
    与评审探针同款）；超界文本直接撤除（设计内弃字优于出格）。返回撤除数。"""
    _dpi0 = ax.figure.dpi
    _dpi = getattr(ax, "_af_treemap_contain_dpi", None)
    try:
        if _dpi and int(_dpi) != int(_dpi0):
            ax.figure.set_dpi(int(_dpi))  # AF-5：交付分辨率下测量（100dpi hinting 取整使测宽偏小 ~2%）
        ax.figure.canvas.draw()
        ren = ax.figure.canvas.get_renderer()
    except Exception:
        return 0
    pboxes = [p.get_window_extent(renderer=ren) for p in ax.patches]
    drop = []
    for t in ax.texts:
        tb = t.get_window_extent(renderer=ren)
        tcx, tcy = (tb.x0 + tb.x1) / 2, (tb.y0 + tb.y1) / 2
        host = next((pb for pb in pboxes
                     if pb.x0 <= tcx <= pb.x1 and pb.y0 <= tcy <= pb.y1), None)
        if host is not None and not (tb.x0 >= host.x0 - 0.5 and tb.x1 <= host.x1 + 0.5
                                     and tb.y0 >= host.y0 - 0.5 and tb.y1 <= host.y1 + 0.5):
            drop.append(t)
    for t in drop:
        t.remove()
    if _dpi and int(_dpi) != int(_dpi0):
        ax.figure.set_dpi(_dpi0)  # 恢复画布 dpi（savefig 显式传 dpi 不受影响）
    if drop:
        print(f"treemap containment 终检：撤除 {len(drop)} 处超界文本（弃字优于出格）", file=sys.stderr)
    return len(drop)


def dotplot_rowgroups_terminal_check(fig, clip_guard=False):
    for _ax in fig.axes:  # v9.2.0 treemap containment 终检（post-layout；标记由 gen_treemap 设置）
        if getattr(_ax, "_af_treemap_contain", False):
            _tm_containment_drop(_ax)
    """v8.5.4 B-1 终检（dotplot 行分组）：版面定稿后实测真实几何（AA2：重排前 251px→终态 75px，
    升档判定必须在定稿后）。四类缺陷一律显式报错，绝不静默出厂互压：
      ①分组标签×行标签相压；②x 刻度全部 0° 且互压——用户未锁角度时自动升档 45°（斜排 bbox
      交错属正常，不作判据），锁定 0° 仍互压则报错；③色条标题×尺寸图例标题/色条刻度相压
      （窄版特有）；④行标签（y 刻度）相邻互压。
    clip_guard=True（journal 固定画布）另查⑤文本渲染框超出画布——超出即内容被裁（AA3 §6.1
    实证色条标题顶部裁切静默出厂）；非 journal 保存走 bbox_inches='tight' 自动扩边，不启用。"""
    for _ax in getattr(fig, "axes", []):
        if not getattr(_ax, "_af_rowgroups_check", False):
            continue
        try:
            fig.canvas.draw()
            _ren = fig.canvas.get_renderer()
        except Exception:
            continue

        def _bb(t):
            return t.get_window_extent(renderer=_ren)

        def _hit(b1, b2):
            return b1.x1 > b2.x0 and b1.x0 < b2.x1 and b1.y1 > b2.y0 and b1.y0 < b2.y1

        for _a in [_bb(t) for t in _ax.texts]:
            for _b in [_bb(t) for t in _ax.get_yticklabels()]:
                if _hit(_a, _b):
                    raise ValueError("dotplot: row_groups 组名与行标签相压（当前画布放不下标签列）"
                                     "——请缩短组名或加宽画布（窄版式下中文组名通常仅 1～2 字可放下，"
                                     "建议拉丁短词或双栏）")
        _ticks = [t for t in _ax.get_xticklabels() if t.get_text()]
        _rots = {t.get_rotation() for t in _ticks}
        _bs = sorted([_bb(t) for t in _ticks], key=lambda b: b.x0)
        _gaps = [b2.x0 - b1.x1 for b1, b2 in zip(_bs, _bs[1:])]
        if _rots <= {0.0} and _gaps and min(_gaps) < 0.03 * fig.dpi:
            if getattr(_ax, "_af_xtick_locked", False):   # 用户 --xtick-rotate 锁定 0°：不得改角度
                raise ValueError("dotplot: row_groups 标签列挤窄矩阵，x 刻度标签互压——"
                                 "请用双栏版式 / 加宽画布 / --xtick-rotate 45，或缩短列标签")
            for t in _ticks:                              # 版面定稿后仍 0° 互压 → 自动升档 45°
                t.set_rotation(45)
                t.set_ha("right")
            fig.canvas.draw()
        # ③ 色条标题 × 尺寸图例标题/色条刻度（窄版特有互压；只查带标记轴所在图）
        _lg = _ax.get_legend()
        _lt = _lg.get_title() if _lg is not None else None
        for _o in getattr(fig, "axes", []):
            if _o is _ax:
                continue
            _pairs = []
            _cl = _o.yaxis.get_label()
            if _cl.get_text():
                _pairs.append(_cl)
                _pairs += [t for t in _o.get_yticklabels() if t.get_text()]
            if _lt is None or not _lt.get_text():
                continue
            _ltb = _bb(_lt)
            for _t2 in _pairs:
                if _t2.get_text() and _hit(_ltb, _bb(_t2)):
                    raise ValueError("dotplot: 窄版式下尺寸图例标题与色条文字相压——请加宽画布 / 用双栏版式，"
                                     "或缩短 size_label/value_label")
        # ④ 行标签（y 刻度）相邻互压
        _yb = sorted([_bb(t) for t in _ax.get_yticklabels() if t.get_text()], key=lambda b: b.y0)
        for b1, b2 in zip(_yb, _yb[1:]):
            if _hit(b1, b2):
                raise ValueError("dotplot: row_groups 行标签相邻互压（画布高度不足）——请加高画布或减少行数")
        if clip_guard:   # ⑤ 画布四边裁切守卫：文本渲染框出画布=内容丢失（AA3 §6.1 实证通道）
            _cw, _ch = fig.canvas.get_width_height()
            for _o in [_ax] + [_o2 for _o2 in getattr(fig, "axes", []) if _o2 is not _ax]:
                _texts = list(_o.texts) + list(_o.get_xticklabels()) + list(_o.get_yticklabels())
                _texts += [_o.xaxis.get_label(), _o.yaxis.get_label(), _o.title]
                for t in _texts:
                    if not t.get_text():
                        continue
                    _tb2 = _bb(t)
                    if _tb2.x0 < -0.5 or _tb2.y0 < -0.5 or _tb2.x1 > _cw + 0.5 or _tb2.y1 > _ch + 0.5:
                        raise ValueError("dotplot: row_groups 版式下有文字超出画布（内容会被裁切：%s…）"
                                         "——请加宽/加高画布或用双栏版式" % t.get_text()[:10])


def type_scale(base):
    """v8.3.8 字号令牌：标题 +1 / 轴题 = base / 刻度与图例 −1 / 注释 ≥5.5。"""
    return {"title": base + 1.0, "axis": base, "tick": max(5.0, base - 1.0),
            "legend": max(5.0, base - 1.0), "annot": max(5.5, base - 1.0)}


# ── v8.3.1 AF93：细元素对比度自适应（AF54/AF42，单一真源） ─────────────
def _rgb01(color):
    """hex/#rgb/(r,g,b) → 0~1 三元组；不可解析返回 None。"""
    if isinstance(color, str):
        c = color.strip()
        if c.startswith("#"):
            if len(c) == 4:
                c = "#" + "".join(ch * 2 for ch in c[1:])
            if len(c) >= 7:
                try:
                    return tuple(int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
                except ValueError:
                    return None
        return None
    try:
        return tuple(float(v) for v in color[:3])
    except (TypeError, ValueError):
        return None


def _rel_lum(rgb):
    def _lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (_lin(max(0.0, min(1.0, c))) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def lstar_of(color):
    """CIELAB L*（0~100，D65）；用于 AF54 细元素亮度门。"""
    rgb = _rgb01(color)
    if rgb is None:
        return None
    y = _rel_lum(rgb)
    return 116.0 * (y ** (1.0 / 3.0)) - 16.0 if y > 0.008856 else 903.3 * y


def white_contrast(color):
    """对白底 WCAG 对比度（1~21）；不可解析返回 None。"""
    rgb = _rgb01(color)
    if rgb is None:
        return None
    return 1.05 / (_rel_lum(rgb) + 0.05)


def stroke_safe(color, bg="#FFFFFF", min_ratio=3.0, max_l=55.0, target_l=None):
    """AF93：细元素（线/点/误差棒）用色对比度自适应——对底色 WCAG <min_ratio
    或 L*>max_l 时按亮度等比压暗（保持色相），直到两项同时达标；灰阶/不可解析
    原样返回。target_l 指定时压到该目标亮度（保序压缩，见 apply_stroke_contrast）。
    面积元素（柱/带/块填充）不调用本函数（豁免）。"""
    rgb = _rgb01(color)
    if rgb is None:
        return color
    if max(rgb) - min(rgb) < 0.06:  # 灰阶（轴线/网格/参考线）不动
        return color
    _tgt = max_l if target_l is None else max(0.0, min(float(max_l), float(target_l)))
    if (lstar_of(color) or 0) <= _tgt + 0.1 and (white_contrast(color) or 21) >= min_ratio:
        return color
    lo, hi = 0.0, 1.0  # 求「L* 恰为 _tgt 的最大亮度系数」
    for _ in range(30):
        mid = (lo + hi) / 2
        if lstar_of(tuple(c * mid for c in rgb)) <= _tgt:
            lo = mid
        else:
            hi = mid
    return "#%02x%02x%02x" % tuple(int(round(c * lo * 255)) for c in rgb)


def apply_stroke_contrast(fig, min_ratio=3.0, max_l=55.0, disclose=True):
    """AF93：保存前机械后处理——把图内所有「细元素」颜色（Line2D 线、LineCollection
    误差棒/区间线、PathCollection 散点面/边、图例中的线/点手柄）压暗到白底
    WCAG>=min_ratio 且 L*<=max_l；面积元素（Patch 填充/矩形图例手柄）豁免。
    多色保序：超标色按原始 L* 在 [25,55] 内等比落位（保留色间亮度差，防多色同压到
    55 后灰度不可分）。返回 {原色: 新色}；disclose=True 时向 stderr 打一行披露。"""
    from matplotlib.collections import LineCollection, PathCollection
    from matplotlib.colors import to_hex
    from matplotlib.lines import Line2D as _L2D
    changed = {}

    def _hexof(c):
        try:
            return (c if isinstance(c, str) else to_hex(c))
        except Exception:
            return None

    def _chromatic(h):
        rgb = _rgb01(h)
        return rgb is not None and max(rgb) - min(rgb) >= 0.06

    cand = set()

    def _add(c):
        h = _hexof(c)
        if h and _chromatic(h):
            cand.add(h)

    for ax in getattr(fig, "axes", []):
        for ln in ax.lines:
            if getattr(ln, "_af_keep_color", False):
                continue  # 与填充同色的装饰描边（山脊顶线等）不参与压暗
            _add(ln.get_color())
        for col in getattr(ax, "collections", []):
            try:
                if getattr(col, "_af_keep_color", False):
                    continue  # v8.5.0：色带编码散点（dotplot）与 colorbar 同色，不压暗
                if isinstance(col, LineCollection):
                    for c in col.get_colors():
                        _add(c)
                elif isinstance(col, PathCollection):
                    for c in list(col.get_facecolor()) + list(col.get_edgecolor()):
                        _add(c)
            except Exception:
                pass
        leg = ax.get_legend()
        if leg is not None:
            for h in (getattr(leg, "legend_handles", None) or getattr(leg, "legendHandles", []) or []):
                try:
                    if isinstance(h, _L2D):
                        _add(h.get_color())
                    elif isinstance(h, (LineCollection, PathCollection)):
                        for c in list(h.get_facecolor()):
                            _add(c)
                except Exception:
                    pass

    above = [h for h in cand if (lstar_of(h) or 0) > max_l
             or (white_contrast(h) or 21) < min_ratio]
    targets = {}
    if above:
        ls = [lstar_of(h) for h in above]
        lo, hi = min(ls), max(ls)
        for h, l in zip(above, ls):
            targets[h.lower()] = (max_l if hi - lo < 1e-6
                                  else 25.0 + (l - lo) / (hi - lo) * (max_l - 25.0))

    def _fix(c):
        h = _hexof(c)
        if not h or not _chromatic(h):
            return None
        new = stroke_safe(h, min_ratio=min_ratio, max_l=max_l,
                          target_l=targets.get(h.lower()))
        return new if new != h else None

    def _fix_list(colors):
        out, hit = [], False
        for c in colors:
            n = _fix(c)
            if n:
                changed[_hexof(c) or "#?"] = n
                out.append(n); hit = True
            else:
                out.append(c)
        return out, hit

    for ax in getattr(fig, "axes", []):
        for ln in ax.lines:
            if getattr(ln, "_af_keep_color", False):
                continue
            try:
                c = ln.get_color(); n = _fix(c)
                if n:
                    ln.set_color(n); changed[_hexof(c) or "#?"] = n
            except Exception:
                pass
        for col in getattr(ax, "collections", []):
            try:
                if getattr(col, "_af_keep_color", False):
                    continue  # v8.5.0：色带编码散点（dotplot）豁免压暗（须与 colorbar 同色）
                if isinstance(col, LineCollection):
                    colors, hit = _fix_list(list(col.get_colors()))
                    if hit:
                        col.set_color(colors)
                elif isinstance(col, PathCollection):
                    fc, hit_f = _fix_list(list(col.get_facecolor()))
                    if hit_f:
                        col.set_facecolor(fc)
                    ec, hit_e = _fix_list(list(col.get_edgecolor()))
                    if hit_e:
                        col.set_edgecolor(ec)
            except Exception:
                pass
        leg = ax.get_legend()
        if leg is not None:
            for h in (getattr(leg, "legend_handles", None) or getattr(leg, "legendHandles", []) or []):
                try:
                    if isinstance(h, _L2D):
                        c = h.get_color(); n = _fix(c)
                        if n:
                            h.set_color(n); changed[_hexof(c) or "#?"] = n
                    elif isinstance(h, (LineCollection, PathCollection)):
                        fc, hit_f = _fix_list(list(h.get_facecolor()))
                        if hit_f:
                            h.set_facecolor(fc)
                except Exception:
                    pass

    if disclose and changed:
        import sys as _sys
        _parts = []
        for _o, _n in list(changed.items())[:4]:
            _lo, _ln = lstar_of(_o), lstar_of(_n)
            _parts.append(f"{_o}→{_n}"
                          + (f"（L* {_lo:.0f}→{_ln:.0f}）" if _lo is not None and _ln is not None else ""))
        print("细元素对比度自适应：" + "，".join(_parts)
              + ("…" if len(changed) > 4 else "") + "（白底 WCAG≥3.0、L*≤55；面积元素豁免）",
              file=_sys.stderr)
    return changed


def measure_text_width(ax, text, fontsize, fontproperties=None):
    """v9.1.0 排版工艺：matplotlib renderer 实测文字宽度（替代硬编码系数）。
    返回宽度（数据坐标）。用于标签列宽/注释框尺寸的精确计算。
    fontproperties（v9.2.0）：文本将挂 CJK 字体时必须传入同款字体实测——
    默认字体测宽 + CJK 兜底换 Noto 后实际更宽，是 treemap 子行出格的根因。"""
    if getattr(ax.figure.canvas, "_renderer", None) is None:
        ax.figure.canvas.draw()  # 未渲染过的 canvas 实测宽不稳定（实测差 2×）——先按真实状态建 renderer
    t = ax.text(0, 0, text, fontsize=fontsize)  # 挂真实 figure（裸 Text 无 figure 引用，get_window_extent 取 dpi 即崩）
    if fontproperties is not None:
        t.set_fontproperties(fontproperties)  # 同款 CJK 字体
        t.set_fontsize(fontsize)  # AF-4：fp 自带 size=10 会踩掉设计字号——测量必须按真字号
    try:
        bbox = t.get_window_extent(renderer=ax.figure.canvas.get_renderer())
    finally:
        t.remove()
    inv = ax.transData.inverted()
    x0, _ = inv.transform((bbox.x0, bbox.y0))
    x1, _ = inv.transform((bbox.x1, bbox.y1))
    return abs(x1 - x0)


def legend_place(ax, theme, chart_type, cjk_fp=None):
    """v9.1.0 排版工艺：主流程图例放置。atelier+stacked_bar → 右上外置：
    measure_text_width 实测最长图例文字（数据坐标）→ 收 subplots right 让出外置带，
    并置 fig._af_legend_outside 令牌（保存前 tight_layout 跳过，防重排把图例压回轴内）。
    其余图型/主题 loc='best' 原行为（Judge V 9.1.0：死变量 _leg_outside 真实现）。
    返回 'outside' 或 'best'。"""
    fs_l = type_scale(theme["font_size"])["legend"]
    kw = dict(fontsize=fs_l, framealpha=0.9, prop=cjk_fp if cjk_fp else None)
    handles, labs = ax.get_legend_handles_labels()
    if chart_type == "stacked_bar" and theme.get("theme_key") == "atelier" and labs:
        w_max = max((measure_text_width(ax, s, fs_l) for s in labs), default=0.0)
        xa, xb = ax.get_xlim()
        w_frac = w_max / max(xb - xa, 1e-9)
        right_new = max(0.62, 0.92 - min(0.28, w_frac * 1.4 + 0.05))
        ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), **kw)
        ax.figure.subplots_adjust(right=right_new)
        ax.figure._af_legend_outside = True
        return "outside"
    ax.legend(loc='best', **kw)
    return "best"


def apply_theme_craft(theme):
    """v8.6.0 图面工艺注入：theme 携带 craft 键（ink/ink_muted/hairline/grid_color）
    时经 rcParams 全局生效——墨阶文字/刻度、发丝轴线、安静网格色宽。
    旧主题无键→零变化（返回 False）。显式覆盖文字色的图型样式不受影响。"""
    ink = (theme or {}).get("ink")
    if not ink:
        return False
    import matplotlib as _M
    _M.rcParams.update({
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": (theme or {}).get("ink_muted", ink),
        "ytick.color": (theme or {}).get("ink_muted", ink),
        "xtick.labelcolor": ink,
        "ytick.labelcolor": ink,
        "axes.edgecolor": (theme or {}).get("hairline", ink),
        "axes.linewidth": 0.8,
        "grid.color": (theme or {}).get("grid_color", "#d9d2c6"),
        "grid.linewidth": 0.6,
    })
    if (theme or {}).get("facecolor"):
        _M.rcParams["figure.facecolor"] = (theme or {}).get("facecolor")
        _M.rcParams["axes.facecolor"] = (theme or {}).get("facecolor")
        _M.rcParams["savefig.facecolor"] = (theme or {}).get("facecolor")
    return True


def apply_protagonist_arg(args, theme):
    """v8.7.0 主角系统 CLI 解析：返回传给绘图层的 protagonist 值或 None。

    规则：显式 --protagonist 名称/索引直传；"auto" 直传；未设时仅 atelier 默认
    主题下的多系列主角图型（line/grouped_bar/scatter）auto 开（剂量语域）；
    显式色彩意图（--palette/--palette-family/alternate/_semantic_applied）与非
    默认主题一律忽略并 stderr 披露。"""
    protag = getattr(args, "protagonist", None)
    blocked = (getattr(args, "palette", None)
               or getattr(args, "palette_file", None)  # v8.7.1 前哨：品牌逐图配色=显式意图（TestV80403 实锤）
               or getattr(args, "palette_family", None) is not None
               or getattr(args, "alternate", False)
               or (theme or {}).get("_semantic_applied")
               or (theme or {}).get("theme_key") not in ("atlas", "atelier"))
    if protag is not None and blocked:
        print("[ignored] --protagonist 与显式色彩意图/非默认主题互斥", file=sys.stderr)
        return None
    # v8.7.1 前哨：auto 默认分支同样受 blocked 管辖（TestV80403 实锤——palette-file
    # 品牌逐图配色曾被 atelier 自动主角 mute 掉第二系列色）
    if (protag is None and not blocked
            and (theme or {}).get("theme_key") == "atelier"
            and getattr(args, "style", None) is None
            and getattr(args, "type", None) in ("line", "grouped_bar", "scatter")):
        return "auto"
    return protag


def apply_area_tint(fig, theme, disclose=True, skip=False):
    """v8.6.0 剂量架构保存前 pass（theme['area_fill']=='tint' 且 skip=False 才生效）：
    把「面积标记」（Rectangle/Polygon/Wedge 且面色恰=主题系列色）改写为 tint_fill
    浅填充 + edge_tone 同色相深描边。线条/散点/色带编码点不经本 pass（非 Patch 或
    豁免旗）；alpha 填充（山脊/软高亮）跳过——本来就软；面色不等于系列色的装饰元素
    （分组底色带=首色混白 80%、tint 梯）天然不匹配、不误伤。图例 Patch 手柄同规则
    改写，保证图例与数据同源（§8 教训）。skip=True=显式色彩意图（语义角色/自定义
    色板/alternate/arena）下不稀释用户指定色——语义「一色一义」跨面板契约优先。
    返回 {原色: 新填充色}。"""
    if skip or not theme or theme.get("area_fill") != "tint":
        return {}
    from matplotlib.colors import to_hex
    from matplotlib.patches import Patch as _Patch, Polygon as _Poly
    from matplotlib.patches import Rectangle as _Rect, Wedge as _Wedge
    import af_palette as _P
    series = {c.lower() for c in (theme.get("colors") or [])}
    _ex = theme.get("_protag_exempt")  # v8.7.0：主角色不 tint（主角=最深，衬托才浅）
    exempt = {(_ex if isinstance(_ex, str) else _ex).lower()} if _ex else set()
    series -= exempt
    changed = {}

    def _tint_one(p):
        try:
            fc = p.get_facecolor()
            if len(fc) == 4 and fc[3] < 0.99:
                return
            h = to_hex(fc).lower()
        except Exception:
            return
        if h not in series:
            return
        fill = _P.tint_fill(h)
        p.set_facecolor(fill)
        p.set_edgecolor(_P.edge_tone(h))
        if (p.get_linewidth() or 0) < 0.9:
            p.set_linewidth(0.9)
        changed[h] = fill

    for ax in getattr(fig, "axes", []):
        for p in list(getattr(ax, "patches", [])):
            if isinstance(p, (_Rect, _Poly, _Wedge)):
                _tint_one(p)
        leg = ax.get_legend()
        if leg is not None:
            for hd in (getattr(leg, "legend_handles", None)
                       or getattr(leg, "legendHandles", []) or []):
                if isinstance(hd, _Patch):
                    _tint_one(hd)

    if disclose and changed:
        import sys as _sys
        _parts = ["%s→%s" % (o, n) for o, n in list(changed.items())[:4]]
        print("面积剂量 tint：" + "，".join(_parts)
              + ("…" if len(changed) > 4 else "") + "（面积标记浅填充+同色相深描边）",
              file=_sys.stderr)
    return changed
