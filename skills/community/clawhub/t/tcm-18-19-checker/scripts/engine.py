#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中药十八反/十九畏配伍禁忌、毒性超量、双硫仑反应与妊娠禁忌零幻觉处方审核器
Derived from L3 blueprint BP-42587-01 / BP-42587-02 & L1 atoms D42587-C3-21/22/26/32.

纯 Python 标准库确定性规则引擎，无第三方依赖、无大模型自由发挥。
声明：本工具仅提供药典与临床参考规则初筛，不替代执业医师/执业药师最终临床判断与处方签发。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

SCHEMA_VERSION = "1.0.0"

# ==============================================================================
# 1. 饮片与西药别名 / 炮制品标准名映射表
#    说明：明确区分“基原不同但易混”药材（如禹白附 vs 关白附 vs 附子；京大戟 vs 红大戟）
# ==============================================================================

HERB_ALIAS_MAP: Dict[str, str] = {
    # 甘草类
    "甘草": "甘草", "生甘草": "甘草", "炙甘草": "甘草", "粉甘草": "甘草",
    "蜜甘草": "甘草", "甘草梢": "甘草", "甘草节": "甘草", "国老": "甘草",
    # 甘遂类
    "甘遂": "甘遂", "生甘遂": "甘遂", "制甘遂": "甘遂", "醋甘遂": "甘遂",
    "煨甘遂": "甘遂",
    # 大戟类（京大戟明确反甘草；红大戟传统亦按大戟警示）
    "大戟": "大戟", "京大戟": "大戟", "醋京大戟": "大戟", "醋大戟": "大戟",
    "生大戟": "大戟", "制大戟": "大戟", "红大戟": "红大戟", "醋红大戟": "红大戟",
    # 海藻类
    "海藻": "海藻", "羊栖菜": "海藻", "海蒿子": "海藻", "洗海藻": "海藻",
    # 芫花类
    "芫花": "芫花", "醋芫花": "芫花", "生芫花": "芫花", "制芫花": "芫花",
    # 乌头类（川乌/草乌/附子）
    "乌头": "川乌", "川乌": "川乌", "生川乌": "川乌", "制川乌": "川乌",
    "炙川乌": "川乌", "川乌头": "川乌",
    "草乌": "草乌", "生草乌": "草乌", "制草乌": "草乌", "炙草乌": "草乌",
    "草乌头": "草乌",
    "附子": "附子", "生附子": "附子", "制附子": "附子", "炮附子": "附子",
    "黑顺片": "附子", "白附片": "附子", "淡附片": "附子", "炮附片": "附子",
    "盐附子": "附子", "熟附子": "附子", "熟附片": "附子", "附片": "附子",
    # 白附子（务必不与“附子”混淆！禹白附=天南星科；关白附=毛茛科乌头属）
    "白附子": "白附子", "制白附子": "白附子", "生白附子": "白附子",
    "禹白附": "禹白附", "制禹白附": "禹白附",
    "关白附": "关白附", "制关白附": "关白附",
    # 半夏类
    "半夏": "半夏", "生半夏": "半夏", "法半夏": "半夏", "姜半夏": "半夏",
    "清半夏": "半夏", "竹沥半夏": "半夏", "半夏曲": "半夏", "仙半夏": "半夏",
    "制半夏": "半夏",
    # 瓜蒌类
    "瓜蒌": "瓜蒌", "全瓜蒌": "瓜蒌", "瓜蒌仁": "瓜蒌", "瓜蒌子": "瓜蒌",
    "炒瓜蒌子": "瓜蒌", "瓜蒌皮": "瓜蒌", "蜜瓜蒌皮": "瓜蒌", "栝楼": "瓜蒌",
    "天花粉": "天花粉", "瓜蒌根": "天花粉",
    # 贝母类
    "贝母": "贝母", "川贝母": "贝母", "川贝": "贝母", "浙贝母": "贝母",
    "浙贝": "贝母", "象贝": "贝母", "象贝母": "贝母", "平贝母": "贝母",
    "伊贝母": "贝母", "湖北贝母": "贝母", "土贝母": "土贝母",
    # 白蔹、白及
    "白蔹": "白蔹", "白及": "白及", "白芨": "白及", "白及粉": "白及",
    # 藜芦
    "藜芦": "藜芦", "生藜芦": "藜芦", "黑藜芦": "藜芦",
    # 诸参
    "人参": "人参", "生晒参": "人参", "红参": "人参", "白参": "人参",
    "别直参": "人参", "移山参": "人参", "林下参": "人参", "野山参": "人参",
    "糖参": "人参", "高丽参": "人参", "人参须": "人参",
    "西洋参": "西洋参", "花旗参": "西洋参",
    "党参": "党参", "生党参": "党参", "炒党参": "党参", "米党参": "党参",
    "纹党": "党参", "潞党参": "党参",
    "沙参": "沙参", "南沙参": "沙参", "北沙参": "沙参", "东沙参": "沙参",
    "丹参": "丹参", "酒丹参": "丹参", "炒丹参": "丹参", "紫丹参": "丹参",
    "玄参": "玄参", "元参": "玄参", "黑参": "玄参",
    "苦参": "苦参",
    "太子参": "太子参", "孩儿参": "太子参",
    # 细辛
    "细辛": "细辛", "北细辛": "细辛", "辽细辛": "细辛", "华细辛": "细辛",
    # 芍药
    "芍药": "芍药", "白芍": "芍药", "炒白芍": "芍药", "酒白芍": "芍药",
    "醋白芍": "芍药", "生白芍": "芍药", "赤芍": "芍药", "炒赤芍": "芍药",
    "酒赤芍": "芍药",
    # 十九畏涉及饮片/矿物药
    "硫黄": "硫黄", "硫磺": "硫黄", "制硫黄": "硫黄", "生硫黄": "硫黄",
    "朴硝": "朴硝", "芒硝": "朴硝", "玄明粉": "朴硝", "风化硝": "朴硝",
    "皮硝": "朴硝",
    "水银": "水银", "汞": "水银",
    "砒霜": "砒霜", "砒石": "砒霜", "信石": "砒霜", "白砒": "砒霜",
    "红砒": "砒霜",
    "狼毒": "狼毒", "醋狼毒": "狼毒", "生狼毒": "狼毒",
    "密陀僧": "密陀僧",
    "巴豆": "巴豆", "巴豆霜": "巴豆", "生巴豆": "巴豆",
    "牵牛": "牵牛子", "牵牛子": "牵牛子", "炒牵牛子": "牵牛子",
    "黑丑": "牵牛子", "白丑": "牵牛子", "二丑": "牵牛子",
    "丁香": "丁香", "公丁香": "丁香", "母丁香": "丁香", "鸡舌香": "丁香",
    "郁金": "郁金", "醋郁金": "郁金", "温郁金": "郁金", "广郁金": "郁金",
    "川郁金": "郁金",
    "牙硝": "牙硝", "火硝": "牙硝",
    "三棱": "三棱", "京三棱": "三棱", "醋三棱": "三棱", "荆三棱": "三棱",
    "犀角": "犀角", "水牛角": "水牛角", "水牛角浓缩粉": "水牛角",
    "五灵脂": "五灵脂", "醋五灵脂": "五灵脂", "炒五灵脂": "五灵脂",
    "生五灵脂": "五灵脂", "灵脂": "五灵脂",
    "官桂": "肉桂", "肉桂": "肉桂", "玉桂": "肉桂", "油桂": "肉桂",
    "赤石脂": "赤石脂", "煅赤石脂": "赤石脂", "石脂": "赤石脂",
    # 常见毒性 / 妊娠禁忌 / 外用高频饮片
    "天南星": "天南星", "生天南星": "天南星", "生南星": "天南星",
    "制天南星": "天南星", "制南星": "天南星", "胆南星": "胆南星",
    "马钱子": "马钱子", "生马钱子": "马钱子", "制马钱子": "马钱子",
    "马钱子粉": "马钱子", "番木鳖": "马钱子",
    "商陆": "商陆", "醋商陆": "商陆",
    "麝香": "麝香", "人工麝香": "麝香",
    "水蛭": "水蛭", "烫水蛭": "水蛭", "熟水蛭": "水蛭",
    "虻虫": "虻虫", "斑蝥": "斑蝥", "米斑蝥": "斑蝥",
    "莪术": "莪术", "醋莪术": "莪术", "蓬莪术": "莪术",
    "雄黄": "雄黄", "朱砂": "朱砂", "轻粉": "轻粉", "红粉": "红粉",
    "升药": "升药", "白降丹": "升药", "蜈蚣": "蜈蚣", "全蝎": "全蝎",
    "蝎子": "全蝎", "千金子": "千金子", "千金子霜": "千金子",
    "洋金花": "洋金花", "曼陀罗花": "洋金花", "闹羊花": "闹羊花",
    "天仙子": "天仙子", "土鳖虫": "土鳖虫", "蟅虫": "土鳖虫",
    "蟾酥": "蟾酥", "雷公藤": "雷公藤", "昆明山海棠": "雷公藤",
    "鸦胆子": "鸦胆子", "苦杏仁": "苦杏仁", "燀苦杏仁": "苦杏仁",
    "杏仁": "苦杏仁", "桃仁": "桃仁", "红花": "红花", "藏红花": "藏红花",
    "西红花": "藏红花", "牛膝": "牛膝", "怀牛膝": "牛膝", "川牛膝": "牛膝",
    "大黄": "大黄", "生大黄": "大黄", "酒大黄": "大黄", "熟大黄": "大黄",
    "大黄炭": "大黄", "枳实": "枳实", "炒枳实": "枳实", "枳壳": "枳壳",
    "炒枳壳": "枳壳", "厚朴": "厚朴", "姜厚朴": "厚朴", "穿山甲": "穿山甲",
    "乳香": "乳香", "醋乳香": "乳香", "没药": "没药", "醋没药": "没药",
    "延胡索": "延胡索", "醋延胡索": "延胡索", "元胡": "延胡索",
    "益母草": "益母草", "川芎": "川芎", "酒川芎": "川芎", "泽兰": "泽兰",
    "王不留行": "王不留行", "炒王不留行": "王不留行", "凌霄花": "凌霄花",
    "皂角刺": "皂角刺", "芦荟": "芦荟", "番泻叶": "番泻叶",
    "薏苡仁": "薏苡仁", "生薏苡仁": "薏苡仁", "炒薏苡仁": "薏苡仁",
    "牡丹皮": "牡丹皮", "丹皮": "牡丹皮", "干姜": "干姜", "炮姜": "炮姜",
    "吴茱萸": "吴茱萸", "制吴茱萸": "吴茱萸", "川楝子": "川楝子",
    "炒川楝子": "川楝子", "艾叶": "艾叶", "艾叶炭": "艾叶",
    "炉甘石": "炉甘石", "枯矾": "白矾", "白矾": "白矾", "明矾": "白矾",
    "蛇床子": "蛇床子", "大枫子": "大枫子", "木鳖子": "木鳖子",
    "藤黄": "藤黄", "冰片": "冰片", "天然冰片": "冰片", "梅片": "冰片",
    "黄连": "黄连", "黄芩": "黄芩", "黄柏": "黄柏", "当归": "当归",
    "熟地黄": "熟地黄", "生地黄": "生地黄", "茯苓": "茯苓", "白术": "白术",
    "陈皮": "陈皮", "桂枝": "桂枝", "麻黄": "麻黄", "生姜": "生姜",
    "大枣": "大枣", "柴胡": "柴胡", "薄荷": "薄荷", "连翘": "连翘",
    "金银花": "金银花", "板蓝根": "板蓝根", "枸杞子": "枸杞子",
}

