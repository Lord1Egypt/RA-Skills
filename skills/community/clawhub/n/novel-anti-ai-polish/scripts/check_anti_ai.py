#!/usr/bin/env python3
"""
通用中文网文去 AI 味双引擎体检脚本（纯 Python 标准库，零第三方依赖）。

核心架构（单章 ~15ms，无需 GPU / 深度学习框架）：
1. Engine 1 — 650 部前 LLM 经典网文压缩 3-gram 统计语言模型（assets/classic_lm_640.json.gz，仅 348KB）：
   - O(N) 计算每 500 字滑窗与 650 部真人经典的字符交叉熵偏离（H_650）；
2. Engine 2 — 650 部经典小说 12 维物理结构、去镜头化认知语流与 650 本书真人骨架检测：
   - 同步检测叙述「着」过载、AI 剧场/分镜词、650 本真书对话标签与粘合词、句尾「了。」疲劳、
     现代 LLM 伪口癖、口癖刷分过载（防 Goodhart）以及连续【】系统公文框；
   - 输出每滑窗风险值 pred ∈ [0, 1]、分诊结论（PASS / LOCAL_EDIT / FULL_REWRITE）与定点修改处方。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import json
import math
import os
import re
import statistics
import sys
import time
from collections import Counter

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)
from clean_anti_ai import clean_text as _clean_text_fn, configure_stdio_utf8, read_text_auto, write_text_utf8  # noqa: E402
LM_CANDIDATES = [
    os.path.join(_SCRIPT_DIR, "..", "assets", "classic_lm_640.json.gz"),
    os.path.join(_SCRIPT_DIR, "..", "assets", "classic_lm_640.json"),
    os.path.join(_SCRIPT_DIR, "..", "data", "classic_lm_640.json.gz"),
    os.path.join(_SCRIPT_DIR, "..", "data", "classic_lm_640.json"),
]
_LM_CACHE = None


def get_classic_lm():
    global _LM_CACHE
    if _LM_CACHE is None:
        for path in LM_CANDIDATES:
            if os.path.exists(path):
                if path.endswith(".gz"):
                    with gzip.open(path, "rt", encoding="utf-8") as f:
                        _LM_CACHE = json.load(f)
                else:
                    with open(path, "r", encoding="utf-8") as f:
                        _LM_CACHE = json.load(f)
                break
    return _LM_CACHE


LM_FILTER_RE = re.compile(r"[^\u4e00-\u9fff，。！？“”]")
COG_RE = re.compile(r"觉得|以为|知道|明白|寻思|其实|倒是|本来|不过|说白了|按理说|说到底|毕竟|反正|干脆|大概|多半|原本|似乎|或许|恐怕")
DRAMA_RE = re.compile(
    r"死死|猛地|浑身|冷汗|汗毛|直打鼓|咽了口|喉结|呼吸|滞了半拍|停了半拍|眼珠子|哆嗦|发虚|发紧|"
    r"发干|发白|发哑|发烫|发酸|发堵|弯得跟月牙|掩着嘴|噗嗤|结结巴巴|装神弄鬼|胡乱|慢悠悠|半透明|凭空|"
    r"一哆嗦|嗡了一下|炸起来|差点没|眼睁睁|明摆着|紧绷绷|圆润|饱满|弧度|轮廓|松弛感|压迫感|"
    r"小巧的下巴|微微挑起|亮漆面|黑蕾丝|过膝袜|大帐篷|笑眯眯|托了托下巴|吃定猎物|微微一倾|亲爱的宿主|接管调教|慢吞吞冲"
)
MICRO_ACT_RE = re.compile(r"[扯撑靠摸按晃扫盯抓缩托掩瞪滚攥埋撞弹]")


def calc_lm_bits(text: str) -> float:
    lm = get_classic_lm()
    if lm is None:
        return 8.5
    seq = LM_FILTER_RE.sub("", text)
    n = len(seq)
    if n < 10:
        return 8.5
    lp1, lp2, lp3 = lm["lp1"], lm["lp2"], lm["lp3"]
    unk1 = lm["meta"]["unk1"]
    tot = 0.0
    for i in range(n):
        if i >= 2:
            v3 = lp3.get(seq[i - 2 : i + 1])
            if v3 is not None:
                tot += -v3 * 0.01
                continue
        if i >= 1:
            v2 = lp2.get(seq[i - 1 : i + 1])
            if v2 is not None:
                tot += -v2 * 0.01 + 0.6
                continue
        tot += -lp1.get(seq[i], unk1) * 0.01 + 1.8
    return tot / n

# ==================== 1. 640部语料验证的真 AI 毒词清单（预编译单趟匹配） ====================
AI_TOOLTIP_PHRASES = [
    "基础数据", "基准值", "演进等级", "认知上限", "生理底座", "硬件层面", "硬件升级",
    "零熵增", "熵减价值", "推导闭环", "前置权限", "准入限制", "属性锁", "感应精度",
    "微弱淬炼", "逻辑心算速率", "物理铁壁", "终极隐喻", "精神分裂的谵妄", "神性文字",
    "极客冷硬美感", "学术不端", "高深学术专著", "前沿悬案", "泛化与严谨化",
    "系统性", "本质上", "底层逻辑", "核心痛点", "价值闭环", "全链路", "赋能",
    "综合来看", "多维度", "显著提升", "大幅缩减", "极度痴迷", "不可思议的",
    "无懈可击的逻辑", "文明推动贡献", "高强度专注", "能量代谢转化率", "生物电感应",
    "直觉建模", "逻辑链条长度", "表面微纳级", "拓扑结构与分子", "历史文献与主流",
    "形式化定义", "收敛阶误差讨论", "宇宙终极公理",
]

# 640部真人语料实测出现率 < 0.008/k 的纯正 RLHF / 网文 AI 毒词（不再误杀真人高频词 忍不住/微微一笑/紧接着/不由得）
AI_FORBIDDEN_WORDS = [
    "值得一提的是", "不仅如此", "与此同时", "同一时间", "综上所述", "总而言之", "毫无疑问",
    "显而易见", "由此可见", "不难发现", "换句话说", "换言之", "从某种意义上说",
    "毋庸置疑", "不可否认", "除此之外", "仿佛置身于", "令人震撼的是", "令人惊叹的是",
    "令人窒息", "内心掀起了惊涛骇浪", "眼底闪过一丝", "嘴角勾起一抹", "空气仿佛凝固",
]

AI_OPENERS = (
    "然而，", "但是，", "此外，", "另外，", "其次，", "首先，", "最后，", "总之，",
    "因此，", "所以说，", "不得不说，", "值得注意", "众所周知",
)

AI_TROPES_RE = re.compile(
    r"在[^，。！？]{2,12}里(?:均匀而沉稳地|静静地|缓缓地)流淌"
    r"|沙沙的(?:摩擦声|声响)|均匀的沙沙声"
    r"|未来的某一天[^，。！？]{2,16}敞开"
    r"|推开了[^，。！？]{1,10}的大门"
    r"|命运的齿轮[^，。！？]{0,12}转动"
    r"|一切(?:才刚刚开始|都变得不一样了)"
    r"|属于他的(?:时代|征途|传奇)"
    r"|嘴角(?:微微|缓缓)上扬"
    r"|背脊挺得笔直"
)
# v13.1 扩展：局部网文过渡/系统觉醒/AI狗血情绪与生理反应套话检测（覆盖 ch3 v13 NO.2 + test2 v1/v2 NO.2/NO.4）
SYSTEM_CLICHE_RE = re.compile(
    r"念头一动|心念一动|眼前(?:一下子)?亮了|眼前一亮|忍不住咂了咂嘴"
    r"|透着一股[^，。！？]{1,12}劲|透出一股|分得清清楚楚|这买卖是真的值"
    r"|眼睛自然先往|目光自然而然地|心中暗喜|迫不及待地|彻底改变了[^，。！？]{0,4}认知"
    r"|清脆的电子轻响|脑子正中央炸开|浑身的血[^，。！？]{0,6}冻住|空气[^，。！？]{0,4}像水波"
    r"|压了一块烧红的铁板|多巴胺[^，。！？]{0,4}肾上腺素|既不是[^，。！？]{2,12}也不是"
    r"|凭什么[^。！？]{4,40}凭什么"
    r"|喉结(?:猛地)?(?:上下)?滚了一下|呼吸(?:都跟着)?滞了半拍|连气都(?:好像)?停了半拍|呼吸(?:一|陡然)滞"
    r"|喉咙里滚出一声|死死抓紧了身下的|牙关咬得直响|眼眶(?:周围)?憋得又红又热"
    r"|猛地从[^，。！？]{1,8}弹坐起来|软糯(?:里头)?(?:又)?带着|精致得有点邪门"
    r"|饱满得有点夸张的轮廓|晃出一种[^，。！？]{1,10}味儿"
    r"|自己都没察觉的|无意识地|空落落的|又软又暖|痒丝丝|小梨涡|像夏夜|像颗|嘴角带着点|拉黑一条龙|半是[^，。！？]{1,4}半是"
)
SIMILE_RE = re.compile(r"(?:像是|好像|活像|仿佛|宛如|像只|像个|像条|像兜着|像被|像压了)")

TOOLTIP_RE = re.compile("|".join(re.escape(w) for w in AI_TOOLTIP_PHRASES))
FORBID_RE = re.compile("|".join(re.escape(w) for w in AI_FORBIDDEN_WORDS))
LOGIC_RE = re.compile("因为|所以|只要|要是|如果|虽然|不过|但是|可是|毕竟|哪怕|就算|既然|或者|不然|否则|省得")
SHIDE_RE = re.compile(r"是[^，。！？\n“”]{1,18}的")
DUIOU_RE = re.compile(
    r"(?:不是|并非|绝非|并没有|并未|没有|不再)[^，,。！？\n]{1,32}[，,]?而是"
    r"|(?:不只是|不仅|不但)[^，,。！？\n]{1,24}[，,]?(?:更是|而且|而是)"
    r"|反而是"
)
OUTLINE_BUREAU_RE = re.compile(
    r"首先[^，,。！？\n]{1,20}[，,]?然后"
    r"|表明了来意|说明了来意|自我介绍道"
    r"|进行了(?:打包|整理|汇总|补充|说明|回复|汇报|操作|对比|核对|检查|记录|修改)"
    r"|(?:其中包括|除此之外|与此同时)"
)
DE_SLOP_RE = re.compile(
    r"(?:微微|轻轻|缓缓|慢慢|深深|悄悄|默默|淡淡|冷冷|静静|用力|狠狠|仔细|认真|快速|迅速)的[\u4e00-\u9fff]{1,2}"
)
QUOTE_RE = re.compile(r"[“「][^”」\n]{1,400}[”」]")
SENT_SPLIT_RE = re.compile(r"[。！？!?]+")
CLAUSE_SPLIT_RE = re.compile(r"[，,。！？!?；：]+")
NON_ZH_RE = re.compile(r"[^\u4e00-\u9fff]")
DIGIT_RE = re.compile(r"\d+")
SOLO_ONO_RE = re.compile(r"^[嗡轰唰刷啪嗒咔哒咚嘭砰叮哗呼呵哈唉咦]{1,3}[！!。…—]*$")
NUM_LIST_RE = re.compile(r"^[（(]?[1-9一二三四五六七八九十][、.．)）]")
CATALOG_TOKEN_RE = re.compile(
    r"(?:(?:二十|三十|四十|五十|六十|七十|八十|九十|一百[一二三四五六七八九十]?|二百|三百|五百|一千|\d+)(?:个)?(?:真理点|积分|点数|点|金币|灵石|元石|贡献点)"
    r"|体验版|营养液|优化剂|扩展包|拓宽协议|改良配方|敏化液|加速算法|重塑|一级权限|二级资料库)"
)
MODAL_SET = set("呢吧啊呀嘛哦哈呗哇")

# ==================== 2. 8 大经典文风档案（640部真人语料 + 12轮朱雀校准） ====================
PROFILE_SOFTENERS = {
    "scifi_system": ["其实", "倒是", "反倒", "有点", "有些", "一下子", "挺", "差不多", "好像", "总算", "压根", "偏偏", "刚好", "正巧", "本来", "这会儿", "往后", "里头", "外头", "后头", "前头", "上头", "下头", "白搭", "算盘", "确实", "干脆", "多半", "大概", "并没有", "没想到", "这个时候"],
    "urban_realism": ["不过", "虽然", "有些", "倒也", "原本", "说白了", "本来", "顺手", "不由", "寻思", "倒是", "其实", "反倒", "有点", "差不多", "好像", "确实", "干脆", "索性", "多半", "居然", "竟然", "偏偏", "似乎", "压根", "总算", "这会儿", "反正", "实在", "并没有", "没想到", "这个时候"],
    "comedy_meta": ["反正", "好吗", "居然", "竟然", "莫名", "简直", "干脆", "索性", "顺口", "琢磨", "乐呵", "算了", "其实", "倒是", "反倒", "有点", "有些", "一下子", "挺", "好像", "压根", "偏偏", "并没有", "没想到", "这个时候"],
    "xuanhuan": ["便是", "竟是", "则是", "令得", "让得", "在此时", "方才", "未曾", "不由得", "忍不住", "微微", "隐隐", "渐渐", "顿时", "仿佛", "似乎", "或许", "恐怕", "毕竟", "居然", "竟然", "有些", "倒是", "这般", "此物", "陡然"],
    "xianxia": ["略一", "倒也", "多半", "大抵", "莫非", "竟有", "略显", "似乎", "恐怕", "毕竟", "其实", "倒是", "有些", "微微", "隐隐", "缓缓", "悄然", "方才", "未曾", "顿时", "竟然", "居然", "暗忖", "盘算", "寻思"],
    "mystery_fantasy": ["似乎", "隐约", "莫名", "居然", "看来", "姑且", "微微", "不动声色", "倒是", "反倒", "有点", "有些", "其实", "大概", "或许", "恐怕", "毕竟", "差不多", "偏偏", "竟然", "仿佛", "奇怪", "不对劲", "并没有", "没想到", "这个时候"],
    "history_wuxia": ["便是", "方才", "未曾", "岂敢", "何况", "罢了", "倒也", "颇为", "沉吟", "笑道", "呵呵", "有些", "不过", "倒是", "似乎", "居然", "竟然", "恐怕", "毕竟", "微微", "缓缓", "顿时"],
    "romance_literary": ["其实", "有点", "有些", "好像", "可是", "偏偏", "后来", "那会儿", "这会儿", "忽然", "居然", "索性", "大约", "大概", "明明", "倒是", "反倒", "差不多", "仿佛", "似乎", "毕竟", "干脆", "并没有", "没想到", "这个时候"],
}
PROFILE_SOFT_RE = {k: re.compile("|".join(re.escape(w) for w in v)) for k, v in PROFILE_SOFTENERS.items()}

PROFILES = {
    "scifi_system": {
        "label": "都市学霸/黑科技系统/轻科幻 (参照晨星LL + CH1/CH2 100% + v10 0.0646)",
        "avg_p": (31.0, 44.0), "p_cv": 0.42, "max_p_len": 98, "ultra_narr_max": 6.5,
        "avg_s": 37.5, "s_cv": 0.42, "avg_c_max": 13.5, "max_dry": 460,
        "ttr": 46.5, "bi": 6.3, "tri": 2.5, "shiyou_k": 22.0, "zn_ratio": 4.0, "ta_k": 2.5,
        "de_k": (31.5, 43.0), "le_k": (14.0, 25.5), "shide_k": (5.0, 12.0), "soft_k": 13.0, "logic_k": 5.5,
        "q_ratio": 14.0, "narr_excl_max": 0.5, "dunhao_k": 2.0,
        "win_de_min": 14, "win_le_min": 4, "win_sy": (9, 22), "win_ttr_max": 48.0,
        "win_avgp_max": 48.0, "win_avgs_max": 41.0, "win_scv_min": 0.33, "win_unarr_max": 12.0, "win_cat_hard": 12,
    },
    "urban_realism": {
        "label": "都市商战/工业年代/鉴宝职场 (参照齐橙/打眼/柳下挥)",
        "avg_p": (32.0, 48.0), "p_cv": 0.44, "max_p_len": 115, "ultra_narr_max": 4.5,
        "avg_s": 37.5, "s_cv": 0.48, "avg_c_max": 12.5, "max_dry": 480,
        "ttr": 47.0, "bi": 5.0, "tri": 1.5, "shiyou_k": 20.0, "zn_ratio": 1.5, "ta_k": 13.0,
        "de_k": (30.0, 42.5), "le_k": (13.0, 24.0), "shide_k": (4.5, 11.5), "soft_k": 10.0, "logic_k": 4.5,
        "q_ratio": 18.0, "narr_excl_max": 1.0, "dunhao_k": 1.8,
        "win_de_min": 13, "win_le_min": 3, "win_sy": (7, 22), "win_ttr_max": 49.5,
        "win_avgp_max": 52.0, "win_avgs_max": 41.5, "win_scv_min": 0.36, "win_unarr_max": 12.0, "win_cat_hard": 12,
    },
    "comedy_meta": {
        "label": "吐槽系统/二次元轻小说/网游群像 (参照会说话的肘子/远瞳/蝴蝶蓝)",
        "avg_p": (30.0, 47.0), "p_cv": 0.46, "max_p_len": 115, "ultra_narr_max": 8.0,
        "avg_s": 37.0, "s_cv": 0.50, "avg_c_max": 12.8, "max_dry": 480,
        "ttr": 47.5, "bi": 5.2, "tri": 1.8, "shiyou_k": 19.0, "zn_ratio": 1.5, "ta_k": 14.0,
        "de_k": (30.0, 43.0), "le_k": (12.5, 24.0), "shide_k": (4.5, 11.0), "soft_k": 10.0, "logic_k": 4.5,
        "q_ratio": 16.0, "narr_excl_max": 2.5, "dunhao_k": 1.5,
        "win_de_min": 13, "win_le_min": 3, "win_sy": (7, 22), "win_ttr_max": 50.0,
        "win_avgp_max": 52.0, "win_avgs_max": 41.5, "win_scv_min": 0.36, "win_unarr_max": 16.0, "win_cat_hard": 12,
    },
    "xuanhuan": {
        "label": "热血玄幻/东方异界爽文 (参照天蚕土豆/辰东/唐家三少/猫腻)",
        "avg_p": (29.0, 46.0), "p_cv": 0.48, "max_p_len": 120, "ultra_narr_max": 8.0,
        "avg_s": 36.5, "s_cv": 0.50, "avg_c_max": 12.0, "max_dry": 480,
        "ttr": 48.0, "bi": 5.0, "tri": 1.8, "shiyou_k": 18.0, "zn_ratio": 1.2, "ta_k": 15.0,
        "de_k": (30.0, 43.0), "le_k": (10.0, 22.0), "shide_k": (3.8, 10.5), "soft_k": 10.0, "logic_k": 4.0,
        "q_ratio": 16.0, "narr_excl_max": 2.0, "dunhao_k": 1.2,
        "win_de_min": 12, "win_le_min": 2, "win_sy": (6, 22), "win_ttr_max": 50.5,
        "win_avgp_max": 54.0, "win_avgs_max": 40.5, "win_scv_min": 0.38, "win_unarr_max": 18.0, "win_cat_hard": 12,
    },
    "xianxia": {
        "label": "凡人流/古典仙侠/稳健苟道 (参照忘语/耳根/鹅是老五)",
        "avg_p": (31.0, 48.0), "p_cv": 0.45, "max_p_len": 120, "ultra_narr_max": 5.5,
        "avg_s": 38.0, "s_cv": 0.48, "avg_c_max": 12.2, "max_dry": 500,
        "ttr": 48.0, "bi": 5.2, "tri": 1.6, "shiyou_k": 18.0, "zn_ratio": 1.2, "ta_k": 13.0,
        "de_k": (29.0, 42.5), "le_k": (11.5, 23.0), "shide_k": (3.5, 10.5), "soft_k": 9.5, "logic_k": 4.5,
        "q_ratio": 14.0, "narr_excl_max": 1.5, "dunhao_k": 1.2,
        "win_de_min": 12, "win_le_min": 3, "win_sy": (6, 22), "win_ttr_max": 50.5,
        "win_avgp_max": 54.0, "win_avgs_max": 41.5, "win_scv_min": 0.36, "win_unarr_max": 14.0, "win_cat_hard": 12,
    },
    "mystery_fantasy": {
        "label": "奇幻诡秘/悬疑推理/克苏鲁智斗 (参照爱潜水的乌贼/秦明/南派三叔)",
        "avg_p": (30.0, 47.0), "p_cv": 0.48, "max_p_len": 120, "ultra_narr_max": 9.0,
        "avg_s": 35.5, "s_cv": 0.50, "avg_c_max": 11.8, "max_dry": 480,
        "ttr": 48.5, "bi": 4.8, "tri": 1.6, "shiyou_k": 18.5, "zn_ratio": 1.2, "ta_k": 17.0,
        "de_k": (29.0, 42.5), "le_k": (12.0, 24.0), "shide_k": (4.0, 10.5), "soft_k": 9.5, "logic_k": 4.5,
        "q_ratio": 15.0, "narr_excl_max": 1.5, "dunhao_k": 1.8,
        "win_de_min": 12, "win_le_min": 3, "win_sy": (6, 22), "win_ttr_max": 51.0,
        "win_avgp_max": 52.0, "win_avgs_max": 40.5, "win_scv_min": 0.36, "win_unarr_max": 18.0, "win_cat_hard": 12,
    },
    "history_wuxia": {
        "label": "历史权谋/古典武侠/江湖侠气 (参照月关/更俗/凤歌/小椴)",
        "avg_p": (32.0, 50.0), "p_cv": 0.48, "max_p_len": 130, "ultra_narr_max": 6.0,
        "avg_s": 37.0, "s_cv": 0.50, "avg_c_max": 11.2, "max_dry": 520,
        "ttr": 49.0, "bi": 4.8, "tri": 1.6, "shiyou_k": 17.0, "zn_ratio": 1.0, "ta_k": 14.0,
        "de_k": (24.0, 39.0), "le_k": (11.0, 22.0), "shide_k": (3.0, 9.5), "soft_k": 8.5, "logic_k": 4.0,
        "q_ratio": 18.0, "narr_excl_max": 1.5, "dunhao_k": 1.8,
        "win_de_min": 10, "win_le_min": 2, "win_sy": (5, 22), "win_ttr_max": 51.5,
        "win_avgp_max": 56.0, "win_avgs_max": 41.5, "win_scv_min": 0.36, "win_unarr_max": 14.0, "win_cat_hard": 12,
    },
    "romance_literary": {
        "label": "都市言情/现实文学/非虚构散文 (参照顾漫/匪我思存/余华/路遥)",
        "avg_p": (30.0, 48.0), "p_cv": 0.48, "max_p_len": 130, "ultra_narr_max": 9.0,
        "avg_s": 34.0, "s_cv": 0.50, "avg_c_max": 11.2, "max_dry": 550,
        "ttr": 49.5, "bi": 4.5, "tri": 1.5, "shiyou_k": 17.0, "zn_ratio": 1.0, "ta_k": 19.0,
        "de_k": (28.0, 43.0), "le_k": (13.0, 26.0), "shide_k": (4.0, 11.5), "soft_k": 9.0, "logic_k": 4.0,
        "q_ratio": 14.0, "narr_excl_max": 1.5, "dunhao_k": 1.5,
        "win_de_min": 11, "win_le_min": 3, "win_sy": (6, 22), "win_ttr_max": 52.0,
        "win_avgp_max": 54.0, "win_avgs_max": 40.0, "win_scv_min": 0.36, "win_unarr_max": 18.0, "win_cat_hard": 14,
    },
}

# Backwards-compatible & Chinese aliases
PROFILE_ALIASES = {
    "urban": "urban_realism",
    "system": "scifi_system",
    "fanren": "xianxia",
    "mystery": "mystery_fantasy",
    "history": "history_wuxia",
    "wuxia": "history_wuxia",
    "romance": "romance_literary",
    "literary": "romance_literary",
    "comedy": "comedy_meta",
    "仙侠": "xianxia",
    "玄幻": "xuanhuan",
    "都市": "urban_realism",
    "现实": "urban_realism",
    "科幻": "scifi_system",
    "系统": "scifi_system",
    "悬疑": "mystery_fantasy",
    "奇幻": "mystery_fantasy",
    "历史": "history_wuxia",
    "武侠": "history_wuxia",
    "言情": "romance_literary",
    "文学": "romance_literary",
    "轻喜剧": "comedy_meta",
    "轻松": "comedy_meta",
    "搞笑": "comedy_meta",
}

_GENRE_HINTS = [
    ("xianxia", re.compile("灵气|灵石|丹炉|筑基|炼气|金丹|元婴|神识|玉简|宗门|道友|外门|长老|法宝|阵法|灵纹|剑意|剑气|暗渠|祖祠")),
    ("xuanhuan", re.compile("斗气|玄气|魂力|异火|武魂|帝国|圣域|血脉|妖兽|星辰之力|战技")),
    ("history_wuxia", re.compile("陛下|朝堂|大人|太守|将军|丞相|皇上|殿下|锦衣卫|江湖|镖局|掌柜|客栈|镖师|衙门|官府|微臣|下官")),
    ("mystery_fantasy", re.compile("尸检|法医|案发现场|嫌疑人|笔录|刑警|审讯|线索|诡异|序列|非凡|仪式|神明|教会|秘境|精神污染")),
    ("scifi_system", re.compile("系统|宿主|任务奖励|失败惩罚|属性面板|经验值|积分|光幕|提示音|技能点|新手任务|等级提升")),
    ("urban_realism", re.compile("地铁|公司|工位|手机|微信|房东|加班|合同|银行卡|写字楼|老板|同事|出租屋|咖啡|会议室")),
]

_TAGS_650_RE = re.compile(
    r"说道|笑道|问道|低声道|沉声道|点头道|摇头道|开口道|冷声道|淡淡道|叹了口气|点了点头|摇了摇头|皱了皱眉头|皱起了眉头|微微一愣|心中一动"
)
_GLUE_650_RE = re.compile(
    r"但是|所以|可是|然后|而且|为了|竟然|居然|似乎|自然|并不|不会|真的|所有|一些|非常|"
    r"并没有|还没有|没想到|有什么|为什么|这样的|的事情|的东西|的样子|这个时候|两个人|的时候|看到了|发现|听到|此时|这时"
)
_LLM_TELLS_RE = re.compile(
    r"顺手把|顺手|嘴角|眼皮|心里头|手里头|这会儿|压根|愣是|摆明了|不偏不倚|一屁股|直打颤|腿肚子|嗓门"
)
_PAD_BLOAT_RE = re.compile(r"之中|之下|之上|之内|的时候|此时此刻|一时间|这一刻")
_ARCHAIC_STIFF_RE = re.compile(r"已然|即今|之权|触及内部|通行经脉|颇为|甚是|倏然|蓦然|旋即|乃至于|何以见得")
_POLISH_GLITCH_RE = re.compile(
    r"但是却|虽然[^。！？\n]{0,16}但是却|不觉的|慢慢的[走说看站坐]|轻轻的[走说看放拍]|大庞大|箱子箱|根根针|微微微微|缓缓缓缓"
)
_LE_END_RE = re.compile(r"了[。！？]")
_BRACKET_BOX_RE = re.compile(r"【[^】]{2,120}】")
_ORIG_NUM_RE = re.compile(r"\d+(?:\.\d+)?%?|[一二三四五六七八九十百千万亿两半]{2,}[年月日天岁尺丈里寸斤两万亿阶层重境品]?")
_COMMON_ZH = frozenset("的一是不了在人有我他这个们中来上大为和地到以说时要就会可也你对生能而子那得于着下自之过发后里用道行所然家种事成方多经么去法学如都同现当没动面起看定天分还进好小部其些主样理心她本前开但因只从想实日军者意无力它与长把机十民第公此已工使情明性知全三又关点正业外将两高间由问很最重并物手应战向头文体政美相见被利什二等产或新己制身果加西斯月话合回特代内信表化老给世位次度门任常先海通教儿原东声提立及比员解水名真论处走义各入几口认条平系气题活尔更别打女变四神总何电数安少报才结反受目太量再感建务做接必场件计管期市直德资命山金指克许统区保至队形社便空决治展马科司五基眼书非则听白却界达光放强即像难且权思王象完设式色路记南品住告类求据程北边死张该交规万取拉格望觉术领共确传师观清今切院让识候带导争运笑飞风步改收根干造言联持组每济车亲极林服快办议往元英士证近失转夫令准布始怎呢存未远叫台单影具罗字爱击流备兵连调深商算质团红集百需价花党华城石级整府离况亚请技际约示复病息究线似官火断精满支视消越器容照须九增研写称企八功吗包片史委乎查轻易早曾除农找装广显吧阿李标谈吃图念六引历首医局突专费号另周较注语仅考落青随选列武红响虽推势参希岁林")


def detect_profile(text: str) -> str:
    """按文本关键词自动识别最匹配的 8 大题材统计档案。"""
    best_name, best_score = "urban_realism", 0
    for name, pat in _GENRE_HINTS:
        score = len(pat.findall(text))
        if score > best_score:
            best_name, best_score = name, score
    return best_name if best_score >= 2 else "urban_realism"


_CLICHE_STOP_2G = frozenset({
    "微微", "眼底", "嘴角", "空气", "呼吸", "喉结", "沉默", "声音", "神色", "视线", "目光", "表情",
    "动作", "时候", "东西", "事情", "没有", "已经", "开始", "一下", "起来", "出来", "进去", "过来",
    "过去", "心里", "手里", "脸上", "眼里", "身上", "眉头", "指尖", "手指", "掌心", "脚步", "身影",
    "片刻", "瞬间", "顿了", "轻声", "低声", "冷声", "淡淡", "缓缓", "轻轻", "慢慢", "忽然", "突然",
    "竟然", "居然", "似乎", "仿佛", "好像", "其实", "不过", "但是", "可是", "所以", "因为", "虽然",
})


def _calc_storyboard_chop(paras: list[str]) -> tuple[int, float]:
    """检测连续单句 S+V+O 流水账分镜（103 份真实朱雀 PDF 验证的高危卡黄根因）。"""
    if len(paras) < 6:
        return 0, 0.0
    max_streak = cur = 0
    narr_tot = narr_chop = 0
    for p in paras:
        if "“" in p or "”" in p or "「" in p or "」" in p:
            cur = 0
            continue
        narr_tot += 1
        ends = len(re.findall(r"[。！？!?]", p))
        if ends <= 1 and 14 <= len(p) <= 58:
            narr_chop += 1
            cur += 1
            if cur > max_streak:
                max_streak = cur
        else:
            cur = 0
    return max_streak, round(narr_chop / max(1, narr_tot), 3)


def measure_skeleton_650(text: str, char_count: int, profile_name: str = "urban_realism", paras: list[str] | None = None) -> dict:
    """测量 650 部前 LLM 真人经典核心骨架、现代 LLM 伪口癖与 v18.1 增量去AI守卫。"""
    k = max(0.35, char_count / 1000.0)
    tags_k = round(len(_TAGS_650_RE.findall(text)) / k, 1)
    glue_k = round(len(_GLUE_650_RE.findall(text)) / k, 1)
    tells_k = round(len(_LLM_TELLS_RE.findall(text)) / k, 1)
    le_end_k = round(len(_LE_END_RE.findall(text)) / k, 1)
    pad_bloat_k = round(len(_PAD_BLOAT_RE.findall(text)) / k, 1)
    archaic_k = round(len(_ARCHAIC_STIFF_RE.findall(text)) / k, 1)
    ershi_hits = len(DUIOU_RE.findall(text))
    outline_hits = len(OUTLINE_BUREAU_RE.findall(text))
    de_slop_hits = len(DE_SLOP_RE.findall(text))
    chop_streak, chop_ratio = _calc_storyboard_chop(paras) if paras else (0, 0.0)
    dld_pct = round((text.count("的") + text.count("了") + text.count("地")) / max(1, char_count) * 100.0, 2)
    glitch_hits = sorted(set(_POLISH_GLITCH_RE.findall(text)))[:5]
    box_cnt = len(_BRACKET_BOX_RE.findall(text))
    spam = []
    if char_count >= 400:
        sk = max(0.5, char_count / 1000.0)
        for w in ("这会儿", "原本", "顿时", "心里头", "手里头", "紧接着", "当场", "倒也"):
            cnt = text.count(w)
            if cnt >= 4 and cnt / sk >= 2.6:
                spam.append(f"「{w}」×{cnt}")
        litou = text.count("里头")
        if litou >= 6 and litou / sk >= 3.8:
            spam.append(f"「里头」×{litou}")
        zhe = text.count("这")
        if zhe >= 22 and zhe / sk >= 16.5:
            spam.append(f"「这」过密({zhe / sk:.1f}/k)")
    archaic_lim = 4.0 if profile_name in ("xianxia", "xuanhuan", "history_wuxia") else 2.5
    overpolish_warns = []
    if char_count >= 400 and dld_pct < 3.6:
        overpolish_warns.append(f"电报体抽血(的/了/地={dld_pct}%<3.6%,疑过度删减自然虚词与主谓宾)")
    if pad_bloat_k > 4.5:
        overpolish_warns.append(f"垫字注水(之中/的时候等={pad_bloat_k}/k>4.5)")
    if archaic_k > archaic_lim:
        overpolish_warns.append(f"生硬文言腔(已然/触及内部等={archaic_k}/k>{archaic_lim})")
    if glitch_hits:
        overpolish_warns.append(f"润色病句/错字={glitch_hits}")
    if de_slop_hits >= 2:
        overpolish_warns.append(f"的地得误用({de_slop_hits}处,如微微的/慢慢的+动词)")
    return {
        "tags650_k": tags_k,
        "glue650_k": glue_k,
        "tells_k": tells_k,
        "le_end_k": le_end_k,
        "dld_pct": dld_pct,
        "pad_bloat_k": pad_bloat_k,
        "archaic_k": archaic_k,
        "ershi_hits": ershi_hits,
        "outline_hits": outline_hits,
        "de_slop_hits": de_slop_hits,
        "chop_streak": chop_streak,
        "chop_ratio": chop_ratio,
        "bracket_boxes": box_cnt,
        "crutch_spam": spam,
        "overpolish_warns": overpolish_warns,
    }


def compare_with_orig(orig_text: str, pol_text: str) -> dict:
    """毫秒级原作者保真核对：字数留存、关键数字/高频专名留存、4-gram 改写深度与情绪标点/【】变化。"""
    o_clean = re.sub(r"\s+", "", orig_text)
    p_clean = re.sub(r"\s+", "", pol_text)
    len_ratio = round(len(p_clean) / max(1, len(o_clean)), 3)

    # 1. Key numbers recall
    o_nums = sorted(set(m for m in _ORIG_NUM_RE.findall(o_clean) if len(m) >= 2 or m.isdigit()))
    miss_nums = [nm for nm in o_nums if nm not in p_clean]
    num_recall = round((len(o_nums) - len(miss_nums)) / max(1, len(o_nums)) * 100.0, 1) if o_nums else 100.0

    # 2. High-frequency proper-noun/entity proxy (filter out common AI clichés so creative rewrites aren't falsely penalized!)
    zh_segs = re.findall(r"[\u4e00-\u9fff]+", o_clean)
    cand_ents: Counter = Counter()
    for seg in zh_segs:
        for L in (3, 2):
            for i in range(len(seg) - L + 1):
                w = seg[i : i + L]
                if w in _CLICHE_STOP_2G:
                    continue
                if all(ch not in _COMMON_ZH for ch in w):
                    cand_ents[w] += 1
    top_ents = [w for w, c in cand_ents.most_common(18) if c >= 2]
    miss_ents = [e for e in top_ents if e not in p_clean]
    ent_recall = round((len(top_ents) - len(miss_ents)) / max(1, len(top_ents)) * 100.0, 1) if top_ents else 100.0

    # 3. 4-gram rewrite depth
    o_zh = NON_ZH_RE.sub("", o_clean)
    p_zh = NON_ZH_RE.sub("", p_clean)
    if len(o_zh) >= 20 and len(p_zh) >= 20:
        o_4g = {o_zh[i : i + 4] for i in range(len(o_zh) - 3)}
        p_4g = {p_zh[i : i + 4] for i in range(len(p_zh) - 3)}
        overlap_4g = round(len(o_4g & p_4g) / max(1, len(o_4g)), 3)
    else:
        overlap_4g = 0.0

    warns = []
    if len_ratio < 0.85:
        warns.append(f"字数缩水过猛({len_ratio*100:.1f}%<85%，疑漏情节或电报体删减)")
    elif len_ratio > 1.22:
        warns.append(f"字数膨胀过猛({len_ratio*100:.1f}%>122%，疑注水垫字)")
    if miss_nums:
        warns.append(f"关键数字遗漏: {miss_nums[:6]}")
    if miss_ents:
        warns.append(f"高频专名/设定词遗漏: {miss_ents[:6]}")
    if overlap_4g > 0.55:
        warns.append(f"4-gram重合过高({overlap_4g:.2f}>0.55，改写过浅/易残存AI骨架)")
    elif overlap_4g < 0.06:
        warns.append(f"4-gram重合极低({overlap_4g:.2f}<0.06，请人工复核是否曲解原意)")

    return {
        "orig_chars": len(o_clean),
        "now_chars": len(p_clean),
        "len_ratio": len_ratio,
        "num_recall_pct": num_recall,
        "entity_recall_pct": ent_recall,
        "overlap_4g": overlap_4g,
        "brackets_orig_to_now": f"{len(_BRACKET_BOX_RE.findall(orig_text))}->{len(_BRACKET_BOX_RE.findall(pol_text))}",
        "excl_orig_to_now": f"{orig_text.count('！') + orig_text.count('!')}->{pol_text.count('！') + pol_text.count('!')}",
        "fidelity_warnings": warns,
    }


def cv(vals):
    m_len = len(vals)
    if m_len < 2:
        return 0.0
    m = sum(vals) / m_len
    if m <= 0:
        return 0.0
    var = sum((x - m) ** 2 for x in vals) / m_len
    return (var ** 0.5) / m


def calc_ngram_repetition(zh_text: str, win: int = 120):
    zlen = len(zh_text)
    if zlen < win:
        return 0.0, 0.0
    bi_sum = tri_sum = cnt = 0
    step = win // 4  # step=30 消除窗口相位抖动，保持 O(N) 极速
    for i in range(0, zlen - win + 1, step):
        seg = zh_text[i : i + win]
        bc = Counter(seg[j : j + 2] for j in range(win - 1))
        tc = Counter(seg[j : j + 3] for j in range(win - 2))
        bi_sum += (win - 1 - len(bc)) / (win - 1) * 100.0
        tri_sum += (win - 2 - len(tc)) / (win - 2) * 100.0
        cnt += 1
    return (bi_sum / cnt, tri_sum / cnt) if cnt else (0.0, 0.0)


def check_style_guards(paras):
    warnings = []
    # 1. 连续 5 段纯对话乒乓
    run = 0
    for i, p in enumerate(paras, 1):
        if p.startswith(("“", "「")) and p.endswith(("”", "」")) and p.count("“") <= 1:
            run += 1
            if run == 5:
                warnings.append(f"连续对话乒乓(L{i-4}-L{i})")
        else:
            run = 0

    # 2. 同句内 4 字以上实词块复读
    same_sent = []
    for i, p in enumerate(paras, 1):
        for s in SENT_SPLIT_RE.split(p):
            zh = NON_ZH_RE.sub("", s)
            if len(zh) < 12:
                continue
            for k in range(len(zh) - 4):
                gram = zh[k : k + 4]
                if gram in zh[k + 4 :]:
                    same_sent.append(f"L{i}「{gram}」")
                    break
    if same_sent:
        warnings.append(f"同句复读({len(same_sent)}处): " + ", ".join(same_sent[:4]))

    # 3. 160 字短距内同一 4 字短语出现 >=3 次
    para_pos = []
    pos = 0
    zh_parts = []
    for i, p in enumerate(paras, 1):
        zh = NON_ZH_RE.sub("", p)
        para_pos.append((pos, pos + len(zh), i))
        zh_parts.append(zh)
        pos += len(zh)
    full_zh = "".join(zh_parts)
    zlen = len(full_zh)

    def pos_to_line(idx):
        lo, hi = 0, len(para_pos) - 1
        while lo <= hi:
            mid = (lo + hi) >> 1
            a, b, ln = para_pos[mid]
            if idx < a:
                hi = mid - 1
            elif idx >= b:
                lo = mid + 1
            else:
                return ln
        return len(paras)

    short_rep = {}
    win = 160
    for st in range(0, max(1, zlen - win + 1), 40):
        seg = full_zh[st : st + win]
        grams = Counter(seg[j : j + 4] for j in range(len(seg) - 3))
        for g, c in grams.items():
            if c >= 3 and g not in short_rep:
                l1, l2 = pos_to_line(st), pos_to_line(min(zlen - 1, st + win))
                short_rep[g] = f"L{l1}-L{l2}「{g}」×{c}"
    if short_rep:
        warnings.append(f"短距复读机({len(short_rep)}处): " + "; ".join(list(short_rep.values())[:4]))

    # 4. 连续 3 段前 2 字相同
    same_open = []
    for i in range(len(paras) - 2):
        h0 = paras[i].lstrip("“「\"'‘")[:2]
        h1 = paras[i + 1].lstrip("“「\"'‘")[:2]
        h2 = paras[i + 2].lstrip("“「\"'‘")[:2]
        if len(h0) == 2 and h0 == h1 == h2:
            same_open.append(f"L{i+1}-L{i+3}「{h0}」")
    if same_open:
        warnings.append(f"连续同起手({len(same_open)}处): " + ", ".join(same_open[:3]))

    # 5. v18.1 新增：连续单句 S+V+O 流水账分镜（103 份真实朱雀 PDF 验证的高危卡黄根因）
    chop_streak, chop_ratio = _calc_storyboard_chop(paras)
    if chop_streak >= 6:
        warnings.append(f"连续单句分镜({chop_streak}行,单句占比{chop_ratio*100:.0f}%,易被朱雀判黄,请合并成有呼吸感的叙事段)")

    return warnings


def analyze_text(text: str, label: str = "<stdin>", profile_name: str = "auto", quiet: bool = False, mode: str = "fast"):
    t0 = time.perf_counter()
    if profile_name == "auto":
        profile_name = detect_profile(text)
    else:
        profile_name = PROFILE_ALIASES.get(profile_name, profile_name)
    if profile_name not in PROFILES:
        raise ValueError(f"未知文风档案: {profile_name}")
    cfg = PROFILES[profile_name]
    soft_re = PROFILE_SOFT_RE[profile_name]
    filepath = label

    paras = [p.strip() for p in text.splitlines() if p.strip()]
    plens = [len(re.sub(r"\s+", "", p)) for p in paras]
    clean = "".join(re.sub(r"\s+", "", p) for p in paras)
    n = len(clean)
    if n < 10:
        return None
    is_short = n < 200
    k = n / 1000.0
    zh_only = NON_ZH_RE.sub("", clean)

    # Single-pass char frequency table (O(N) once!)
    cc = Counter(clean)

    # 1. 经典节奏与突发性（含 v12 新增分句长 & 纯短叙占比）
    avg_p = n / len(paras)
    p_cv = cv(plens)
    short_p_pct = sum(1 for l in plens if l <= 18) / len(paras) * 100.0
    ultra_narr_pct = sum(1 for p, l in zip(paras, plens) if l <= 12 and not p.startswith(("“", "「"))) / len(paras) * 100.0
    overlong_p = [i + 1 for i, l in enumerate(plens) if l > cfg["max_p_len"]]

    sents = [s for s in SENT_SPLIT_RE.split(clean) if len(s) >= 2]
    slens = [len(s) for s in sents]
    avg_s = sum(slens) / len(slens) if slens else 0.0
    s_cv = cv(slens)

    clauses = [c for c in CLAUSE_SPLIT_RE.split(clean) if len(c) >= 2]
    avg_c = sum(len(c) for c in clauses) / len(clauses) if clauses else 0.0

    # Max dry run without voice
    max_dry = cur_dry = 0
    start_l = 1
    bad_dry = []
    for idx, (p, pl) in enumerate(zip(paras, plens), 1):
        if any(len(q) >= 8 for q in QUOTE_RE.findall(p)):
            if cur_dry > cfg["max_dry"]:
                bad_dry.append((cur_dry, start_l, idx - 1))
            if cur_dry > max_dry:
                max_dry = cur_dry
            cur_dry = 0
            start_l = idx + 1
        else:
            cur_dry += pl
    if cur_dry > cfg["max_dry"]:
        bad_dry.append((cur_dry, start_l, len(paras)))
    max_dry = max(max_dry, cur_dry)

    # 2. 人工深水区词汇分布（短文按 Heaps 律折算至 500 字等效 TTR，避免 <500 字短文误报高 TTR）
    if n >= 500:
        ttrs = [len(set(clean[i : i + 500])) / 500.0 * 100.0 for i in range(0, n - 499, 250)]
        avg_ttr = sum(ttrs) / len(ttrs)
    else:
        avg_ttr = (len(cc) / n * 100.0) * ((n / 500.0) ** 0.28)
    bi, tri = calc_ngram_repetition(zh_only, 120)
    shi_k = cc["是"] / k
    you_k = cc["有"] / k
    shiyou_k = shi_k + you_k
    zhe_cnt, na_cnt = cc["这"], cc["那"]
    zn_ratio = zhe_cnt / na_cnt if na_cnt > 0 else float("inf")
    ta_k = (cc["他"] + cc["她"]) / k

    # 3. 四大真人中文粘合语流 + 情绪标点
    de_k = cc["的"] / k
    di_k = cc["地"] / k
    le_k = cc["了"] / k
    shide_k = len(SHIDE_RE.findall(text)) / k
    soft_k = len(soft_re.findall(clean)) / k
    logic_k = len(LOGIC_RE.findall(clean)) / k
    xds_cnt = clean.count("写的是")
    excl_k = (cc["！"] + cc["!"]) / k
    ques_k = (cc["？"] + cc["?"]) / k
    ellip_k = (text.count("……") + text.count("...")) / k

    # 4. 人声与机器腔清零（含 v12 新增叙述段感叹率）
    speech_quotes = [q for q in QUOTE_RE.findall(text) if len(q) >= 8]
    q_ratio = sum(len(q) for q in speech_quotes) / n * 100.0
    narr = QUOTE_RE.sub("", text)
    narr_clean = re.sub(r"\s+", "", narr)
    kn = max(0.1, len(narr_clean) / 1000.0)
    narr_cc = Counter(narr_clean)
    narr_modal_k = sum(narr_cc[c] for c in MODAL_SET) / kn
    narr_excl_k = (narr_cc["！"] + narr_cc["!"]) / kn

    tooltip_hits = sorted(set(TOOLTIP_RE.findall(clean)))
    forbid_hits = sorted(set(FORBID_RE.findall(clean)))
    opener_hits = [w for w in AI_OPENERS if any(p.startswith(w) for p in paras)]
    trope_hits = AI_TROPES_RE.findall(text)

    brackets = cc["【"] + cc["】"]
    semicolons = cc["；"]
    dashes = text.count("——")
    dunhao_k = cc["、"] / k
    digits_k = len(DIGIT_RE.findall(clean)) / k
    solo_ono = sum(1 for p in paras if SOLO_ONO_RE.match(p))
    num_list = sum(1 for p in paras if NUM_LIST_RE.match(p))
    duiou = len(DUIOU_RE.findall(text))

    # 5. 反小学生复读守卫
    style_warnings = check_style_guards(paras)

    # 6. 每 500 字滑窗局部全维雷达（前缀和加速 + 新增纯短叙 & 分句长检测）
    para_spans = []
    pos = 0
    for idx, (p, pl) in enumerate(zip(paras, plens), 1):
        is_unarr = (pl <= 12 and not p.startswith(("“", "「")))
        para_spans.append((pos, pos + pl, idx, pl, is_unarr))
        pos += pl

    # Prefix sums for O(1) window char counts
    pref_de = [0] * (n + 1)
    pref_le = [0] * (n + 1)
    pref_sy = [0] * (n + 1)
    pref_du = [0] * (n + 1)
    for i, ch in enumerate(clean):
        pref_de[i + 1] = pref_de[i] + (1 if ch == "的" else 0)
        pref_le[i + 1] = pref_le[i] + (1 if ch == "了" else 0)
        pref_sy[i + 1] = pref_sy[i] + (1 if ch in ("是", "有") else 0)
        pref_du[i + 1] = pref_du[i] + (1 if ch == "、" else 0)

    win_starts = list(range(0, max(1, n - 499), 500))
    if n > 500 and (n - 500) not in win_starts:
        win_starts.append(n - 500)

    win_reports = []
    bad_windows = []
    win_preds = []
    bad_win_cnt = 0
    for st in win_starts:
        ed = min(n, st + 500)
        chunk = clean[st:ed]
        cn = ed - st
        w_paras = [x for x in para_spans if x[1] > st and x[0] < ed]
        l1, l2 = (w_paras[0][2], w_paras[-1][2]) if w_paras else (1, len(paras))
        w_avgp = sum(x[3] for x in w_paras) / len(w_paras) if w_paras else 0.0
        w_unarr = sum(1 for x in w_paras if x[4]) / len(w_paras) * 100.0 if w_paras else 0.0
        w_sents = [len(s) for s in SENT_SPLIT_RE.split(chunk) if len(s) >= 2]
        w_avgs = sum(w_sents) / len(w_sents) if w_sents else 0.0
        w_scv = cv(w_sents)
        w_ttr = len(set(chunk)) / cn * 100.0
        w_ttr_adj = w_ttr * ((cn / 500.0) ** 0.28) if cn < 500 else w_ttr
        w_de = pref_de[ed] - pref_de[st]
        w_le = pref_le[ed] - pref_le[st]
        w_sy = pref_sy[ed] - pref_sy[st]
        w_shi = chunk.count("是")
        w_du = pref_du[ed] - pref_du[st]
        w_q_pct = sum(len(m) for m in QUOTE_RE.findall(chunk)) / cn * 100.0
        w_clauses = [len(c) for c in CLAUSE_SPLIT_RE.split(chunk) if len(c) >= 1]
        w_long_c_pct = (sum(1 for c in w_clauses if c >= 18) / len(w_clauses) * 100.0) if w_clauses else 0.0
        w_soft = len(soft_re.findall(chunk))
        w_xds = chunk.count("写的是")
        w_cat = len(CATALOG_TOKEN_RE.findall(chunk))
        w_cliche = len(SYSTEM_CLICHE_RE.findall(chunk))
        # v14 双引擎：650部经典 LM 交叉熵 + 去镜头化指标 + Mini-Zhuque 窗口连续风险预测
        w_narr = QUOTE_RE.sub("", chunk)
        w_nn = max(1, len(w_narr))
        w_narr_zhe_k = w_narr.count("着") / w_nn * 1000.0
        w_narr_shi_k = w_narr.count("是") / w_nn * 1000.0
        w_narr_le_k = w_narr.count("了") / w_nn * 1000.0
        w_drama_k = len(DRAMA_RE.findall(chunk)) / cn * 1000.0
        w_micro_k = len(MICRO_ACT_RE.findall(w_narr)) / w_nn * 1000.0
        w_cog_k = len(COG_RE.findall(chunk)) / cn * 1000.0
        w_h650 = calc_lm_bits(chunk)
        w_na_k = chunk.count("那") / max(0.25, cn / 1000.0)
        w_s_std = statistics.pstdev(w_sents) if len(w_sents) >= 2 else 15.0
        w_ershi_cnt = len(DUIOU_RE.findall(chunk))
        w_raw_risk = (
            0.30 * max(0.0, (w_narr_zhe_k - 14.0) / 8.0)
            + 0.25 * max(0.0, (w_drama_k - 6.0) / 10.0)
            + 0.15 * max(0.0, (w_micro_k - 12.0) / 10.0)
            + 0.55 * max(0.0, (w_h650 - 8.95) / 0.55)
            + 0.20 * max(0.0, (w_avgp - 52.0) / 12.0)
            + (0.0 if cn < 250 else 0.22 * max(0.0, (w_ttr_adj - cfg["win_ttr_max"]) / 4.0))
            + (0.0 if cn < 250 else 0.20 * max(0.0, (9.0 - w_narr_shi_k) / 6.0))
            + (0.0 if cn < 250 else 0.15 * max(0.0, (10.0 - w_narr_le_k) / 8.0))
            + (0.0 if cn < 250 else 0.15 * max(0.0, (4.0 - w_cog_k) / 3.0))
            + (0.0 if cn < 250 else 0.16 * max(0.0, (w_na_k - 6.5) / 4.0))
            + (0.0 if cn < 250 else 0.14 * max(0.0, (13.0 - w_s_std) / 6.0))
            + 0.16 * max(0, w_ershi_cnt - 1)
            + 0.30 * max(0.0, (w_cliche - 1) / 2.0)
        )
        w_pred_aigc = 1.0 - math.exp(-w_raw_risk * 1.4)
        win_preds.append(w_pred_aigc)
        # v13 新增：300字子窗比喻扎堆检测（向后跨越200字防边界盲区，精准捕捉 test2 NO.3/NO.5 连续3句明喻）
        max_sim300 = 0
        sim_ext = clean[st : min(n, ed + 200)]
        for s_off in range(0, max(1, min(cn, len(sim_ext) - 299)), 100):
            sc = len(SIMILE_RE.findall(sim_ext[s_off : s_off + 300]))
            if sc > max_sim300:
                max_sim300 = sc

        w_flags = []
        if mode == "fast":
            # v15 基础档极速护栏：只拦真正把朱雀打黄/打红的 8 大高杠杆根因，杜绝 0.1% 边界死循环
            if st == 0 and plens and plens[0] > 75:
                w_flags.append(f"首段过长({plens[0]}字)")
            if cn >= 250 and w_ttr_adj > 53.5:
                w_flags.append(f"高TTR({w_ttr_adj:.1f}%)")
            if w_avgp > 64.0:
                w_flags.append(f"砖墙段({w_avgp:.1f})")
            if cn >= 120 and w_long_c_pct > 34.0:
                w_flags.append(f"长分句堆砌({w_long_c_pct:.0f}%)")
            if cn >= 250 and w_de < 9:
                w_flags.append(f"的断档({w_de})")
            if w_cliche >= 2:
                w_flags.append(f"AI套话扎堆({w_cliche})")
            if max_sim300 >= 4:
                w_flags.append(f"比喻扎堆({max_sim300}/300字)")
            if w_ershi_cnt >= 2:
                w_flags.append(f"不是而是扎堆({w_ershi_cnt}处)")
            if w_narr_zhe_k > 22.0 and w_narr.count("着") >= 2:
                w_flags.append(f"着过载({w_narr_zhe_k:.1f}/k)")
            if w_drama_k >= 14.0 and len(DRAMA_RE.findall(chunk)) >= 2:
                w_flags.append(f"剧场词扎堆({w_drama_k:.1f}/k)")
            if cn >= 200 and w_h650 > 9.25:
                w_flags.append(f"AI语感偏离(H650={w_h650:.2f}>9.25,残留紧凑分镜骨架,请拆散展开成舒展说书白话)")
            if w_pred_aigc >= 0.52:
                w_flags.append(f"AI高风险(pred={w_pred_aigc:.2f},H650={w_h650:.2f})")
        else:
            if st == 0 and plens and plens[0] > 60:
                w_flags.append(f"首段过长({plens[0]}字)")
            if w_ttr_adj > cfg["win_ttr_max"]:
                w_flags.append(f"TTR({w_ttr_adj:.1f}%)")
            if w_avgp > cfg["win_avgp_max"]:
                w_flags.append(f"局段长({w_avgp:.1f})")
            if w_avgs > cfg["win_avgs_max"]:
                w_flags.append(f"局句长({w_avgs:.1f})")
            if w_scv < cfg["win_scv_min"]:
                w_flags.append(f"局平直(s_cv={w_scv:.2f})")
            if w_long_c_pct > 28.0:
                w_flags.append(f"长分句堆砌({w_long_c_pct:.0f}%)")
            if w_unarr > cfg["win_unarr_max"]:
                w_flags.append(f"纯短叙过高({w_unarr:.0f}%)")
            if w_de < cfg["win_de_min"]:
                w_flags.append(f"的少({w_de})")
            if w_sy < cfg["win_sy"][0]:
                w_flags.append(f"是有少({w_sy})")
            if w_sy > cfg["win_sy"][1]:
                w_flags.append(f"是有堆({w_sy})")
            if w_q_pct < 30.0 and w_shi < 6:
                w_flags.append(f"是少({w_shi})")
            if w_le < cfg["win_le_min"]:
                w_flags.append(f"了少({w_le})")
            if w_soft < 3:
                w_flags.append(f"笔癖少({w_soft})")
            if w_xds >= 2:
                w_flags.append(f"写的是({w_xds})")
            if w_du > 2:
                w_flags.append(f"顿号({w_du})")
            if w_cat >= cfg["win_cat_hard"]:
                w_flags.append(f"条目扎堆({w_cat})")
            if w_cliche >= 2:
                w_flags.append(f"套话扎堆({w_cliche})")
            if max_sim300 >= 4:
                w_flags.append(f"比喻扎堆({max_sim300}/300字)")
            if w_ershi_cnt >= 2:
                w_flags.append(f"不是而是扎堆({w_ershi_cnt}处)")
            if w_narr_zhe_k > 22.0:
                w_flags.append(f"着过载({w_narr_zhe_k:.1f}/k)")
            if w_drama_k >= 16.0:
                w_flags.append(f"剧场词扎堆({w_drama_k:.1f}/k)")
            if cn >= 200 and w_h650 > 9.25:
                w_flags.append(f"AI语感偏离(H650={w_h650:.2f}>9.25,残留紧凑分镜骨架,请拆散展开成舒展说书白话)")
            if w_pred_aigc >= 0.48:
                w_flags.append(f"AI高风险(pred={w_pred_aigc:.2f},H650={w_h650:.2f})")
            # 250字子窗反盲区检测（捕捉跨窗边界的「的塌陷」与「静态外貌定语堆砌」死角）
            if cn >= 450:
                for sub_st in (st, st + 250):
                    sub_ed = min(ed, sub_st + 250)
                    if sub_ed - sub_st >= 240:
                        sub_de = pref_de[sub_ed] - pref_de[sub_st]
                        if sub_de < max(5, cfg["win_de_min"] // 2 - 1):
                            if not any(f.startswith("半窗的少") for f in w_flags):
                                w_flags.append(f"半窗的少({sub_de}/250字)")
                        sub_chunk = clean[sub_st:sub_ed]
                        sub_cs = [len(c) for c in CLAUSE_SPLIT_RE.split(sub_chunk) if len(c) >= 1]
                        sub_avgc = sum(sub_cs) / len(sub_cs) if sub_cs else 0.0
                        if sub_de >= 13 and sub_avgc >= 13.8 and len(QUOTE_RE.findall(sub_chunk)) == 0:
                            if not any(f.startswith("定语堆砌") for f in w_flags):
                                w_flags.append(f"定语堆砌(的={sub_de},分句={sub_avgc:.1f})")

        if w_flags:
            bad_win_cnt += 1
            bad_windows.append({"lines": f"L{l1}-L{l2}", "span": f"{st}-{ed}", "pred": round(w_pred_aigc, 2), "flags": w_flags})
        win_reports.append(
            f"   - [{st:04d}-{ed:04d}] L{l1:03d}-L{l2:03d}: "
            f"pred={w_pred_aigc:.2f} H650={w_h650:.2f} 着={w_narr_zhe_k:4.1f} 段均={w_avgp:4.1f} s_cv={w_scv:.2f} TTR={w_ttr:4.1f}% 的={w_de:2d} 是={w_shi:2d} | "
            + ("✅ 安全" if not w_flags else "⚠️ " + " ".join(w_flags))
        )

    if mode == "fast":
        # v15.1 基础档极速判定（经 test5_v1 55.94% vs test5_fast_v1 5.10% 对照实证校准）：
        # 严守 6 大真·非谈判核心分布（段均/TTR/bi-tri/的/是有/是..的/低他她），只砍 15 项 0.1% 边界碎门槛
        ok_layout = (
            28.0 <= avg_p <= 48.5
            and len(overlong_p) == 0
            and ultra_narr_pct <= 7.0
            and avg_c <= 12.8
            and max_dry <= 520
        )
        ok_deep = (
            avg_ttr <= 47.2
            and bi >= 4.8
            and tri >= 1.40
            and shiyou_k >= 19.0
            and zn_ratio >= 1.5
            and ta_k <= 3.5
        )
        ok_glue = (
            31.0 <= de_k <= 43.0
            and 13.0 <= le_k <= 25.0
            and shide_k >= 5.0
            and soft_k >= 10.0
            and xds_cnt <= 1
        )
        ok_clean = (
            len(tooltip_hits) <= 1
            and len(forbid_hits) == 0
            and len(opener_hits) == 0
            and brackets <= 6
            and semicolons == 0
            and dashes == 0
            and dunhao_k <= 2.2
            and solo_ono == 0
            and digits_k <= 2.5
            and narr_excl_k <= max(2.5, cfg["narr_excl_max"])
        )
        fast_style_warns = [w for w in style_warnings if w.startswith(("乒乓", "同句复读", "连续单句分镜", "连续同起手"))]
        ok_style = (len(fast_style_warns) == 0)
        all_pass = (ok_layout and ok_deep and ok_glue and ok_clean and ok_style and bad_win_cnt == 0)
    else:
        ok_layout = (
            cfg["avg_p"][0] <= avg_p <= cfg["avg_p"][1]
            and len(overlong_p) == 0
            and p_cv >= cfg["p_cv"]
            and ultra_narr_pct <= cfg["ultra_narr_max"]
            and avg_s <= cfg["avg_s"]
            and s_cv >= cfg["s_cv"]
            and avg_c <= cfg["avg_c_max"]
            and max_dry <= cfg["max_dry"]
        )
        ok_deep = (
            avg_ttr <= cfg["ttr"]
            and bi >= cfg["bi"]
            and tri >= cfg["tri"]
            and shiyou_k >= cfg["shiyou_k"]
            and zn_ratio >= cfg["zn_ratio"]
            and ta_k <= cfg["ta_k"]
        )
        ok_glue = (
            cfg["de_k"][0] <= de_k <= cfg["de_k"][1]
            and cfg["le_k"][0] <= le_k <= cfg["le_k"][1]
            and cfg["shide_k"][0] <= shide_k <= cfg["shide_k"][1]
            and soft_k >= cfg["soft_k"]
            and logic_k >= cfg["logic_k"]
            and xds_cnt <= 1
        )
        ok_clean = (
            len(tooltip_hits) <= 1
            and len(forbid_hits) == 0
            and len(opener_hits) == 0
            and len(trope_hits) <= 1
            and brackets == 0
            and semicolons == 0
            and dashes == 0
            and dunhao_k <= cfg["dunhao_k"]
            and solo_ono == 0
            and num_list <= 2
            and duiou <= 1
            and digits_k <= 2.5
            and q_ratio >= cfg["q_ratio"]
            and narr_modal_k <= 1.2
            and narr_excl_k <= cfg["narr_excl_max"]
        )
        ok_style = (len(style_warnings) == 0)
        all_pass = (ok_layout and ok_deep and ok_glue and ok_clean and ok_style and bad_win_cnt == 0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    avg_pred = round(sum(win_preds) / len(win_preds), 3) if win_preds else 0.0
    max_pred = round(max(win_preds), 3) if win_preds else 0.0
    res = dict(
        file=filepath, profile=profile_name, elapsed_ms=round(elapsed_ms, 1),
        n=n, paras=len(paras), avg_p=round(avg_p, 1), p_cv=round(p_cv, 2),
        short_p_pct=round(short_p_pct, 1), ultra_narr_pct=round(ultra_narr_pct, 1),
        avg_s=round(avg_s, 1), s_cv=round(s_cv, 2), avg_c=round(avg_c, 1),
        ttr=round(avg_ttr, 1), bi=round(bi, 1), tri=round(tri, 2),
        shiyou_k=round(shiyou_k, 1), de_k=round(de_k, 1), di_k=round(di_k, 1),
        le_k=round(le_k, 1), shide_k=round(shide_k, 1), soft_k=round(soft_k, 1),
        logic_k=round(logic_k, 1), ta_k=round(ta_k, 1), q_ratio=round(q_ratio, 1),
        narr_excl_k=round(narr_excl_k, 1), ques_k=round(ques_k, 1), ellip_k=round(ellip_k, 1),
        avg_pred=avg_pred, max_pred=max_pred,
        bad_win_cnt=bad_win_cnt, total_win=len(win_reports), bad_windows=bad_windows,
        style_warnings=style_warnings,
        ok_layout=ok_layout, ok_deep=ok_deep, ok_glue=ok_glue, ok_clean=ok_clean, ok_style=ok_style, all_pass=all_pass,
    )
    # Build ultra-short failed global list for --compact low-token mode
    global_fails = []
    if mode == "fast":
        if not (28.0 <= avg_p <= 48.5): global_fails.append(f"段均={avg_p:.1f}[28,48.5]")
        if overlong_p: global_fails.append(f"超长段={overlong_p[:5]}")
        if ultra_narr_pct > 7.0: global_fails.append(f"纯短叙={ultra_narr_pct:.1f}%>7%")
        if avg_c > 12.8: global_fails.append(f"分句={avg_c:.1f}>12.8")
        if max_dry > 520: global_fails.append(f"无声长段={max_dry}字>520")
        if avg_ttr > 47.2: global_fails.append(f"TTR={avg_ttr:.1f}%>47.2%")
        if bi < 4.8 or tri < 1.40: global_fails.append(f"bi/tri={bi:.1f}/{tri:.2f}<4.8/1.40")
        if shiyou_k < 19.0: global_fails.append(f"是有={shiyou_k:.1f}<19.0")
        if zn_ratio < 1.5: global_fails.append(f"这那={zn_ratio:.1f}<1.5")
        if ta_k > 3.5: global_fails.append(f"他她={ta_k:.1f}>3.5")
        if not (31.0 <= de_k <= 43.0): global_fails.append(f"的={de_k:.1f}[31,43]")
        if not (13.0 <= le_k <= 25.0): global_fails.append(f"了={le_k:.1f}[13,25]")
        if shide_k < 5.0: global_fails.append(f"是的={shide_k:.1f}<5.0")
        if soft_k < 10.0: global_fails.append(f"笔癖={soft_k:.1f}<10.0")
        if narr_excl_k > max(2.5, cfg["narr_excl_max"]): global_fails.append(f"叙叹={narr_excl_k:.1f}")
        if brackets > 6 or semicolons or dashes or dunhao_k > 2.2:
            global_fails.append(f"排版(【】={brackets},；={semicolons},——={dashes},、={dunhao_k:.1f})")
        if tooltip_hits: global_fails.append(f"气泡词={tooltip_hits[:4]}")
        if forbid_hits: global_fails.append(f"毒词={forbid_hits[:4]}")
        if opener_hits: global_fails.append(f"起手={opener_hits[:3]}")
        res["style_warnings"] = fast_style_warns
    else:
        if not (cfg["avg_p"][0] <= avg_p <= cfg["avg_p"][1]): global_fails.append(f"段均={avg_p:.1f}{list(cfg['avg_p'])}")
        if overlong_p: global_fails.append(f"超长段={overlong_p[:5]}")
        if p_cv < cfg["p_cv"]: global_fails.append(f"p_cv={p_cv:.2f}<{cfg['p_cv']}")
        if ultra_narr_pct > cfg["ultra_narr_max"]: global_fails.append(f"纯短叙={ultra_narr_pct:.1f}%>{cfg['ultra_narr_max']}%")
        if avg_s > cfg["avg_s"]: global_fails.append(f"句均={avg_s:.1f}>{cfg['avg_s']}")
        if s_cv < cfg["s_cv"]: global_fails.append(f"s_cv={s_cv:.2f}<{cfg['s_cv']}")
        if avg_c > cfg["avg_c_max"]: global_fails.append(f"分句={avg_c:.1f}>{cfg['avg_c_max']}")
        if bad_dry: global_fails.append("无声长段=" + ",".join(f"L{a}-L{b}({l}字)" for l, a, b in bad_dry[:3]))
        if avg_ttr > cfg["ttr"]: global_fails.append(f"TTR={avg_ttr:.1f}%>{cfg['ttr']}%")
        if bi < cfg["bi"] or tri < cfg["tri"]: global_fails.append(f"bi/tri={bi:.1f}/{tri:.2f}<{cfg['bi']}/{cfg['tri']}")
        if shiyou_k < cfg["shiyou_k"]: global_fails.append(f"是有={shiyou_k:.1f}<{cfg['shiyou_k']}")
        if zn_ratio < cfg["zn_ratio"]: global_fails.append(f"这那={zn_ratio:.1f}<{cfg['zn_ratio']}")
        if ta_k > cfg["ta_k"]: global_fails.append(f"他她={ta_k:.1f}>{cfg['ta_k']}")
        if not (cfg["de_k"][0] <= de_k <= cfg["de_k"][1]): global_fails.append(f"的={de_k:.1f}{list(cfg['de_k'])}")
        if not (cfg["le_k"][0] <= le_k <= cfg["le_k"][1]): global_fails.append(f"了={le_k:.1f}{list(cfg['le_k'])}")
        if not (cfg["shide_k"][0] <= shide_k <= cfg["shide_k"][1]): global_fails.append(f"是的={shide_k:.1f}{list(cfg['shide_k'])}")
        if soft_k < cfg["soft_k"]: global_fails.append(f"笔癖={soft_k:.1f}<{cfg['soft_k']}")
        if logic_k < cfg["logic_k"]: global_fails.append(f"逻辑={logic_k:.1f}<{cfg['logic_k']}")
        if q_ratio < cfg["q_ratio"]: global_fails.append(f"人声={q_ratio:.1f}%<{cfg['q_ratio']}%")
        if narr_excl_k > cfg["narr_excl_max"]: global_fails.append(f"叙叹={narr_excl_k:.1f}>{cfg['narr_excl_max']}")
        if brackets or semicolons or dashes or dunhao_k > cfg["dunhao_k"]:
            global_fails.append(f"排版(【】={brackets},；={semicolons},——={dashes},、={dunhao_k:.1f})")
        if tooltip_hits: global_fails.append(f"气泡词={tooltip_hits[:4]}")
        if forbid_hits: global_fails.append(f"毒词={forbid_hits[:4]}")
        if opener_hits: global_fails.append(f"起手={opener_hits[:3]}")
        if trope_hits: global_fails.append(f"渐隐={len(trope_hits)}")
    sk650 = measure_skeleton_650(clean, n, profile_name, paras=paras)
    res["skeleton650"] = sk650
    if sk650["tags650_k"] < 2.2:
        global_fails.append(f"650对话标签偏少={sk650['tags650_k']}/k<2.2")
    if sk650["glue650_k"] < 6.8:
        global_fails.append(f"650粘合词偏少={sk650['glue650_k']}/k<6.8")
    if sk650["le_end_k"] > 4.2:
        global_fails.append(f"句尾了。过密={sk650['le_end_k']}/k>4.2")
    if sk650["tells_k"] > 4.2:
        global_fails.append(f"现代LLM腔={sk650['tells_k']}/k>4.2")
    if sk650["ershi_hits"] >= 3 or (n >= 600 and sk650["ershi_hits"] / max(0.5, k) >= 1.8):
        global_fails.append(f"不是而是句式过密={sk650['ershi_hits']}处")
    if sk650["outline_hits"] >= 2:
        global_fails.append(f"公文大纲腔={sk650['outline_hits']}处")
    if sk650["bracket_boxes"] >= 4:
        global_fails.append(f"连片【】框={sk650['bracket_boxes']}处>=4")
    if sk650["crutch_spam"]:
        global_fails.append(f"口癖刷分={sk650['crutch_spam']}")
    for ow in sk650.get("overpolish_warns", []):
        global_fails.append(ow)
    res["global_fails"] = global_fails
    res["short_text_mode"] = is_short
    if is_short:
        res["short_text_note"] = f"当前文本共 {n} 字（少于 200 字），已启用短文本轻量体检模式；建议输入 ≥500 字完整章节以获得更准确滑窗评估。"

    if not quiet:
        print("=" * 98)
        mode_tag = "650部经典骨架快速体检" if mode == "fast" else "650部经典严格全检"
        print(f"【通用网文去AI味体检 · {mode_tag}】 {filepath}  ({elapsed_ms:.1f}ms)")
        print(f"  文风档案: [{profile_name}] {cfg['label']}")
        if is_short:
            print(f"  ⚠️ 短文本轻量模式: {res['short_text_note']}")
        print("=" * 98)
        print("1. 【650部经典小说节奏与突发性】(守分句短 + 句内长短差，禁整齐豆腐块与装酷纯短叙):")
        print(f"   - 字数: {n} | 段落: {len(paras)} | 平均段长: {avg_p:.1f} {list(cfg['avg_p'])} | 最长段: {max(plens)} | 超长段(>{cfg['max_p_len']}): {len(overlong_p)} [0]")
        print(f"   - 段长起伏 p_cv: {p_cv:.2f} [>={cfg['p_cv']}] | 纯短叙(<=12字非对话): {ultra_narr_pct:.1f}% [<={cfg['ultra_narr_max']}%] | 极短段(<=18字): {short_p_pct:.1f}%")
        dry_s = f"{max_dry}字 [<={cfg['max_dry']}]" + (f" (超标: " + ", ".join(f"L{a}-L{b}:{l}字" for l, a, b in bad_dry) + ")" if bad_dry else "")
        print(f"   - 平均句长: {avg_s:.1f} [<={cfg['avg_s']}] | 句长起伏 s_cv: {s_cv:.2f} [>={cfg['s_cv']}] | 平均分句长: {avg_c:.1f} [<={cfg['avg_c_max']}] | 最长无声: {dry_s}")
        print(f"   -> {'✅ 节奏与突发性达标' if ok_layout else '❌ 节奏偏闷/分句过长或纯短叙过高'}")

        print("\n2. 【人工深水区词汇分布】:")
        zn_str = "∞:1" if na_cnt == 0 else f"{zn_ratio:.1f}:1"
        print(f"   - 500字平均 TTR: {avg_ttr:.1f}% [<={cfg['ttr']}%] | 120字 bi/tri: {bi:.1f}% / {tri:.2f}% [>={cfg['bi']}%/{cfg['tri']}%]")
        print(f"   - [是]: {shi_k:.1f}/k | [是+有]: {shiyou_k:.1f}/k [>={cfg['shiyou_k']}] | [这:那]: {zhe_cnt}:{na_cnt} ({zn_str}) [>={cfg['zn_ratio']}:1] | [他/她]: {ta_k:.1f}/k [<={cfg['ta_k']}]")
        print(f"   -> {'✅ 进入人工深水区' if ok_deep else '❌ 未进深水区'}")

        print("\n3. 【650部真人骨架与粘合语流】:")
        print(f"   - [的/地]: {de_k:.1f} / {di_k:.1f} ({list(cfg['de_k'])}) | [了]: {le_k:.1f}/k {list(cfg['le_k'])} | [是……的]: {shide_k:.1f}/k {list(cfg['shide_k'])}")
        print(f"   - 650真书对话标签: {sk650['tags650_k']}/k [>=2.2] | 650粘合词: {sk650['glue650_k']}/k [>=6.8] | 现代LLM腔: {sk650['tells_k']}/k [<=4.2] | 句尾「了。」: {sk650['le_end_k']}/k [<=4.2]")
        print(f"   - 流派笔癖词: {soft_k:.1f}/k [>={cfg['soft_k']}] | 逻辑连词: {logic_k:.1f}/k [>={cfg['logic_k']}] | 口癖刷分: {sk650['crutch_spam'] if sk650['crutch_spam'] else '无'}")
        print(f"   - 原作者保真守卫: 的/了/地={sk650['dld_pct']}% [>=3.6%] | 垫字注水={sk650['pad_bloat_k']}/k [<=4.5] | 文言腔={sk650['archaic_k']}/k | 过度失真告警: {sk650['overpolish_warns'] if sk650['overpolish_warns'] else '无'}")
        print(f"   -> {'✅ 自然语流与 650 本书骨架饱满' if (ok_glue and sk650['tags650_k'] >= 2.2 and sk650['glue650_k'] >= 6.8 and not sk650['crutch_spam'] and not sk650['overpolish_warns']) else '❌ 语流或 650 本书骨架偏弱/存在过度精修告警'}")

        print("\n4. 【去机器腔与人声红线】:")
        print(f"   - 引号人声(>=8字): {q_ratio:.1f}% [>={cfg['q_ratio']}%] | 叙述段感叹: {narr_excl_k:.1f}/k [<={cfg['narr_excl_max']}] | 叙述语气词: {narr_modal_k:.1f}/k [<=1.2]")
        print(f"   - LLM 气泡词: {len(tooltip_hits)} [<=1] {tooltip_hits[:5] if tooltip_hits else ''} | 真AI毒词: {len(forbid_hits)} [0] | 起手词: {len(opener_hits)} [0] | 渐隐套话: {len(trope_hits)} [<=1]")
        print(f"   - 排版: 【】={brackets} 分号={semicolons} 破折号={dashes} 顿号={dunhao_k:.1f}/k [<={cfg['dunhao_k']}] 独行拟声={solo_ono} 编号={num_list} 对偶={duiou} 数字={digits_k:.1f}/k")
        print(f"   -> {'✅ 机器腔已清空' if ok_clean else '❌ 存在机器腔或叙述感叹过多'}")

        print("\n5. 【反小学生复读守卫】:")
        if style_warnings:
            for w in style_warnings:
                print(f"   - ⚠️ {w}")
        else:
            print("   - ✅ 四项反小学生复读守卫全通过（无乒乓、无同句复读、无短距复读机、无连续同起手）")

        print(f"\n6. 【每 500 字滑窗局部雷达】({len(win_reports) - bad_win_cnt}/{len(win_reports)} 窗口安全):")
        for r in win_reports:
            print(r)

        print("=" * 98)
        verdict = "🎉 ALL_PASS (640部经典真人法则 × 流派笔癖 × 局部零死角全达标)" if all_pass else "🔧 NEEDS_TUNING (按上方 ❌/⚠️ 对局部窗口定点微调)"
        print(f"综合判定: {verdict}")
        print("=" * 98)

    return res


def analyze_file(filepath: str, profile_name: str = "auto", quiet: bool = False, mode: str = "fast"):
    text, enc = read_text_auto(filepath)
    res = analyze_text(text, label=filepath, profile_name=profile_name, quiet=quiet, mode=mode)
    if res is not None and enc != "utf-8":
        res["source_encoding"] = enc
    return res


def clean_file_in_place(filepath: str, strip_brackets: bool = False) -> int:
    """调用同目录 clean_anti_ai 执行 0-Token 无损排版清洗 + 边界重复段去重（自动兼容 GBK/UTF-8-BOM/UTF-16）。"""
    raw, _enc = read_text_auto(filepath)
    cleaned, changed = _clean_text_fn(raw, strip_brackets=strip_brackets)
    write_text_utf8(filepath, cleaned)
    return changed


def load_genre_fewshot(profile_name: str) -> str:
    """零额外轮次：直接抽取 references/genre_fewshots.md 中与当前题材匹配的 1 节锚点样例。"""
    ref_path = os.path.join(_SCRIPT_DIR, "..", "references", "genre_fewshots.md")
    if not os.path.exists(ref_path):
        return ""
    try:
        content = open(ref_path, "r", encoding="utf-8").read()
    except OSError:
        return ""
    marker = f"## [{profile_name}]"
    idx = content.find(marker)
    if idx == -1:
        return ""
    nxt = content.find("\n## [", idx + len(marker))
    section = content[idx : nxt if nxt != -1 else len(content)].strip()
    return section


def collect_bad_snippets(filepath: str, bad_windows, max_lines: int = 32, max_windows: int = 6):
    """一次性提取全部报红窗口原文行（最多 6 窗 / 32 行），便于单次批量修补，彻底杜绝逐窗反复拉扯。"""
    if not bad_windows or filepath == "-":
        return {}
    text, _ = read_text_auto(filepath)
    paras = [l.strip() for l in text.splitlines() if l.strip()]
    top_bws = sorted(bad_windows, key=lambda x: x.get("pred", 0), reverse=True)[:max_windows]
    wanted = set()
    for bw in top_bws:
        m = re.match(r"L(\d+)-L(\d+)", bw.get("lines", ""))
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        for ln in range(max(1, a), min(len(paras), b) + 1):
            wanted.add(ln)
    ordered = sorted(wanted)[:max_lines]
    return {f"L{ln}": paras[ln - 1] for ln in ordered}


def build_patch_prescription(r: dict) -> list:
    """生成极短可执行修改处方（供单次微创修补直用）。"""
    tips = []
    gf = " ".join(r.get("global_fails", []))
    sk = r.get("skeleton650") or {}
    if sk.get("overpolish_warns"):
        tips.append("立即回修过度精修失真：恢复被砍掉的自然「的/了/这/那」与完整主谓宾/排比，删去「之中/的时候」注水垫字与「已然/触及内部」生硬文言，修掉「微微的/慢慢的+动词」的地得错用")
    if sk.get("ershi_hits", 0) >= 2:
        tips.append("大幅删改「不是…而是… / 并没有…而是… / 并非…而是… / 反而是」对比转折腔（单用「并没有」可留，但切忌配「而是」）")
    if sk.get("chop_streak", 0) >= 6:
        tips.append("打破连续单句流水账分镜：把连片一行一句「某人做了某事」合并成有长短句起伏的叙事段，避免连续同人名打头")
    if sk.get("outline_hits", 0) >= 1:
        tips.append("洗掉公文大纲腔（首先…然后… / 表明了来意 / 进行了打包整理），改为活人动作与对话")
    if sk.get("tags650_k", 3) < 2.2:
        tips.append("把「问了一句/提醒了一句/冷冷喝了一声」换成 650 本真书标签「说道：/笑道：/问道：/沉声道：/点头道：/皱了皱眉头」")
    if sk.get("glue650_k", 8) < 6.8:
        tips.append("自然融入 650 本高频粘合词「但是/所以/可是/并没有/没想到/这个时候/的样子/竟然/似乎」")
    if sk.get("tells_k", 0) > 4.2 or sk.get("crutch_spam"):
        tips.append("删减「顺手把/压根/愣是/心里头/这会儿/嘴角/眼皮」及重复过渡词")
    if sk.get("le_end_k", 0) > 4.2:
        tips.append("压低句尾「……了。」密度，改用陈述/对白/「……的。」自然收句")
    if sk.get("bracket_boxes", 0) >= 4:
        tips.append("将连片【】系统框融进主角视角自然叙述，仅留 0~2 处极简提示")
    if "AI语感偏离" in str(r.get("bad_windows", [])):
        tips.append("彻底拆散紧缩 AI 镜头句（如「冷雨没停，步子有些沉」「满地狼藉」「豁口的粗瓷茶碗」），用舒展平实的说书大白话完整展开讲透，把每窗 H650 压到 9.20 以下")
    if "TTR=" in gf or "bi/tri=" in gf or "他她=" in gf:
        tips.append("把报红行里的「他/她」换成具体人名，统一场景道具词，删掉生僻书面形容词")
    if "的=" in gf or "是有=" in gf or "是的=" in gf or "笔癖=" in gf:
        tips.append("在报红行旁白自然补「的 / 是 / 有 / 是……的」及口语过渡（其实/不过/原本/倒是/多半）")
    if "段均=" in gf or "分句=" in gf:
        tips.append("把超过70字的长段拆成两段，长逗号分句拆短到10~12字左右")
    if "着过载" in str(r.get("bad_windows", [])):
        tips.append("把报红行里的「着」和「死死/猛地/浑身/哆嗦」改成干脆完成动作")
    if "AI套话" in str(r.get("bad_windows", [])) or "毒词=" in gf:
        tips.append("删掉报红行里的AI毒词（不仅如此/与此同时等）与书面比喻，改成接地气白话")
    return tips[:4]


def _natural_sort_key(path_str: str):
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", path_str)]


def _collect_input_files(paths: list[str]) -> list[str]:
    """支持单文件、- 标准输入以及递归目录扫描（自动跳过隐藏目录与 __pycache__，按自然序排列）。"""
    files = []
    seen = set()
    for p in paths:
        if p == "-":
            files.append("-")
        elif os.path.isdir(p):
            found = []
            for root, dirs, fns in os.walk(p):
                dirs[:] = sorted(
                    [d for d in dirs if not d.startswith(".") and d != "__pycache__"],
                    key=_natural_sort_key,
                )
                for fn in sorted(fns, key=_natural_sort_key):
                    if not fn.startswith(".") and fn.lower().endswith((".txt", ".md")):
                        found.append(os.path.join(root, fn))
            for fp in found:
                key = os.path.abspath(fp)
                if key not in seen:
                    seen.add(key)
                    files.append(fp)
        elif os.path.exists(p):
            key = os.path.abspath(p)
            if key not in seen:
                seen.add(key)
                files.append(p)
    return files


def _build_compact_item(
    r: dict,
    filepath: str,
    mode: str,
    cleaned_changes: int | None = None,
    fid: dict | None = None,
    with_snippets: bool = False,
    with_fewshot: bool = False,
) -> dict:
    bad_ratio = (r["bad_win_cnt"] / r["total_win"]) if r["total_win"] else 0.0
    sk = r.get("skeleton650") or {}
    is_short = bool(r.get("short_text_mode"))
    p0_fails = []
    if r["bad_win_cnt"] > 0:
        p0_fails.append(f"存在{r['bad_win_cnt']}个高风险滑窗")
    for ow in sk.get("overpolish_warns", []):
        if is_short and ow.startswith("电报体"):
            continue
        p0_fails.append(ow)
    if fid:
        for fw in fid.get("fidelity_warnings", []):
            p0_fails.append(fw)
        if fid.get("overlap_4g", 0.0) > 0.48 and not any("重合过高" in w for w in p0_fails):
            p0_fails.append(f"4-gram重合偏高({fid['overlap_4g']:.2f}>0.48，脱壳偏浅，建议重排句式骨架)")
    if not is_short and r["n"] >= 500 and r["ttr"] > 49.5:
        p0_fails.append(f"词面TTR虚高={r['ttr']}%>49.5%(请拆散紧凑书面语、复用常见白话词)")
    if not is_short and r["q_ratio"] >= 12.0 and sk.get("tags650_k", 0) < 1.2:
        p0_fails.append(f"650对话标签偏少={sk['tags650_k']}/k<1.2")
    if not is_short and sk.get("glue650_k", 0) < 3.5:
        p0_fails.append(f"650粘合词偏少={sk['glue650_k']}/k<3.5")
    if not is_short and sk.get("le_end_k", 0) > 5.0:
        p0_fails.append(f"句尾了。过密={sk['le_end_k']}/k>5.0")
    if sk.get("tells_k", 0) > 4.5 and (not is_short or sk.get("tells_k", 0) > 12.0):
        p0_fails.append(f"现代LLM腔={sk['tells_k']}/k>4.5")
    if not is_short and (sk.get("ershi_hits", 0) >= 3 or (r["n"] >= 600 and sk.get("ershi_hits", 0) / max(0.5, r["n"] / 1000.0) >= 1.8)):
        p0_fails.append(f"不是而是句式过密={sk['ershi_hits']}处")
    if not is_short and sk.get("outline_hits", 0) >= 2:
        p0_fails.append(f"公文大纲腔={sk['outline_hits']}处")
    if not is_short and sk.get("chop_streak", 0) >= 6:
        p0_fails.append(f"连续单句分镜={sk['chop_streak']}行(>=6)")
    if sk.get("bracket_boxes", 0) >= 4:
        p0_fails.append(f"连片【】框={sk['bracket_boxes']}处>=4")
    if sk.get("crutch_spam"):
        p0_fails.append(f"口癖刷分={sk['crutch_spam']}")
    for gf in r["global_fails"]:
        if gf.startswith(("毒词=", "起手=")):
            p0_fails.append(gf)
    for sw in r["style_warnings"]:
        if sw.startswith(("乒乓", "连续同起手")):
            p0_fails.append(sw)

    skip_prefix = ("650对话标签", "650粘合词", "句尾了。", "现代LLM腔", "连片【】", "口癖刷分", "电报体", "垫字", "生硬文言", "润色病句", "的地得误用", "不是而是", "公文大纲腔", "连续单句分镜")
    p1_deep_tips = [] if is_short else [gf for gf in r["global_fails"] if gf not in p0_fails and not gf.startswith(skip_prefix)]
    p0_pass = len(p0_fails) == 0

    if p0_pass:
        triage = "PASS"
    elif r["bad_win_cnt"] == 0 or (bad_ratio <= 0.35 and len(p0_fails) <= 4):
        triage = "LOCAL_EDIT"
    else:
        triage = "FULL_REWRITE"

    out_c = {
        "file": filepath,
        "p0_pass": p0_pass,
        "strict_all_pass": r["all_pass"],
        "profile": r["profile"],
        "mode": mode,
        "triage": triage,
        "ms": r["elapsed_ms"],
        "chars": r["n"],
        "avg_p": r["avg_p"],
        "ttr": r["ttr"],
        "q_ratio": r["q_ratio"],
        "avg_pred": r["avg_pred"],
        "max_pred": r["max_pred"],
        "safe_win": f"{r['total_win'] - r['bad_win_cnt']}/{r['total_win']}",
        "skeleton650": r["skeleton650"],
        "p0_fails": p0_fails,
        "p1_deep_tips": p1_deep_tips[:6],
        "style_warnings": r["style_warnings"],
        "bad_windows": sorted(r["bad_windows"], key=lambda x: x.get("pred", 0), reverse=True)[:6],
    }
    if r.get("source_encoding"):
        out_c["source_encoding"] = r["source_encoding"]
    if is_short:
        out_c["short_text_mode"] = True
        out_c["short_text_note"] = r.get("short_text_note", "")
    if cleaned_changes is not None:
        out_c["cleaned_changes"] = cleaned_changes
    if fid is not None:
        out_c["fidelity"] = fid
    if not p0_pass or p1_deep_tips:
        out_c["prescription"] = build_patch_prescription(r)
    if with_snippets and r["bad_windows"]:
        out_c["snippets"] = collect_bad_snippets(filepath, r["bad_windows"])
    if with_fewshot and triage == "FULL_REWRITE":
        fs = load_genre_fewshot(r["profile"])
        if fs:
            out_c["fewshot"] = fs
    return out_c


def _analyze_file_safe(filepath: str, profile_name: str = "auto", quiet: bool = True, mode: str = "fast"):
    try:
        return analyze_file(filepath, profile_name, quiet, mode), None
    except OSError as e:
        return None, f"{filepath}: 读取失败（可能无权限或被占用: {e}）"


def main():
    configure_stdio_utf8()
    parser = argparse.ArgumentParser(description="通用中文网文去 AI 味 650 本经典体检与 0-Token 预处理引擎")
    parser.add_argument("paths", nargs="+", help="待检文件、目录（自动递归子目录）或 -（标准输入）")
    parser.add_argument("--profile", default="auto", choices=["auto"] + list(PROFILES.keys()) + list(PROFILE_ALIASES.keys()), help="题材文风档案（默认 auto 自动识别）")
    parser.add_argument("--mode", default="fast", choices=["fast", "strict"], help="fast=极速实用模式(默认); strict=严格全检模式")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON")
    parser.add_argument("--compact", action="store_true", help="极简低 Token 分诊模式（单章输出 JSON 对象，多章/目录输出 JSON 批报告）")
    parser.add_argument("--with-snippets", action="store_true", help="配合 --compact 一次性附带全部报红窗口原文行（最多6窗/32行），省掉回读与逐窗拉扯")
    parser.add_argument("--with-fewshot", action="store_true", help="配合 --compact 在需要 FULL_REWRITE 时直接内联对应题材 1 节 650 本书样例，省掉一次读文件轮次")
    parser.add_argument("--orig", help="可选：传入未精修原稿路径，同步核对字数/数字/高频专名留存率与改写深度，严防曲解与漏设定")
    parser.add_argument("--clean-in-place", action="store_true", help="体检前就地执行 0-Token 无损排版清洗与边界去重（支持单文件与多文件/目录）")
    args = parser.parse_args()

    orig_text = None
    if args.orig:
        if not os.path.exists(args.orig) or os.path.isdir(args.orig):
            msg = f"原稿路径无效或为目录: {args.orig}"
            if args.compact or args.json:
                print(json.dumps({"error": msg}, ensure_ascii=False))
            else:
                print(msg, file=sys.stderr)
            sys.exit(1)
        try:
            orig_text, _ = read_text_auto(args.orig)
        except OSError as e:
            msg = f"无法读取原稿 {args.orig}: {e}"
            if args.compact or args.json:
                print(json.dumps({"error": msg}, ensure_ascii=False))
            else:
                print(msg, file=sys.stderr)
            sys.exit(1)

    files = _collect_input_files(args.paths)
    if not files:
        msg = "未找到任何待检文本文件（支持 .txt / .md 及子目录递归扫描）"
        if args.compact or args.json:
            print(json.dumps({"error": msg}, ensure_ascii=False))
        else:
            print(msg, file=sys.stderr)
        sys.exit(1)

    cleaned_map: dict[str, int] = {}
    io_errors: list[str] = []
    if args.clean_in_place:
        for fp in files:
            if fp == "-":
                continue
            try:
                cleaned_map[fp] = clean_file_in_place(fp)
            except OSError as e:
                err_msg = f"无法写入文件（可能为只读或正被 Word/WPS/编辑器占用）: {fp} ({e})"
                if len(files) == 1:
                    if args.compact or args.json:
                        print(json.dumps({"error": err_msg}, ensure_ascii=False))
                    else:
                        print(err_msg, file=sys.stderr)
                    sys.exit(1)
                io_errors.append(err_msg)

    if len(files) == 1 and args.compact:
        r, err = _analyze_file_safe(files[0], args.profile, quiet=True, mode=args.mode)
        if err:
            print(json.dumps({"error": err}, ensure_ascii=False))
            sys.exit(1)
        if r is None:
            print(json.dumps({"error": "文本过短（不足10字），无法体检"}, ensure_ascii=False))
            return
        fid = None
        if orig_text is not None and files[0] != "-":
            cur_t, _ = read_text_auto(files[0])
            fid = compare_with_orig(orig_text, cur_t)
        out_c = _build_compact_item(
            r,
            files[0],
            args.mode,
            cleaned_changes=cleaned_map.get(files[0]) if args.clean_in_place else None,
            fid=fid,
            with_snippets=args.with_snippets,
            with_fewshot=args.with_fewshot,
        )
        print(json.dumps(out_c, ensure_ascii=False))
        return

    if len(files) == 1 and not args.json:
        r, err = _analyze_file_safe(files[0], args.profile, quiet=False, mode=args.mode)
        if err:
            print(err, file=sys.stderr)
            sys.exit(1)
        if r is None:
            print("文本过短（不足10字），无法体检", file=sys.stderr)
        elif orig_text is not None and files[0] != "-":
            cur_t, _ = read_text_auto(files[0])
            fid = compare_with_orig(orig_text, cur_t)
            print("\n7. 【原作者保真核对 (--orig)】:")
            print(
                f"   - 字数: {fid['orig_chars']} -> {fid['now_chars']} ({fid['len_ratio']*100:.1f}%) | "
                f"关键数字留存: {fid['num_recall_pct']}% | 高频专名留存: {fid['entity_recall_pct']}% | "
                f"4-gram重合: {fid['overlap_4g']} | 【】: {fid['brackets_orig_to_now']} | ！: {fid['excl_orig_to_now']}"
            )
            if fid["fidelity_warnings"]:
                for fw in fid["fidelity_warnings"]:
                    print(f"   - ⚠️ {fw}")
            else:
                print("   - ✅ 保真度良好（字数、数字、专名留存与改写深度均在健康区间）")
        return

    out = []
    skipped_short = []
    if len(files) == 1 or "-" in files:
        for fp in files:
            r, err = _analyze_file_safe(fp, args.profile, True, args.mode)
            if err:
                io_errors.append(err)
            elif r is None:
                skipped_short.append(fp)
            else:
                out.append(r)
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=min(len(files), os.cpu_count() or 4)) as ex:
            futs = [(fp, ex.submit(_analyze_file_safe, fp, args.profile, True, args.mode)) for fp in files]
            for fp, f in futs:
                r, err = f.result()
                if err:
                    io_errors.append(err)
                elif r is None:
                    skipped_short.append(fp)
                else:
                    out.append(r)

    if args.compact:
        items = [
            _build_compact_item(
                r,
                r["file"],
                args.mode,
                cleaned_changes=cleaned_map.get(r["file"]) if args.clean_in_place else None,
                with_snippets=args.with_snippets,
                with_fewshot=args.with_fewshot,
            )
            for r in out
        ]
        items.sort(key=lambda x: (-x["avg_pred"], -x["max_pred"]))
        payload = {
            "total_files": len(files),
            "analyzed": len(items),
            "skipped_short": skipped_short,
            "errors": io_errors,
            "files": items,
        }
        print(json.dumps(payload, ensure_ascii=False))
        return

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    print(f"{'文件':34s} {'题材':15s} {'耗时':>6s} {'段均':>4s} {'TTR':>5s} {'650标':>5s} {'650粘':>5s} {'安全窗':>6s} {'判定'}")
    for r in out:
        sk = r.get("skeleton650") or {}
        st = "🎉 PASS" if r["all_pass"] else "🔧 TUNE"
        rel = os.path.relpath(r["file"]) if os.path.exists(r["file"]) else r["file"]
        label = rel[-34:] if len(rel) > 34 else rel
        print(
            f"{label:34s} {r['profile']:15s} {r['elapsed_ms']:5.1f}ms "
            f"{r['avg_p']:4.1f} {r['ttr']:4.1f}% {sk.get('tags650_k', 0):5.1f} {sk.get('glue650_k', 0):5.1f} "
            f"{r['total_win']-r['bad_win_cnt']:2d}/{r['total_win']:<3d} {st}"
        )
    if skipped_short:
        print(f"\n⚠️ 已跳过 {len(skipped_short)} 个不足 10 字的空/极短文件", file=sys.stderr)
    if io_errors:
        for e in io_errors:
            print(f"❌ {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