# ==============================================================================
# 2. 全套“十八反”规则表（3 大类，18 组药对；附带同源扩展警示）
#    口诀：本草明言十八反，半蒌贝蔹及攻乌，藻戟遂芫俱战草，诸参辛芍叛藜芦。
# ==============================================================================

# (group_id, herb_a, herb_b, severity, note)
# 注：severity = "禁用" (药典明确配伍禁忌) | "警示" (文献扩展/同源争议提醒)
EIGHTEEN_INCOMPATIBLE: List[Tuple[str, str, str, str, str]] = [
    # 一、甘草反甘遂、大戟、海藻、芫花（4 组）
    ("18F-01", "甘草", "甘遂", "禁用", "十八反：藻戟遂芫俱战草。甘草与甘遂配伍可能增强毒性或抵消泻水逐饮作用。"),
    ("18F-02", "甘草", "大戟", "禁用", "十八反：藻戟遂芫俱战草。甘草反京大戟（药典明确禁忌）。"),
    ("18F-03", "甘草", "海藻", "禁用", "十八反：藻戟遂芫俱战草。甘草与海藻配伍属传统配伍禁忌（临床偶有特批如海藻玉壶汤需医师双签）。"),
    ("18F-04", "甘草", "芫花", "禁用", "十八反：藻戟遂芫俱战草。甘草与芫花配伍可能增强毒性反应。"),
    # 二、乌头（川乌/草乌/附子）反半夏、瓜蒌、贝母、白蔹、白及（经典 5 味；拆分乌头三药便于精准溯源）
    ("18F-05", "川乌", "半夏", "禁用", "十八反：半蒌贝蔹及攻乌。川乌反半夏（含生/法/姜/清半夏）。"),
    ("18F-06", "川乌", "瓜蒌", "禁用", "十八反：半蒌贝蔹及攻乌。川乌反全瓜蒌、瓜蒌皮、瓜蒌子。"),
    ("18F-07", "川乌", "贝母", "禁用", "十八反：半蒌贝蔹及攻乌。川乌反川贝母、浙贝母、平贝母等。"),
    ("18F-08", "川乌", "白蔹", "禁用", "十八反：半蒌贝蔹及攻乌。川乌反白蔹。"),
    ("18F-09", "川乌", "白及", "禁用", "十八反：半蒌贝蔹及攻乌。川乌反白及。"),
    ("18F-10", "草乌", "半夏", "禁用", "十八反：半蒌贝蔹及攻乌。草乌反半夏（含生/法/姜/清半夏）。"),
    ("18F-11", "草乌", "瓜蒌", "禁用", "十八反：半蒌贝蔹及攻乌。草乌反全瓜蒌、瓜蒌皮、瓜蒌子。"),
    ("18F-12", "草乌", "贝母", "禁用", "十八反：半蒌贝蔹及攻乌。草乌反川贝母、浙贝母等。"),
    ("18F-13", "草乌", "白蔹", "禁用", "十八反：半蒌贝蔹及攻乌。草乌反白蔹。"),
    ("18F-14", "草乌", "白及", "禁用", "十八反：半蒌贝蔹及攻乌。草乌反白及。"),
    # 附子为乌头子根，药典及临床审方系统均与乌头同等列禁
    ("18F-15", "附子", "半夏", "禁用", "十八反（乌头类附子）：附子（含黑顺片/白附片/淡附片/炮附片）反半夏。"),
    ("18F-16", "附子", "瓜蒌", "禁用", "十八反（乌头类附子）：附子反瓜蒌。"),
    ("18F-17", "附子", "贝母", "禁用", "十八反（乌头类附子）：附子反川贝母、浙贝母等。"),
    ("18F-18", "附子", "白蔹", "禁用", "十八反（乌头类附子）：附子反白蔹。"),
    ("18F-19", "附子", "白及", "禁用", "十八反（乌头类附子）：附子反白及。"),
    # 三、藜芦反诸参（人参/沙参/丹参/玄参/苦参及延伸西洋参/党参）、细辛、芍药（白芍/赤芍）
    ("18F-20", "藜芦", "人参", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反人参（含红参/生晒参等）。"),
    ("18F-21", "藜芦", "沙参", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反南沙参、北沙参。"),
    ("18F-22", "藜芦", "丹参", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反丹参。"),
    ("18F-23", "藜芦", "玄参", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反玄参。"),
    ("18F-24", "藜芦", "苦参", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反苦参。"),
    ("18F-25", "藜芦", "细辛", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反细辛。"),
    ("18F-26", "藜芦", "芍药", "禁用", "十八反：诸参辛芍叛藜芦。藜芦反赤芍、白芍。"),
    # 临床审方扩展同源警示（注明并非《药典》逐字正条但审方系统常需拦截复核）
    ("18F-EXT-01", "藜芦", "西洋参", "警示", "十八反扩展警示：西洋参属五加科人参属，与人参同源，临床审方建议按反藜芦复核。"),
    ("18F-EXT-02", "藜芦", "党参", "警示", "十八反扩展警示：历代临床常以党参代人参，建议与藜芦同用时由医师确认。"),
    ("18F-EXT-03", "甘草", "红大戟", "警示", "十八反扩展警示：药典明确甘草反京大戟；红大戟（茜草科）传统亦常按大戟类提醒药师复核。"),
    ("18F-EXT-04", "川乌", "天花粉", "警示", "十八反扩展警示：天花粉为瓜蒌根，部分医院审方规则将其纳入“瓜蒌类”与乌头同用警示。"),
    ("18F-EXT-05", "草乌", "天花粉", "警示", "十八反扩展警示：天花粉为瓜蒌根，与草乌同用建议药师复核。"),
    ("18F-EXT-06", "附子", "天花粉", "警示", "十八反扩展警示：天花粉为瓜蒌根，与附子同用建议药师复核。"),
]

# 经典 18 组反药核心摘要清单（用于元信息与校验）
CLASSIC_18_CORE_GROUPS = (
    ("甘草", "甘遂"), ("甘草", "大戟"), ("甘草", "海藻"), ("甘草", "芫花"),
    ("乌头", "半夏"), ("乌头", "瓜蒌"), ("乌头", "贝母"), ("乌头", "白蔹"), ("乌头", "白及"),
    ("藜芦", "人参"), ("藜芦", "沙参"), ("藜芦", "丹参"), ("藜芦", "玄参"),
    ("藜芦", "苦参"), ("藜芦", "细辛"), ("藜芦", "白芍"), ("藜芦", "赤芍"), ("藜芦", "西洋参"),
)

# ==============================================================================
# 3. 全套“十九畏”规则表（9 大组）
#    口诀：硫黄朴硝、水银砒霜、狼毒密陀僧、巴豆牵牛、丁香郁金、
#          牙硝三棱、川乌草乌犀角、人参五灵脂、官桂石脂。
# ==============================================================================

NINETEEN_ANTAGONISMS: List[Tuple[str, str, str, str, str]] = [
    ("19W-01", "硫黄", "朴硝", "禁用", "十九畏：硫黄畏朴硝（含芒硝、玄明粉）。同用恐致毒副作用或药效拮抗。"),
    ("19W-02", "水银", "砒霜", "禁用", "十九畏：水银畏砒霜（砒石/信石）。二者均为剧毒矿物药，严禁混用。"),
    ("19W-03", "狼毒", "密陀僧", "禁用", "十九畏：狼毒畏密陀僧。二者均有毒，忌同用。"),
    ("19W-04", "巴豆", "牵牛子", "禁用", "十九畏：巴豆（含巴豆霜）畏牵牛（含牵牛子、黑丑、白丑）。峻下逐水叠加易致剧烈腹泻脱水。"),
    ("19W-05", "丁香", "郁金", "禁用", "十九畏：丁香（公丁香/母丁香）畏郁金。药典列为配伍禁忌。"),
    ("19W-06", "牙硝", "三棱", "禁用", "十九畏：牙硝畏京三棱。临床亦需关注芒硝/朴硝与三棱合用。"),
    ("19W-06B", "朴硝", "三棱", "警示", "十九畏扩展：芒硝/朴硝与牙硝同属硫酸钠系矿物，合用三棱时建议药师复核。"),
    ("19W-07A", "川乌", "犀角", "禁用", "十九畏：川乌畏犀角（现犀角已禁用）。"),
    ("19W-07B", "草乌", "犀角", "禁用", "十九畏：草乌畏犀角（现犀角已禁用）。"),
    ("19W-07C", "川乌", "水牛角", "警示", "十九畏替代品提示：水牛角常替代犀角，与川乌同用建议药师复核配伍目的。"),
    ("19W-07D", "草乌", "水牛角", "警示", "十九畏替代品提示：水牛角常替代犀角，与草乌同用建议药师复核配伍目的。"),
    ("19W-08", "人参", "五灵脂", "禁用", "十九畏：人参畏五灵脂。药典规定不宜同用（临床特定活血补虚方需医师双签）。"),
    ("19W-09", "肉桂", "赤石脂", "禁用", "十九畏：官桂（肉桂）畏赤石脂（石脂）。不宜同用，若临床必用须医师确认。"),
]

# ==============================================================================
# 4. 药典常用饮片毒性/推荐剂量上限表（单位：g，单帖/日用参考，标注来源口径）
# ==============================================================================

# (max_daily_g, min_daily_g, toxic_level, external_only_hint, note)
DOSE_LIMIT_TABLE: Dict[str, Tuple[float, float, str, bool, str]] = {
    "川乌": (3.0, 1.5, "大毒", False, "须用制川乌先煎30–60分钟；生品严禁内服，限外用。"),
    "草乌": (3.0, 1.5, "大毒", False, "须用制草乌先煎30–60分钟；生品严禁内服，限外用。"),
    "附子": (15.0, 3.0, "大毒", False, "黑顺片/白附片/炮附片宜先煎30–60分钟；超15g属超药典参考上限，需严密监护乌头碱中毒。"),
    "细辛": (3.0, 1.0, "小毒", False, "《中国药典》汤剂参考用量1–3g；含马兜铃酸部位(仅用根及根茎)，超3g须药师复核。"),
    "半夏": (9.0, 3.0, "有毒", False, "内服须用法/姜/清半夏；生半夏多外用，内服需极慎并久煎。"),
    "天南星": (9.0, 3.0, "有毒", False, "内服须用制天南星；生天南星严禁擅自内服，一般外用。"),
    "白附子": (6.0, 3.0, "有毒", False, "基原提醒：须区分禹白附(天南星科)与关白附(毛茛科乌头属)，勿与附子混淆；生品一般外用。"),
    "禹白附": (6.0, 3.0, "有毒", False, "天南星科独角莲块茎，生品外用，制后内服3–6g。"),
    "关白附": (3.0, 1.0, "有毒", False, "毛茛科乌头属块根，含生物碱，拟议参考宜慎用减量，严禁与附子混称。"),
    "甘遂": (1.5, 0.5, "有毒", False, "醋制减毒，不宜入煎剂，多入丸散0.5–1.5g。"),
    "大戟": (3.0, 1.5, "有毒", False, "京大戟醋制减毒，1.5–3g。"),
    "芫花": (3.0, 1.5, "有毒", False, "醋芫花1.5–3g。"),
    "巴豆": (0.3, 0.1, "大毒", False, "多用巴豆霜入丸散0.1–0.3g，严禁生品超量内服。"),
    "牵牛子": (6.0, 3.0, "有毒", False, "3–6g。"),
    "马钱子": (0.6, 0.3, "大毒", False, "制马钱子0.3–0.6g，入丸散；生马钱子仅外用。"),
    "朱砂": (0.5, 0.1, "有毒", False, "0.1–0.5g，多入丸散，不宜久服、忌火煅。"),
    "雄黄": (0.1, 0.05, "有毒", False, "0.05–0.1g，入丸散；外用适量，忌火煅（防生成三氧化二砷）。"),
    "全蝎": (6.0, 3.0, "有毒", False, "3–6g。"),
    "蜈蚣": (5.0, 3.0, "有毒", False, "3–5g（或1–3条）。"),
    "斑蝥": (0.06, 0.03, "大毒", False, "0.03–0.06g，多外用，内服极慎。"),
    "千金子": (1.0, 0.5, "有毒", False, "千金子霜0.5–1g，入丸散。"),
    "商陆": (9.0, 3.0, "有毒", False, "3–9g，醋制减毒。"),
    "洋金花": (0.5, 0.3, "有毒", False, "0.3–0.5g，宜入丸散。"),
    "闹羊花": (1.5, 0.6, "有毒", False, "0.6–1.5g，多外用浸酒。"),
    "天仙子": (0.6, 0.06, "大毒", False, "0.06–0.6g。"),
    "蟾酥": (0.03, 0.015, "有毒", False, "0.015–0.03g，多入丸散或外用。"),
    "苦杏仁": (10.0, 5.0, "小毒", False, "5–10g，入煎剂宜后下，防氢氰酸中毒。"),
    "吴茱萸": (5.0, 2.0, "小毒", False, "2–5g。"),
    "川楝子": (10.0, 5.0, "小毒", False, "5–10g，有肝毒性报道，忌超量久服。"),
    "艾叶": (9.0, 3.0, "小毒", False, "3–9g；外用适量，内服忌大剂量久服。"),
    "硫黄": (3.0, 1.5, "有毒", True, "《药典》外用为主，内服仅限丸散1.5–3g且须制用。"),
    "砒霜": (0.0, 0.0, "大毒", True, "剧毒矿物药，普通中药饮片处方禁止内服。"),
    "水银": (0.0, 0.0, "大毒", True, "剧毒重金属，严禁普通处方内服。"),
    "红粉": (0.0, 0.0, "大毒", True, "仅限外用，严禁内服。"),
    "轻粉": (0.2, 0.1, "大毒", True, "外用为主，极少内服（0.1–0.2g）。"),
    "升药": (0.0, 0.0, "大毒", True, "仅限外用拔毒，严禁内服。"),
    "炉甘石": (0.0, 0.0, "常规", True, "经典外用眼科/皮肤科饮片，一般不内服。"),
    "蛇床子": (9.0, 3.0, "常规", False, "多外用，内服3–9g。"),
    "白矾": (1.5, 0.6, "常规", False, "外用为主，内服0.6–1.5g。"),
    "木鳖子": (1.2, 0.9, "有毒", True, "外用为主，内服须制后极慎0.9–1.2g。"),
}

# 明确生品禁内服关键词（用户输入原文匹配）
RAW_ORAL_FORBIDDEN = {
    "生川乌", "生草乌", "生附子", "生半夏", "生天南星", "生南星",
    "生马钱子", "生白附子", "生巴豆", "砒霜", "砒石", "信石",
    "水银", "红粉", "升药", "白降丹", "炉甘石",
}

# ==============================================================================
# 5. 妊娠禁用 / 慎用高频中药库（参考《中国药典》2020/2025）
# ==============================================================================

PREGNANCY_FORBIDDEN = {
    "巴豆", "牵牛子", "大戟", "红大戟", "甘遂", "芫花", "商陆", "麝香",
    "水蛭", "虻虫", "斑蝥", "三棱", "莪术", "马钱子", "川乌", "草乌",
    "附子", "天南星", "半夏", "白附子", "禹白附", "关白附", "雄黄",
    "朱砂", "轻粉", "红粉", "砒霜", "水银", "升药", "蜈蚣", "全蝎",
    "千金子", "洋金花", "闹羊花", "天仙子", "土鳖虫", "蟾酥", "雷公藤",
    "狼毒", "木鳖子", "大枫子", "藤黄", "硫黄", "藜芦", "密陀僧",
}

PREGNANCY_CAUTION = {
    "桃仁", "红花", "藏红花", "牛膝", "大黄", "朴硝", "牙硝", "枳实",
    "枳壳", "厚朴", "肉桂", "干姜", "穿山甲", "乳香", "没药", "延胡索",
    "益母草", "川芎", "丹参", "泽兰", "王不留行", "凌霄花", "皂角刺",
    "天花粉", "芦荟", "番泻叶", "薏苡仁", "牡丹皮", "吴茱萸", "苦杏仁",
    "冰片", "郁金", "白矾",
}

# ==============================================================================
# 6. 含乌头碱中成药 & 感冒/滋补中成药冲突（D42587-C3-22）
# ==============================================================================

ACONITINE_PATENT_DRUGS = (
    "虎力散", "强力天麻杜仲", "祛风止痛", "尪痹", "复方夏天无",
    "追风透骨", "小活络丸", "大活络丸", "木瓜丸", "舒筋丸",
    "附子理中", "桂附地黄", "金匮肾气", "右归丸", "疏风定痛",
    "三七伤药", "七厘散", "云南白药",
)

COLD_PATENT_DRUGS = (
    "感冒清热", "银翘解毒", "连花清瘟", "莲花清瘟", "桑菊感冒",
    "九味羌活", "通宣理肺", "荆防颗粒", "小柴胡颗粒", "抗病毒口服液",
    "板蓝根", "复方氨酚", "感康", "双黄连",
)

TONIC_PATENT_DRUGS = (
    "人参归脾", "十全大补", "六味地黄", "八珍丸", "补中益气",
    "复方阿胶", "生脉饮", "知柏地黄", "归脾丸", "参苓白术",
    "杞菊地黄", "黄芪精", "人参健脾",
)

# ==============================================================================
# 7. 双硫仑样反应药物与含乙醇药/饮酒清单（D42587-C3-21）
# ==============================================================================

DISULFIRAM_DRUGS: Dict[str, Tuple[str, str]] = {
    # 头孢菌素类（尤其含甲硫四氮唑 MTT / 类似侧链）
    "头孢哌酮": ("高风险", "头孢类（含MTT侧链），停药后至少7日内严格禁酒及含乙醇制剂。"),
    "头孢曲松": ("高风险", "头孢类，可诱发双硫仑样反应，停药后5–7日内禁乙醇。"),
    "头孢替安": ("高风险", "头孢类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "头孢美唑": ("高风险", "头孢类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "头孢米诺": ("高风险", "头孢类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "头孢甲肟": ("高风险", "头孢类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "头孢孟多": ("高风险", "头孢类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "拉氧头孢": ("高风险", "氧头孢烯类（含MTT侧链），停药后至少7日内禁乙醇。"),
    "头孢尼西": ("中风险", "头孢类，建议停药后5–7日内禁乙醇。"),
    "头孢匹胺": ("中风险", "头孢类，建议停药后5–7日内禁乙醇。"),
    "头孢克洛": ("中风险", "头孢类口服药，报道有双硫仑样风险，建议避乙醇。"),
    "头孢拉定": ("中风险", "头孢类，临床建议用药期间及停药后避免饮酒。"),
    "头孢呋辛": ("中风险", "头孢类，临床建议用药期间及停药后避免饮酒。"),
    "头孢克肟": ("中风险", "头孢类，临床建议用药期间及停药后避免饮酒。"),
    "头孢氨苄": ("中风险", "头孢类，临床建议用药期间及停药后避免饮酒。"),
    "头孢他啶": ("中风险", "头孢类，临床建议用药期间及停药后避免饮酒。"),
    # 硝基咪唑类
    "甲硝唑": ("高风险", "硝基咪唑类，典型双硫仑样反应诱发药，停药后至少7日内禁乙醇。"),
    "替硝唑": ("高风险", "硝基咪唑类，停药后至少7日内禁乙醇。"),
    "奥硝唑": ("高风险", "硝基咪唑类，停药后至少7日内禁乙醇。"),
    "塞克硝唑": ("高风险", "硝基咪唑类，停药后至少7日内禁乙醇。"),
    # 其他已知风险药物
    "呋喃唑酮": ("高风险", "硝基呋喃类，停药后建议7日内禁乙醇。"),
    "氯霉素": ("中风险", "可抑制乙醛脱氢酶，建议避乙醇。"),
    "酮康唑": ("中风险", "咪唑类抗真菌药，建议避乙醇。"),
    "灰黄霉素": ("中风险", "抗真菌药，可能诱发潮红/心动过速等双硫仑样反应。"),
    "格列本脲": ("中风险", "磺脲类降糖药，叠加乙醇可致低血糖及双硫仑样反应。"),
    "格列吡嗪": ("中风险", "磺脲类降糖药，叠加乙醇可致双硫仑样反应。"),
    "华法林": ("中风险", "可影响凝血与酒精代谢，建议严控乙醇。"),
}

# 含乙醇制剂（注意：藿香正气“液/口服液/软胶囊/丸”无醇，不可误报！）
ETHANOL_CONTAINING_PRODUCTS: Tuple[str, ...] = (
    "藿香正气水", "十滴水", "正骨水", "氢化可的松注射液", "地西泮注射液",
    "硝酸甘油注射液", "去乙酰毛花苷", "左卡尼汀", "乙醇", "酒精", "碘酊",
    "红花油", "风湿药酒", "药酒", "酒剂", "酊剂", "白酒", "啤酒", "红酒",
    "黄酒", "洋酒", "料酒",
)

ETHANOL_FREE_EXCEPTIONS: Tuple[str, ...] = (
    "藿香正气口服液", "藿香正气液", "藿香正气软胶囊", "藿香正气丸", "藿香正气片",
    "藿香正气滴丸",
)


# ==============================================================================
# 8. 数据结构与解析器
# ==============================================================================

@dataclass
class RxItem:
    raw: str
    name: str
    canonical: str
    dose_g: Optional[float] = None
    unit_raw: Optional[str] = None
    route: Optional[str] = None  # "oral" | "external" | None


@dataclass
class Finding:
    rule_id: str
    category: str       # 十八反 | 十九畏 | 毒性超量 | 给药途径 | 乌头碱叠加 | 中成药冲突 | 双硫仑反应 | 妊娠禁用 | 妊娠慎用 | 基原辨析
    severity: str       # BLOCK(禁用/严重) | WARN(警示/慎用) | INFO(辨析/提醒)
    items: List[str]
    message: str
    suggestion: str


@dataclass
class AuditResult:
    schema_version: str
    input_items: List[Dict[str, object]]
    context: Dict[str, object]
    risk_level: str     # HIGH | MEDIUM | LOW | PASS
    blocked: bool
    summary: Dict[str, int]
    findings: List[Dict[str, object]] = field(default_factory=list)
    disclaimer: str = (
        "本审核结果基于公开药典与确定性规则初筛生成，仅作处方前置辅助复核之用，"
        "不替代执业医师、执业药师的最终诊断、辨证加减及双签签发。"
    )


_UNIT_TO_GRAM = {
    "g": 1.0, "克": 1.0, "mg": 0.001, "毫克": 0.001,
    "kg": 1000.0, "千克": 1000.0, "钱": 3.125,  # 按十六两制1钱≈3.125g折算并提示
}

_SPLIT_RE = re.compile(r"[,，;；、\n\r]+")
_ITEM_RE = re.compile(
    r"^(?P<name>[^\d\s\(\)（）]+)\s*"
    r"(?P<dose>\d+(?:\.\d+)?)?\s*"
    r"(?P<unit>mg|kg|g|毫克|千克|克|钱|片|袋|粒|支|丸|瓶|mL|ml|毫升)?\s*"
    r"(?P<extra>.*)$"
)


def parse_rx_text(rx_text: str) -> List[RxItem]:
    """解析逗号/顿号/换行分隔的处方字符串为结构化条目。"""
    items: List[RxItem] = []
    for chunk in _SPLIT_RE.split(rx_text.strip()):
        token = chunk.strip()
        if not token:
            continue
        route: Optional[str] = None
        if any(k in token for k in ("外用", "熏洗", "外敷", "泡脚", "外擦", "含漱")):
            route = "external"
        elif any(k in token for k in ("口服", "内服", "冲服", "煎服", "顿服", "吞服")):
            route = "oral"

        cleaned = re.sub(r"[（(][^）)]*[）)]", "", token).strip()
        m = _ITEM_RE.match(cleaned)
        if not m:
            name = cleaned
            dose_g = None
            unit_raw = None
        else:
            name = m.group("name").strip()
            dose_str = m.group("dose")
            unit_raw = m.group("unit")
            dose_g = None
            if dose_str and unit_raw in _UNIT_TO_GRAM:
                dose_g = round(float(dose_str) * _UNIT_TO_GRAM[unit_raw], 6)

        canonical = HERB_ALIAS_MAP.get(name, name)
        items.append(RxItem(raw=token, name=name, canonical=canonical, dose_g=dose_g, unit_raw=unit_raw, route=route))
    return items


def _match_disulfiram_drug(item: RxItem) -> Optional[Tuple[str, str, str]]:
    for drug, (level, desc) in DISULFIRAM_DRUGS.items():
        if drug in item.raw or drug in item.name:
            return drug, level, desc
    return None


def _is_ethanol_product(item: RxItem) -> bool:
    for exc in ETHANOL_FREE_EXCEPTIONS:
        if exc in item.raw:
            return False
    return any(p in item.raw for p in ETHANOL_CONTAINING_PRODUCTS)


def audit_prescription(
    rx_text: str,
    *,
    pregnant: bool = False,
    alcohol: bool = False,
    route_default: str = "oral",
) -> AuditResult:
    """执行全维度确定性处方审核。"""
    items = parse_rx_text(rx_text)
    findings: List[Finding] = []

    # 建立规范名 -> 原始条目列表索引
    by_canonical: Dict[str, List[RxItem]] = {}
    for it in items:
        by_canonical.setdefault(it.canonical, []).append(it)

    canon_set = set(by_canonical.keys())

    # 1. 基原辨析提醒（白附子 vs 附子）
    if "白附子" in by_canonical:
        findings.append(Finding(
            rule_id="ID-BAIFUZI",
            category="基原辨析",
            severity="INFO",
            items=[x.raw for x in by_canonical["白附子"]],
            message="处方含未注明基原的“白附子”，须区分禹白附（天南星科）与关白附（毛茛科乌头属），且勿与“附子”混淆。",
            suggestion="请处方医师明确写明“制禹白附”或“关白附”及炮制工艺。",
        ))

    # 2. 十八反检查（双向对称匹配，去重）
    seen_rules = set()
    for rule_id, a, b, sev, note in EIGHTEEN_INCOMPATIBLE:
        if a in canon_set and b in canon_set and rule_id not in seen_rules:
            seen_rules.add(rule_id)
            raw_a = "、".join(x.raw for x in by_canonical[a])
            raw_b = "、".join(x.raw for x in by_canonical[b])
            findings.append(Finding(
                rule_id=rule_id,
                category="十八反",
                severity="BLOCK" if sev == "禁用" else "WARN",
                items=[raw_a, raw_b],
                message=f"命中{rule_id} [{a} × {b}]：{note}",
                suggestion="严禁常规配伍；建议更换替代饮片或由执业医师双签确认并详述临床指征与监护方案。",
            ))

    # 3. 十九畏检查（双向对称匹配）
    for rule_id, a, b, sev, note in NINETEEN_ANTAGONISMS:
        if a in canon_set and b in canon_set and rule_id not in seen_rules:
            seen_rules.add(rule_id)
            raw_a = "、".join(x.raw for x in by_canonical[a])
            raw_b = "、".join(x.raw for x in by_canonical[b])
            findings.append(Finding(
                rule_id=rule_id,
                category="十九畏",
                severity="BLOCK" if sev == "禁用" else "WARN",
                items=[raw_a, raw_b],
                message=f"命中{rule_id} [{a} × {b}]：{note}",
                suggestion="不宜同用；请医师评估更换药味或减毒替代，若确需同用须双签留痕。",
            ))

    # 4. 毒性饮片剂量上限与外用误内服核查（同规范名合并累计）
    for canon, grp in by_canonical.items():
        # 检查生品/外用误内服
        for it in grp:
            eff_route = it.route or route_default
            if eff_route == "oral" and it.name in RAW_ORAL_FORBIDDEN:
                findings.append(Finding(
                    rule_id=f"ROUTE-{canon}",
                    category="给药途径",
                    severity="BLOCK",
                    items=[it.raw],
                    message=f"外用/生品剧毒警示：“{it.name}”在当前内服给药途径下存在严重中毒或误用风险。",
                    suggestion="核实是否为外用方；若确需内服须改用合规炮制品并注明先煎/限量。",
                ))
            elif eff_route == "oral" and canon in DOSE_LIMIT_TABLE:
                _, _, _, ext_only, note = DOSE_LIMIT_TABLE[canon]
                if ext_only and it.name not in RAW_ORAL_FORBIDDEN:
                    findings.append(Finding(
                        rule_id=f"ROUTE-EXT-{canon}",
                        category="给药途径",
                        severity="WARN",
                        items=[it.raw],
                        message=f"“{it.raw}”属传统外用为主药材，当前按内服途径审核：{note}",
                        suggestion="请确认给药途径及炮制规格。",
                    ))

        # 剂量核查（仅内服或未标明外用且录有克重时）
        if canon in DOSE_LIMIT_TABLE:
            max_g, min_g, tox_level, ext_only, note = DOSE_LIMIT_TABLE[canon]
            oral_doses = [
                it for it in grp
                if (it.route or route_default) == "oral" and it.dose_g is not None
            ]
            if oral_doses:
                total_g = round(sum(it.dose_g for it in oral_doses if it.dose_g is not None), 6)
                if max_g == 0.0:
                    continue  # 已由给药途径阻断
                if total_g > max_g:
                    has_qian = any(it.unit_raw == "钱" for it in oral_doses)
                    qian_tip = "（注：输入单位含“钱”，按1钱=3.125g折算，请核对处方习惯是否按5g计）" if has_qian else ""
                    findings.append(Finding(
                        rule_id=f"DOSE-{canon}",
                        category="毒性超量",
                        severity="BLOCK" if tox_level == "大毒" else "WARN",
                        items=[x.raw for x in oral_doses],
                        message=(
                            f"“{canon}”（{tox_level}）单帖/日用参考上限 {max_g}g，当前合计 {total_g}g，"
                            f"超出上限 {round(total_g - max_g, 4)}g。{note}{qian_tip}"
                        ),
                        suggestion="请核实剂型/煎法及患者体重耐受；超药典极量须执业医师重签确认。",
                    ))

    # 5. 含乌头碱中成药叠加 & 感冒/滋补中成药冲突（D42587-C3-22）
    aconitine_hits = [it.raw for it in items if any(k in it.raw for k in ACONITINE_PATENT_DRUGS)]
    if len(aconitine_hits) >= 2:
        findings.append(Finding(
            rule_id="COMBO-ACONITINE",
            category="乌头碱叠加",
            severity="BLOCK",
            items=aconitine_hits,
            message=f"处方同时包含 {len(aconitine_hits)} 种可能含乌头碱/附子成分中成药，易致乌头碱蓄积性心律失常与神经毒性。",
            suggestion="避免叠加联用，核查各制剂说明书中川乌/草乌/附子/雪上一枝蒿含量。",
        ))
    # 同时含饮片乌头/附子 + 含乌头碱中成药亦提醒
    herb_aconite = [it.raw for it in items if it.canonical in ("川乌", "草乌", "附子")]
    if len(aconitine_hits) == 1 and herb_aconite:
        findings.append(Finding(
            rule_id="COMBO-ACONITINE-MIX",
            category="乌头碱叠加",
            severity="WARN",
            items=herb_aconite + aconitine_hits,
            message="饮片乌头/附子与含乌头碱中成药同用，存在生物碱剂量叠加风险。",
            suggestion="核算总乌头碱暴露量并加强心电/神经症状监护。",
        ))

    cold_hits = [it.raw for it in items if any(k in it.raw for k in COLD_PATENT_DRUGS)]
    tonic_hits = [it.raw for it in items if any(k in it.raw for k in TONIC_PATENT_DRUGS)]
    if cold_hits and tonic_hits:
        findings.append(Finding(
            rule_id="COMBO-COLD-TONIC",
            category="中成药冲突",
            severity="WARN",
            items=cold_hits + tonic_hits,
            message="解表/清热感冒中成药与滋补性中成药同用，中医辨证易致“闭门留寇”延误病情。",
            suggestion="感冒急性期一般建议暂停温补/滋腻补益中成药，或由医师辨证调整。",
        ))

    # 6. 双硫仑样反应审查（D42587-C3-21）
    disulfiram_hits: List[Tuple[RxItem, str, str, str]] = []
    ethanol_hits: List[RxItem] = []
    for it in items:
        m = _match_disulfiram_drug(it)
        if m:
            disulfiram_hits.append((it, m[0], m[1], m[2]))
        if _is_ethanol_product(it):
            ethanol_hits.append(it)

    if disulfiram_hits and (alcohol or ethanol_hits):
        sources = [e.raw for e in ethanol_hits]
        if alcohol:
            sources.append("饮酒/含乙醇暴露(--alcohol)")
        for it, drug, lvl, desc in disulfiram_hits:
            findings.append(Finding(
                rule_id=f"DISULFIRAM-{drug}",
                category="双硫仑反应",
                severity="BLOCK",
                items=[it.raw] + sources,
                message=f"双硫仑样反应高危拦截：[{drug}]（{lvl}）与乙醇/含醇制剂联用可致面部潮红、胸闷、低血压甚至休克。{desc}",
                suggestion="立即停用乙醇/含醇药剂（如藿香正气水可改用不含乙醇的口服液/软胶囊），或更换非头孢/非硝基咪唑类方案。",
            ))
    elif disulfiram_hits:
        drug_names = "、".join(sorted({d for _, d, _, _ in disulfiram_hits}))
        findings.append(Finding(
            rule_id="DISULFIRAM-REMIND",
            category="双硫仑反应",
            severity="INFO",
            items=[it.raw for it, _, _, _ in disulfiram_hits],
            message=f"处方含双硫仑样反应风险药物（{drug_names}），当前未见饮酒或含醇制剂记录。",
            suggestion="用药期间及停药后至少7日内严格禁酒及藿香正气水、十滴水、酒剂、酊剂等含乙醇制剂。",
        ))

    # 7. 妊娠禁忌 / 慎用审查（D42587-C3-26/32）
    if pregnant:
        for canon in sorted(canon_set):
            if canon in PREGNANCY_FORBIDDEN:
                findings.append(Finding(
                    rule_id=f"PREG-BAN-{canon}",
                    category="妊娠禁用",
                    severity="BLOCK",
                    items=[x.raw for x in by_canonical[canon]],
                    message=f"妊娠禁用：“{canon}”属药典或临床公认妊娠禁用饮片/药材。",
                    suggestion="妊娠期禁用，请执业医师更换安全替代药味。",
                ))
            elif canon in PREGNANCY_CAUTION:
                findings.append(Finding(
                    rule_id=f"PREG-CAUTION-{canon}",
                    category="妊娠慎用",
                    severity="WARN",
                    items=[x.raw for x in by_canonical[canon]],
                    message=f"妊娠慎用：“{canon}”具活血、破气、峻下或温燥特性，妊娠期须慎用。",
                    suggestion="仅在充分权衡利弊且无替代方案时由产科/中医师双签慎用。",
                ))

    # 汇总风险等级
    n_block = sum(1 for f in findings if f.severity == "BLOCK")
    n_warn = sum(1 for f in findings if f.severity == "WARN")
    n_info = sum(1 for f in findings if f.severity == "INFO")

    if n_block > 0:
        risk_level = "HIGH"
    elif n_warn > 0:
        risk_level = "MEDIUM"
    elif n_info > 0:
        risk_level = "LOW"
    else:
        risk_level = "PASS"

    return AuditResult(
        schema_version=SCHEMA_VERSION,
        input_items=[asdict(it) for it in items],
        context={"pregnant": pregnant, "alcohol": alcohol, "route_default": route_default},
        risk_level=risk_level,
        blocked=(n_block > 0),
        summary={
            "total_items": len(items),
            "findings_total": len(findings),
            "block_count": n_block,
            "warn_count": n_warn,
            "info_count": n_info,
        },
        findings=[asdict(f) for f in findings],
    )


def format_markdown(res: AuditResult) -> str:
    badge = {"HIGH": "🔴 高危拦截（不通过）", "MEDIUM": "🟠 警示复核", "LOW": "🔵 常规提醒", "PASS": "🟢 未检出禁忌"}
    lines = [
        "# 中药配伍禁忌与用药安全零幻觉审核报告",
        "",
        f"- **综合结论**：{badge.get(res.risk_level, res.risk_level)}（`{res.risk_level}`）",
        f"- **审核场景**：妊娠=`{'是' if res.context['pregnant'] else '否'}` ｜ 饮酒/含醇暴露=`{'是' if res.context['alcohol'] else '否'}` ｜ 默认途径=`{res.context['route_default']}`",
        f"- **统计汇总**：药味/药品 **{res.summary['total_items']}** 项 ｜ 命中 **{res.summary['findings_total']}** 条（阻断 **{res.summary['block_count']}** / 警示 **{res.summary['warn_count']}** / 提醒 **{res.summary['info_count']}**）",
        "",
        "## 一、规范化解析明细",
        "",
        "| 原文 | 识别名 | 规范名 | 折算克重(g) | 途径 |",
        "|---|---|---|---:|---|",
    ]
    for it in res.input_items:
        dose = f"{it['dose_g']}" if it["dose_g"] is not None else "—"
        route = it["route"] or res.context["route_default"]
        lines.append(f"| {it['raw']} | {it['name']} | {it['canonical']} | {dose} | {route} |")

    lines.extend(["", "## 二、规则命中详情", ""])
    if not res.findings:
        lines.append("> 未检出十八反、十九畏、毒性超量、双硫仑样反应或妊娠禁忌命中。")
    else:
        lines.append("| 级别 | 规则编号 | 分类 | 涉及条目 | 审核依据 | 处理建议 |")
        lines.append("|---|---|---|---|---|---|")
        sev_label = {"BLOCK": "🔴 阻断", "WARN": "🟠 警示", "INFO": "🔵 提醒"}
        for f in res.findings:
            items_s = " / ".join(f["items"])
            lines.append(
                f"| {sev_label.get(f['severity'], f['severity'])} | `{f['rule_id']}` | {f['category']} "
                f"| {items_s} | {f['message']} | {f['suggestion']} |"
            )

    lines.extend(["", "---", f"> ⚠️ **免责声明**：{res.disclaimer}"])
    return "\n".join(lines)


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="中药十八反/十九畏配伍禁忌、毒性超量、双硫仑反应与妊娠禁忌零幻觉处方审核器"
    )
    p.add_argument("--rx", required=True, help="处方明细，逗号/顿号/分号分隔，如 '炙甘草 10g, 制甘遂 3g, 法半夏 9g, 制川乌 6g'")
    p.add_argument("--pregnant", action="store_true", help="启用妊娠期禁用/慎用审核")
    p.add_argument("--alcohol", action="store_true", help="标记患者近期饮酒或含乙醇暴露")
    p.add_argument("--route", choices=("oral", "external"), default="oral", help="未标注给药途径时的默认途径（默认 oral）")
    p.add_argument("--format", choices=("json", "md"), default="md", help="输出格式：json 或 md")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_cli().parse_args(argv)
    result = audit_prescription(
        args.rx,
        pregnant=args.pregnant,
        alcohol=args.alcohol,
        route_default=args.route,
    )
    if args.format == "json":
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
    else:
        print(format_markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
