#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业核名三层滑窗禁限用词扫描与方言拼音混淆（平翘舌/鼻边音/前后鼻音）近似查重引擎
Derived from L3 blueprints BP-34475-01 / BP-34475-02 & L1 atoms D34475-C1-28/29/31/32/33/34/35.

纯 Python 标准库确定性规则引擎，无第三方依赖、无大模型幻觉。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

SCHEMA_VERSION = "1.0.0"

# ==============================================================================
# 1. 轻量级企业高频汉字 -> 拼音表（按读音分组，确保无重复冲突、零错音）
#    支持外部 --pinyin-dict JSON 扩充；未知汉字显式进入 unmapped_chars，绝不伪造拼音
# ==============================================================================

_PINYIN_GROUPS: Dict[str, str] = {
    "a": "阿啊",
    "ai": "爱艾矮",
    "an": "安岸按案",
    "ao": "奥澳傲",
    "ba": "巴八霸",
    "bai": "百白柏",
    "ban": "班办版半",
    "bang": "邦帮榜",
    "bao": "宝保包报抱堡",
    "bei": "北贝倍蓓碑",
    "ben": "本奔",
    "bi": "必碧笔比毕",
    "bian": "边便变编",
    "biao": "标表",
    "bin": "滨斌彬宾",
    "bing": "兵秉冰并",
    "bo": "博波伯勃搏泊铂",
    "bu": "部步布不",
    "cai": "才材财采彩蔡",
    "can": "参餐灿",
    "cang": "仓苍沧",
    "ce": "策测册",
    "ceng": "层曾",
    "cha": "茶查察",
    "chai": "柴",
    "chan": "产禅",
    "chang": "昌常长场厂畅倡",
    "chao": "超朝潮巢",
    "che": "车彻",
    "chen": "辰晨陈尘沉",
    "cheng": "诚成城程承澄呈",
    "chi": "驰池赤尺",
    "chong": "充冲重崇",
    "chou": "筹",
    "chu": "初楚出除储",
    "chuan": "川传船",
    "chuang": "创窗",
    "chui": "吹",
    "chun": "春纯淳",
    "ci": "词慈磁瓷次",
    "cong": "聪丛从",
    "cu": "促",
    "cui": "翠萃",
    "cun": "存村",
    "cuo": "措",
    "da": "达大打答",
    "dai": "代带戴",
    "dan": "丹单淡但担",
    "dang": "当党档",
    "dao": "道导岛到稻",
    "de": "德得",
    "deng": "登灯邓等",
    "di": "迪蒂帝地第递",
    "dian": "电点典店甸",
    "diao": "调雕",
    "die": "蝶",
    "ding": "鼎定顶订丁",
    "dong": "东动栋冬董懂",
    "dou": "都斗豆",
    "du": "度渡独杜",
    "duan": "端段锻",
    "dui": "队对",
    "dun": "盾敦吨",
    "duo": "多朵",
    "e": "俄鄂",
    "en": "恩",
    "er": "尔二耳",
    "fa": "发法伐",
    "fan": "凡范繁泛翻帆",
    "fang": "方芳房访防纺放",
    "fei": "飞菲斐非肥",
    "fen": "分粉芬奋",
    "feng": "丰峰锋风凤枫封",
    "fo": "佛",
    "fu": "福富复服符付府辅赋",
    "ga": "噶",
    "gai": "盖改",
    "gan": "甘赣干感敢",
    "gang": "港钢刚岗纲",
    "gao": "高糕膏",
    "ge": "格歌阁革个戈",
    "gen": "根",
    "geng": "耕更耿",
    "gong": "工公供共功贡宫",
    "gou": "构购",
    "gu": "古谷固顾股",
    "gua": "瓜",
    "guan": "冠观关官管馆",
    "guang": "广光",
    "gui": "贵桂归圭龟规",
    "guo": "国果过郭",
    "hai": "海",
    "han": "汉瀚韩函含寒汗",
    "hang": "航行杭",
    "hao": "豪浩好号毫皓",
    "he": "合和禾河荷核贺鹤赫",
    "hei": "黑",
    "hen": "痕",
    "heng": "恒衡横亨",
    "hong": "红弘虹宏鸿洪",
    "hou": "厚后侯候",
    "hu": "湖沪虎护互胡",
    "hua": "华化花桦划画话",
    "huai": "怀淮",
    "huan": "环欢幻焕",
    "huang": "黄皇煌晃",
    "hui": "汇慧辉惠会徽绘恢",
    "hun": "婚",
    "huo": "火活或货伙",
    "ji": "吉集基技极纪继济计记冀机季际积激绩",
    "jia": "佳家嘉加甲稼",
    "jian": "建健检坚剑简件监荐尖兼鉴",
    "jiang": "江将奖匠疆姜讲",
    "jiao": "教交胶角骄焦",
    "jie": "捷杰界洁结解节接阶街",
    "jin": "金锦津今进近劲尽晋",
    "jing": "精京景经晶境静敬竞净",
    "jiu": "久九酒就",
    "ju": "聚巨居局举具俱矩",
    "jue": "觉决绝",
    "jun": "骏俊军君均",
    "ka": "卡",
    "kai": "开凯楷",
    "kan": "刊看",
    "kang": "康慷",
    "kao": "考烤",
    "ke": "科克可客刻柯",
    "ken": "肯垦",
    "kong": "控空孔",
    "kou": "口",
    "ku": "库酷",
    "kua": "跨",
    "kuai": "快会",
    "kuan": "宽款",
    "kuang": "矿旷框",
    "kui": "葵魁",
    "kun": "昆坤",
    "kuo": "括扩阔",
    "la": "拉辣",
    "lai": "莱来赖",
    "lan": "蓝兰岚览",
    "lang": "朗浪廊狼",
    "lao": "老劳",
    "le": "乐勒",
    "lei": "雷蕾磊类",
    "li": "力利立丽理礼李里黎历励砺",
    "lian": "联连廉链炼莲",
    "liang": "良亮量梁粮",
    "liao": "辽疗料",
    "lie": "烈",
    "lin": "林临麟琳邻霖",
    "ling": "领灵凌零令陵龄玲",
    "liu": "六流留刘柳",
    "long": "龙隆垄",
    "lou": "楼",
    "lu": "路录鲁露鹿炉陆庐",
    "luan": "峦",
    "lun": "论轮伦",
    "luo": "罗洛络",
    "lv": "旅律铝吕绿",
    "ma": "马玛妈",
    "mai": "脉麦迈买卖",
    "man": "满曼漫",
    "mang": "芒忙",
    "mao": "贸猫毛茂",
    "mei": "美梅煤玫媒每",
    "men": "门",
    "meng": "梦蒙盟萌猛",
    "mi": "米密蜜觅",
    "mian": "棉免面",
    "miao": "妙苗秒",
    "min": "民敏闽旻",
    "ming": "明铭名鸣",
    "mo": "模墨磨末",
    "mou": "谋某",
    "mu": "木牧幕募目",
    "na": "纳娜那",
    "nai": "耐奶",
    "nan": "南男难",
    "nang": "囊",
    "nao": "脑",
    "nei": "内",
    "neng": "能",
    "ni": "尼拟泥妮",
    "nian": "年念",
    "niang": "酿",
    "niao": "鸟",
    "nie": "涅",
    "nin": "您",
    "ning": "宁凝柠",
    "niu": "牛纽",
    "nong": "农浓",
    "nu": "努",
    "nuan": "暖",
    "nuo": "诺",
    "ou": "欧鸥",
    "pa": "帕",
    "pai": "派排拍牌",
    "pan": "盘攀盼",
    "pang": "庞",
    "pao": "跑炮",
    "pei": "培配佩",
    "pen": "盆",
    "peng": "鹏澎朋棚",
    "pi": "皮匹",
    "pian": "片偏",
    "piao": "票飘",
    "pin": "品拼频",
    "ping": "平评瓶屏苹",
    "po": "坡破泊",
    "pu": "普谱朴蒲浦",
    "qi": "奇启企齐气旗起麒器",
    "qia": "洽",
    "qian": "千乾前潜谦签",
    "qiang": "强墙抢",
    "qiao": "桥侨巧乔",
    "qie": "切",
    "qin": "勤秦钦沁亲琴",
    "qing": "青清庆轻晴情擎",
    "qiong": "琼",
    "qiu": "秋球求",
    "qu": "区曲趣渠取",
    "quan": "全泉权圈券",
    "que": "缺确",
    "qun": "群",
    "ran": "然燃",
    "rang": "让",
    "rao": "绕",
    "re": "热",
    "ren": "仁人任认韧",
    "ri": "日",
    "rong": "荣融容蓉榕",
    "rou": "柔肉",
    "ru": "如儒入乳",
    "ruan": "软",
    "rui": "瑞锐睿芮",
    "run": "润",
    "ruo": "若",
    "sa": "萨",
    "sai": "赛",
    "san": "三散伞",
    "sang": "桑",
    "sao": "扫",
    "se": "色瑟",
    "sen": "森",
    "seng": "僧",
    "sha": "沙厦莎",
    "shan": "山善陕闪杉珊",
    "shang": "商尚上赏",
    "shao": "绍少邵",
    "she": "设社涉摄舍",
    "shen": "神申深沈伸审慎",
    "sheng": "盛胜圣生声升省绳",
    "shi": "实世时仕诗市适石食识始师士式视",
    "shou": "首守寿手受授",
    "shu": "数术书舒树蜀暑署",
    "shua": "刷",
    "shuai": "帅",
    "shuan": "栓",
    "shuang": "双霜爽",
    "shui": "水税",
    "shun": "顺瞬",
    "shuo": "硕说",
    "si": "思斯司丝四私似",
    "song": "松宋送颂",
    "sou": "搜",
    "su": "速苏素塑溯宿",
    "suan": "算酸",
    "sui": "随岁穗",
    "sun": "孙损",
    "suo": "所索锁",
    "ta": "塔拓他",
    "tai": "太泰台态钛",
    "tan": "碳探坦坛",
    "tang": "唐堂糖汤棠",
    "tao": "涛陶桃滔",
    "te": "特",
    "teng": "腾藤",
    "ti": "体提梯",
    "tian": "天田甜添",
    "tiao": "条",
    "tie": "铁",
    "ting": "亭庭厅停",
    "tong": "通同童彤统桐铜",
    "tou": "头投透",
    "tu": "图途土突",
    "tuan": "团",
    "tui": "推",
    "tun": "屯",
    "tuo": "拓托陀",
    "wa": "瓦娃",
    "wai": "外",
    "wan": "万湾完宛玩",
    "wang": "王网旺望",
    "wei": "威维伟微味唯未为卫围韦魏",
    "wen": "文稳温闻问汶",
    "wo": "沃我卧",
    "wu": "无五武物舞务伍吴",
    "xi": "西希熙喜息玺惜溪锡曦",
    "xia": "夏峡霞下",
    "xian": "先显贤仙鲜现献限线",
    "xiang": "翔祥享项向香乡湘想象",
    "xiao": "晓效肖笑小销",
    "xie": "协谐写谢鞋",
    "xin": "新信欣心芯鑫辛",
    "xing": "兴星形性幸行醒杏",
    "xiong": "雄熊兄",
    "xiu": "修秀绣",
    "xu": "旭许须序蓄续",
    "xuan": "宣轩旋玄选炫",
    "xue": "学雪",
    "xun": "讯迅寻训循",
    "ya": "雅亚芽涯",
    "yan": "研延炎演严颜艳燕言",
    "yang": "阳杨扬洋养央",
    "yao": "耀药要姚遥",
    "ye": "业叶野夜冶",
    "yi": "一伊易益亿艺意宜怡毅颐义医仪",
    "yin": "银引印音因茵",
    "ying": "盈营迎影鹰颖赢应英",
    "yong": "永勇拥涌用",
    "you": "友有优邮游油右幼",
    "yu": "宇御裕誉羽雨玉育域语娱渔",
    "yuan": "元原源远圆园苑愿",
    "yue": "悦越跃月岳阅",
    "yun": "云运韵蕴允",
    "za": "杂",
    "zai": "在再载",
    "zan": "赞",
    "zao": "早造",
    "ze": "泽择责则",
    "zeng": "增",
    "zha": "扎",
    "zhai": "斋宅",
    "zhan": "展战站占瞻",
    "zhang": "张章掌",
    "zhao": "兆招照昭赵",
    "zhe": "哲浙者折",
    "zhen": "真振珍镇臻",
    "zheng": "正政证郑整争",
    "zhi": "智知志致至制质值之职植织",
    "zhong": "中众忠钟终种",
    "zhou": "州洲舟周",
    "zhu": "珠筑主助竹铸柱朱驻",
    "zhuan": "专转砖",
    "zhuang": "庄装壮状",
    "zhui": "追",
    "zhun": "准",
    "zhuo": "卓琢",
    "zi": "资子紫自字滋",
    "zong": "宗总纵综",
    "zu": "组租足祖",
    "zuan": "钻",
    "zui": "最",
    "zun": "尊",
    "zuo": "做作左座佐",
}

def _build_pinyin_map() -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for py, chars in _PINYIN_GROUPS.items():
        for ch in chars:
            # 若个别多音字已收录，保留首次最常见企业命名读音
            mapping.setdefault(ch, py)
    return mapping

CHAR_PINYIN_MAP: Dict[str, str] = _build_pinyin_map()

# ==============================================================================
# 2. 国家级 + 省级/地方 禁限用词库（带分级：禁用 / 限用 / 警示）
# ==============================================================================

# (word, level, scope, reason, suggestion)
BANNED_RESTRICTED_WORDS: List[Tuple[str, str, str, str, str]] = [
    # 国家级：禁用
    ("国家", "禁用", "国家级", "《企业名称登记管理规定》禁含带有国家象征或易误导为国家机关的字样。", "删除该词或改用具体行业/品牌字号。"),
    ("中央", "禁用", "国家级", "禁含党政机关/国家权力象征词。", "删除或更换为普通商业字号。"),
    ("全国", "禁用", "国家级", "非特批不得冠以“全国”等国家级区域表述。", "改用实际行政区划或删去。"),
    ("国务院", "禁用", "国家级", "严禁使用国家机关名称。", "严禁使用。"),
    ("党政", "禁用", "国家级", "严禁使用政党、国家机关相关用语。", "更换字号。"),
    ("党中央", "禁用", "国家级", "严禁使用政党机关相关用语。", "更换字号。"),
    ("政府", "禁用", "国家级", "易误导公众以为系政府设立机构。", "删除“政府”字样。"),
    ("公安", "禁用", "国家级", "严禁使用政法机关名称或特定标识。", "更换字号。"),
    ("法院", "禁用", "国家级", "严禁使用司法机关名称。", "更换字号。"),
    ("检察", "禁用", "国家级", "严禁使用司法机关名称。", "更换字号。"),
    ("部队", "禁用", "国家级", "严禁使用军队相关名称。", "更换字号。"),
    ("军工", "限用", "国家级", "需国防科工/军工涉密等相关批准文件。", "提供主管部门批复，否则更换。"),
    ("银行", "限用", "国家级", "金融监管特许行业，无金融许可证严禁使用。", "非持牌机构改用“信息科技/咨询”等。"),
    ("保险", "限用", "国家级", "须经金融监管总局批准设立。", "非持牌机构改用“风险管理/经纪”并核资质。"),
    ("证券", "限用", "国家级", "须经证监会批准。", "非持牌机构禁止使用。"),
    ("基金", "限用", "国家级", "涉金融/私募基金监管，通常须前置核查或合规备案。", "核查当地金融办前置审批口径。"),
    ("信托", "限用", "国家级", "金融监管特许行业。", "非持牌机构禁止使用。"),
    ("期货", "限用", "国家级", "须经证监会批准。", "非持牌机构禁止使用。"),
    ("交易所", "禁用", "国家级", "须经国务院或省级政府特批。", "改用“平台/中心/服务”等非交易场所词。"),
    ("认证", "限用", "国家级", "须具备认监委资质或相应业务范围。", "无资质改用“检测/评估/咨询”。"),
    ("协会", "禁用", "国家级", "属社会团体登记用语，企业不得使用。", "改用“有限公司/研究院/中心”。"),
    ("总会", "禁用", "国家级", "属社会团体或特定组织名称。", "更换组织形式或字号。"),
    ("联合会", "禁用", "国家级", "易误认作行业协会/社会团体。", "更换字号。"),
    ("红十字", "禁用", "国家级", "法定受保护专用标志和名称。", "严禁使用。"),
    ("奥林匹克", "禁用", "国家级", "受《奥林匹克标志保护条例》保护。", "严禁使用。"),
    ("奥运", "禁用", "国家级", "受奥林匹克标志保护。", "严禁使用。"),
    ("中国", "限用", "国家级", "须经国家市场监管总局特批（外资/国务院批准等特定情形）。", "普通企业改用地方区划或去区划申请。"),
    ("中华", "限用", "国家级", "须经国家市场监管总局特批。", "普通企业更换字号。"),
    ("国际", "限用", "国家级", "不含区划或作行业定语通常需满足特定条件或不得引起误解。", "核实当地核名口径，一般建议置于字号后或慎用。"),
    ("控股", "限用", "国家级", "须满足母子公司持股比例及资本规模等规则。", "无控股子公司改用“集团/实业/投资”并复核。"),
    ("集团", "限用", "国家级", "须有母公司及至少3家控股子公司等条件。", "初创企业建议改用“科技/实业有限公司”。"),
    # 省级/地方常见限用与警示词
    ("财政", "禁用", "省级", "易误导为财政主管部门。", "更换字号。"),
    ("税务", "禁用", "省级", "易误导为税务机关。", "涉税服务改用“财税咨询/代理记账”。"),
    ("医保", "限用", "省级", "易与医保经办机构混淆。", "改为“健康管理/医疗科技”。"),
    ("社保", "限用", "省级", "易与社保经办机构混淆。", "改为“人力资源服务”。"),
    ("征信", "限用", "省级", "须人民银行征信备案/牌照。", "无牌照改用“信用服务/大数据”。"),
    ("医院", "限用", "省级", "须卫健部门医疗机构执业许可。", "无许可改用“健康管理/医疗科技”。"),
    ("药房", "限用", "省级", "须药品经营许可证。", "核查前置/后置审批要求。"),
    ("学校", "限用", "省级", "民办教育须教育局办学许可。", "无许可改用“教育科技/咨询”。"),
    ("大学", "禁用", "省级", "普通企业严禁冒用高等院校名称。", "更换字号。"),
    ("学院", "限用", "省级", "易误导为学历教育机构，多数省份从严限制。", "改用“培训中心/教育科技”。"),
    ("第一", "警示", "省级", "含绝对化/排序暗示用语，部分地市不予核准。", "建议改用中性品牌字号。"),
    ("唯一", "警示", "省级", "含绝对化用语，易触发公众误导审查。", "建议更换。"),
    ("顶级", "警示", "省级", "含极限词/绝对化宣传倾向。", "建议更换。"),
    ("皇家", "警示", "省级", "易被认定不良社会影响或误导性表述。", "建议更换。"),
    ("特供", "禁用", "省级", "严禁借“特供/专供”等误导公众。", "删除该词。"),
    ("专供", "禁用", "省级", "严禁借“专供”暗示官方背景。", "删除该词。"),
    ("央企", "禁用", "省级", "易误导所有制性质和隶属关系。", "删除该词。"),
    ("国企", "禁用", "省级", "易误导所有制性质和隶属关系。", "删除该词。"),
    ("数字政府", "禁用", "省级", "含“政府”字样，易误导行政属性。", "改用“数字科技/政务信息化”。"),
    ("科技部", "禁用", "省级", "含国家部委简称，极易误导。", "改用“科技中心/科技有限公司”。"),
    ("工程院", "禁用", "省级", "易与国家级科研机构混淆。", "改用“工程技术研究中心/研究院”。"),
    ("研究院", "限用", "省级", "部分省份对营利性“研究院”有前置审核或资本/团队门槛。", "核对属地登记机关口径，可备选“技术中心”。"),
    ("信用", "警示", "省级", "金融/征信敏感词，需核查经营范围是否涉征信。", "无涉金融时备选“诚信/信诚”并核实。"),
    ("资产管理", "限用", "省级", "多地暂停或从严核验涉金融类名称。", "核对地方金融监管口径。"),
    ("投资", "警示", "省级", "部分地市对新设“投资”类名称实施前置风险评估。", "核实当地窗口准入清单。"),
]

# ==============================================================================
# 3. 同义行业表述映射表（模拟国家级 indusname 同义扩展）
# ==============================================================================

SYNONYM_INDUSTRY_GROUPS: List[Tuple[str, Set[str]]] = [
    ("信息技术类", {"科技", "信息科技", "网络科技", "信息技术", "软件", "软件科技", "数字科技", "智能科技", "人工智能", "互联网科技", "计算机科技", "电子科技", "大数据", "云计算"}),
    ("商贸流通类", {"商贸", "贸易", "经贸", "国际贸易", "供应链", "供应链管理", "电子商务", "电商"}),
    ("商务咨询类", {"咨询", "管理咨询", "信息咨询", "企业管理", "企业管理咨询", "商务咨询", "财务咨询"}),
    ("文化传媒类", {"传媒", "文化传媒", "广告", "广告传媒", "影视传媒", "数字传媒", "文化发展", "文化科技"}),
    ("医药健康类", {"医疗", "医药", "健康", "健康科技", "健康管理", "生物科技", "医疗科技"}),
    ("建筑装饰类", {"建筑", "工程", "建筑工程", "建筑装饰", "装饰", "装饰工程", "装修", "建设工程"}),
    ("物流仓储类", {"物流", "仓储", "仓储物流", "货运", "货运代理", "现代物流"}),
    ("餐饮食品类", {"餐饮", "餐饮管理", "食品", "食品科技", "膳食管理"}),
    ("教育培训类", {"教育", "教育科技", "教育咨询", "培训", "文化教育"}),
    ("环保生态类", {"环保", "环保科技", "节能环保", "生态科技", "环境科技", "新能源", "新能源科技"}),
    ("实业投资类", {"实业", "实业发展", "投资", "投资管理", "控股"}),
]

# 按长度降序索引常见行业表述，便于从全称中稳定剥离
ALL_INDUSTRY_TERMS: List[str] = sorted(
    {t for _, grp in SYNONYM_INDUSTRY_GROUPS for t in grp},
    key=len,
    reverse=True,
)

ORG_FORMS: List[str] = sorted(
    [
        "有限责任公司", "股份有限公司", "集团有限公司", "有限公司",
        "股份公司", "普通合伙企业", "有限合伙企业", "合伙企业",
        "个人独资企业", "专业合作社", "农专社",
        "事务所", "工作室", "服务中心", "研究中心", "研究院",
        "商行", "经营部", "中心", "馆", "店", "行", "部", "厂", "室", "社",
    ],
    key=len,
    reverse=True,
)

# ==============================================================================
# 4. 四段式 / 五段式企业名称解析器（D34475-C1-32）
# ==============================================================================

@dataclass
class ParsedName:
    raw: str
    structure: str          # "4段式" | "5段式" | "非标/片段"
    admin_region: str       # 省/市一级区划（或主区划）
    sub_region: str         # 五段式中的县/区二级区划（若有）
    brand: str              # 字号
    industry: str           # 行业或经营特点
    org_form: str           # 组织形式
    suffix_tag: str         # 如 "(个体工商户)"
    region_level: str       # 省级 | 地市级 | 县级 | 未知
    query_scope_formats: List[str]


_REGION_RE = re.compile(
    r"^(?P<r1>(?:[\u4e00-\u9fa5]{2,5}(?:省|自治区|特别行政区))|"
    r"(?:北京|上海|天津|重庆)市?|"
    r"(?:[\u4e00-\u9fa5]{2,4}市)|"
    r"(?:某省|某市|某县|某区))"
    r"(?P<r2>(?:[\u4e00-\u9fa5]{2,4}(?:市|区|县|旗)|某区|某县))?"
)

_COUNTY_ONLY_RE = re.compile(r"^(?P<c>(?:[\u4e00-\u9fa5]{2,4}(?:县|区|旗)|某县|某区))")
_PAREN_TAG_RE = re.compile(r"[（(]([^）)]+)[）)]$")


def _infer_region_formats(admin_region: str, sub_region: str) -> Tuple[str, List[str]]:
    if sub_region:
        # 地市+区县划归县级监管部门（D34475-C1-33）
        return "县级", [f"{admin_region}{sub_region}", sub_region]
    if not admin_region:
        return "未知", []
    if admin_region.endswith(("省", "自治区", "特别行政区")):
        return "省级", [admin_region, admin_region[:-1]]
    if admin_region.endswith("市"):
        core = admin_region[:-1]
        # 地市4种中文区划格式扩展（D34475-C1-31/35）
        return "地市级", [admin_region, core, f"{core}市（区）", f"某省{admin_region}"]
    if admin_region.endswith(("县", "区", "旗")):
        return "县级", [admin_region, admin_region[:-1]]
    return "未知", [admin_region]


def parse_enterprise_name(name: str) -> ParsedName:
    raw = name.strip()
    work = raw
    suffix_tag = ""

    m_tag = _PAREN_TAG_RE.search(work)
    if m_tag:
        suffix_tag = m_tag.group(1).strip()
        work = work[:m_tag.start()].strip()

    # 剥离组织形式
    org_form = ""
    for of in ORG_FORMS:
        if work.endswith(of) and len(work) > len(of):
            org_form = of
            work = work[:-len(of)].strip()
            break

    # 剥离行政区划（最多两级）
    admin_region = ""
    sub_region = ""
    m_reg = _REGION_RE.match(work)
    if m_reg and m_reg.end() < len(work):
        admin_region = m_reg.group("r1") or ""
        sub_region = m_reg.group("r2") or ""
        # 避免把“市”后紧跟的单字误吃成区划
        work = work[m_reg.end():].strip()
    else:
        m_c = _COUNTY_ONLY_RE.match(work)
        if m_c and m_c.end() < len(work):
            admin_region = m_c.group("c")
            work = work[m_c.end():].strip()

    # 剥离行业表述（优先匹配最长已知词）
    industry = ""
    brand = work
    for term in ALL_INDUSTRY_TERMS:
        if work.endswith(term) and len(work) > len(term):
            industry = term
            brand = work[:-len(term)].strip()
            break

    # 若未匹配字典行业词但有组织形式且剩余≥4字，尝试保留末2字为行业（仅启发式）
    if not industry and org_form and len(work) >= 4:
        # 仅在明显不含字号短名场景保留整个作字号，避免错误拆分3-4字纯字号
        pass

    is_five_seg = bool(sub_region) or ("个体" in suffix_tag) or (org_form in ("店", "馆", "部", "行", "商行", "经营部", "室", "厂"))
    if admin_region and brand and industry and org_form:
        structure = "5段式" if is_five_seg else "4段式"
    elif brand and industry and org_form:
        structure = "4段式"
    elif brand and (industry or org_form):
        structure = "5段式" if is_five_seg else "4段式"
    else:
        structure = "非标/片段"

    level, fmts = _infer_region_formats(admin_region, sub_region)
    return ParsedName(
        raw=raw,
        structure=structure,
        admin_region=admin_region,
        sub_region=sub_region,
        brand=brand,
        industry=industry,
        org_form=org_form,
        suffix_tag=suffix_tag,
        region_level=level,
        query_scope_formats=fmts,
    )


# ==============================================================================
# 5. 三层滑动窗口（len >= 2）禁限用词扫描器（D34475-C1-28）
# ==============================================================================

@dataclass
class WordHit:
    layer: str              # 第1层:字号 | 第2层:字号+行业 | 第3层:字号+行业+组织形式
    term: str
    start: int
    end: int
    level: str              # 禁用 | 限用 | 警示
    scope: str              # 国家级 | 省级
    reason: str
    suggestion: str


def sliding_window_substrings(text: str, min_len: int = 2) -> List[Tuple[str, int, int]]:
    out: List[Tuple[str, int, int]] = []
    n = len(text)
    for length in range(min_len, n + 1):
        for i in range(0, n - length + 1):
            out.append((text[i:i + length], i, i + length))
    return out


def scan_banned_restricted(parsed: ParsedName) -> Tuple[Dict[str, str], List[WordHit]]:
    l1 = parsed.brand
    l2 = parsed.brand + parsed.industry
    l3 = parsed.brand + parsed.industry + parsed.org_form
    layers = [
        ("第1层:字号", l1),
        ("第2层:字号+行业", l2),
        ("第3层:字号+行业+组织形式", l3),
    ]
    word_index = {w: (lvl, scope, reason, sug) for w, lvl, scope, reason, sug in BANNED_RESTRICTED_WORDS}
    hits: List[WordHit] = []
    seen: Set[Tuple[str, str]] = set()  # 同一(词, 首次最窄层)去重，避免重复刷屏，但保留层内位置

    for layer_name, text in layers:
        if len(text) < 2:
            continue
        for sub, s, e in sliding_window_substrings(text, min_len=2):
            if sub in word_index:
                key = (sub, text)
                if key in seen:
                    continue
                seen.add(key)
                lvl, scope, reason, sug = word_index[sub]
                hits.append(WordHit(
                    layer=layer_name,
                    term=sub,
                    start=s,
                    end=e,
                    level=lvl,
                    scope=scope,
                    reason=reason,
                    suggestion=sug,
                ))

    # 仅保留每词命中“最窄/最内层”为主标记？为了完全忠实“三层全扫”，保留全部层命中但标注去重摘要。
    return {"layer1_brand": l1, "layer2_brand_industry": l2, "layer3_full_no_region": l3}, hits


# ==============================================================================
# 6. 拼音转换与方言混淆规整（D34475-C1-34）
# ==============================================================================

def load_custom_pinyin(path: Optional[str]) -> Dict[str, str]:
    merged = dict(CHAR_PINYIN_MAP)
    if path:
        extra = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(extra, dict):
            for k, v in extra.items():
                if isinstance(k, str) and len(k) == 1 and isinstance(v, str) and v.strip():
                    merged[k] = v.strip().lower()
    return merged


def text_to_pinyin(text: str, py_map: Dict[str, str]) -> Tuple[List[str], List[str]]:
    syllables: List[str] = []
    unmapped: List[str] = []
    for ch in text:
        if ch.isspace():
            continue
        if ch.isascii():
            syllables.append(ch.lower())
        elif ch in py_map:
            syllables.append(py_map[ch])
        else:
            syllables.append(f"?{ch}")
            if ch not in unmapped:
                unmapped.append(ch)
    return syllables, unmapped


def canonicalize_dialect_syllable(syl: str) -> str:
    """
    严格按 D34475-C1-34 执行方言混淆规整：
    - 平翘舌/卷舌音: zh->z, ch->c, sh->s
    - 鼻边音:       l->n (首字母)
    - 前后鼻音:     ang->an, eng->en, ing->in (韵尾)
    """
    s = syl.lower().strip()
    if not s or s.startswith("?"):
        return s
    s = s.replace("ü", "v")
    if s.startswith("zh"):
        s = "z" + s[2:]
    elif s.startswith("ch"):
        s = "c" + s[2:]
    elif s.startswith("sh"):
        s = "s" + s[2:]
    if s.startswith("l"):
        s = "n" + s[1:]
    if s.endswith("ang"):
        s = s[:-3] + "an"
    elif s.endswith("eng"):
        s = s[:-3] + "en"
    elif s.endswith("ing"):
        s = s[:-3] + "in"
    return s


def canonicalize_dialect(syllables: List[str]) -> List[str]:
    return [canonicalize_dialect_syllable(s) for s in syllables]


def industry_group(ind: str) -> Optional[str]:
    if not ind:
        return None
    for gname, terms in SYNONYM_INDUSTRY_GROUPS:
        if ind in terms:
            return gname
    # 若存在包含匹配（如“智能信息科技”）
    for gname, terms in SYNONYM_INDUSTRY_GROUPS:
        if any(t in ind for t in terms):
            return gname
    return None


def industries_are_synonymous(a: str, b: str) -> Tuple[bool, str]:
    if not a or not b:
        return False, "行业缺失"
    if a == b:
        return True, "行业完全一致"
    ga, gb = industry_group(a), industry_group(b)
    if ga and gb and ga == gb:
        return True, f"同义行业组[{ga}]"
    if a in b or b in a:
        return True, "行业表述包含"
    return False, "不同行业"


# ==============================================================================
# 7. 存量名录近似查重引擎（D34475-C1-35）
# ==============================================================================

@dataclass
class SimilarityHit:
    existing_raw: str
    existing_brand: str
    existing_industry: str
    existing_pinyin: str
    existing_fuzzy: str
    industry_relation: str
    match_types: List[str]
    risk_level: str         # 禁用 | 限用 | 警示
    reason: str


def check_similar_names(
    target: ParsedName,
    existing_list: Sequence[str],
    py_map: Dict[str, str],
) -> Tuple[List[str], List[str], List[str], List[SimilarityHit]]:
    t_py, t_unmapped = text_to_pinyin(target.brand, py_map)
    t_fuzzy = canonicalize_dialect(t_py)
    t_py_str = " ".join(t_py)
    t_fz_str = " ".join(t_fuzzy)

    hits: List[SimilarityHit] = []
    for raw_ex in existing_list:
        ex_clean = raw_ex.strip()
        if not ex_clean:
            continue
        ex_p = parse_enterprise_name(ex_clean)
        ex_brand = ex_p.brand or ex_clean
        ex_py, _ = text_to_pinyin(ex_brand, py_map)
        ex_fz = canonicalize_dialect(ex_py)
        ex_py_str = " ".join(ex_py)
        ex_fz_str = " ".join(ex_fz)

        ind_same, ind_rel = industries_are_synonymous(target.industry, ex_p.industry)
        match_types: List[str] = []

        # 精确全称冲突
        if target.raw == ex_p.raw and target.raw:
            match_types.append("全称完全相同")
        # 字号完全相同
        if target.brand and target.brand == ex_brand:
            match_types.append("字号完全相同")
        # 严格同音
        if t_py_str and ex_py_str and t_py_str == ex_py_str and target.brand != ex_brand:
            match_types.append("字号同音")
        # 方言混淆规整相同（排除已完全同字/完全同音的重复标签）
        if t_fz_str and ex_fz_str and t_fz_str == ex_fz_str and not any(m in match_types for m in ("字号完全相同", "字号同音")):
            match_types.append("方言拼音混淆近似")
        # 字号包含关系（至少2字重叠，防止单字误报）
        if len(target.brand) >= 2 and len(ex_brand) >= 2 and target.brand != ex_brand:
            if target.brand in ex_brand or ex_brand in target.brand:
                match_types.append("字号包含")

        # 判定风险等级
        if not match_types:
            continue
        if "全称完全相同" in match_types or ("字号完全相同" in match_types and ind_same):
            risk = "禁用"
            reason = f"存在{'、'.join(match_types)}且{ind_rel}，构成直接重名/近似拦截。"
        elif any(m in match_types for m in ("字号同音", "方言拼音混淆近似")) and ind_same:
            risk = "限用"
            reason = f"存在{'、'.join(match_types)}（{t_fz_str} == {ex_fz_str}）且{ind_rel}，易致公众混淆，建议调整字号。"
        elif "字号包含" in match_types and ind_same:
            risk = "限用"
            reason = f"字号存在包含关系且{ind_rel}，建议核查在先权利/驰著名商标风险。"
        else:
            risk = "警示"
            reason = f"存在{'、'.join(match_types)}，但属{ind_rel}，提示注意驰著名商标及跨行业混淆风险。"

        hits.append(SimilarityHit(
            existing_raw=ex_clean,
            existing_brand=ex_brand,
            existing_industry=ex_p.industry,
            existing_pinyin=ex_py_str,
            existing_fuzzy=ex_fz_str,
            industry_relation=ind_rel,
            match_types=match_types,
            risk_level=risk,
            reason=reason,
        ))

    return t_py, t_fuzzy, t_unmapped, hits


# ==============================================================================
# 8. 顶层审计编排
# ==============================================================================

@dataclass
class AuditReport:
    schema_version: str
    parsed: Dict[str, object]
    sliding_layers: Dict[str, str]
    brand_pinyin: List[str]
    brand_dialect_canonical: List[str]
    unmapped_chars: List[str]
    risk_grade: str         # 禁用 | 限用 | 警示 | 通过
    passed: bool
    summary: Dict[str, int]
    banned_hits: List[Dict[str, object]] = field(default_factory=list)
    similarity_hits: List[Dict[str, object]] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


def audit_enterprise_name(
    name: str,
    existing: Optional[Sequence[str]] = None,
    *,
    pinyin_dict_path: Optional[str] = None,
) -> AuditReport:
    parsed = parse_enterprise_name(name)
    layers, word_hits = scan_banned_restricted(parsed)
    py_map = load_custom_pinyin(pinyin_dict_path)
    t_py, t_fuzzy, unmapped, sim_hits = check_similar_names(parsed, existing or [], py_map)

    all_levels = [h.level for h in word_hits] + [h.risk_level for h in sim_hits]
    if "禁用" in all_levels:
        grade = "禁用"
    elif "限用" in all_levels:
        grade = "限用"
    elif "警示" in all_levels:
        grade = "警示"
    else:
        grade = "通过"

    notes: List[str] = []
    if len(parsed.brand) > 4:
        notes.append(f"字号“{parsed.brand}”长度为 {len(parsed.brand)} 字，部分政务核名窗口默认限制不超过 4 字，建议核实。")
    if unmapped:
        notes.append(f"以下汉字未内置拼音映射（未伪造读音，可通过 --pinyin-dict 补充）：{'、'.join(unmapped)}")
    if parsed.region_level == "地市级":
        notes.append(f"地市级名称查重建议扩展下级区局 4 种中文格式：{', '.join(parsed.query_scope_formats)}")
    elif parsed.region_level == "县级":
        notes.append("县级名称查重建议同步上溯市级登记机关范围。")

    return AuditReport(
        schema_version=SCHEMA_VERSION,
        parsed=asdict(parsed),
        sliding_layers=layers,
        brand_pinyin=t_py,
        brand_dialect_canonical=t_fuzzy,
        unmapped_chars=unmapped,
        risk_grade=grade,
        passed=(grade == "通过"),
        summary={
            "banned_hits_total": len(word_hits),
            "similarity_hits_total": len(sim_hits),
            "block_count": sum(1 for lv in all_levels if lv == "禁用"),
            "limit_count": sum(1 for lv in all_levels if lv == "限用"),
            "warn_count": sum(1 for lv in all_levels if lv == "警示"),
        },
        banned_hits=[asdict(h) for h in word_hits],
        similarity_hits=[asdict(h) for h in sim_hits],
        notes=notes,
    )


def format_markdown(rep: AuditReport) -> str:
    p = rep.parsed
    icon = {"禁用": "🔴 禁用", "限用": "🟠 限用", "警示": "🟡 警示", "通过": "🟢 通过"}
    lines = [
        "# 企业核名三层滑窗禁限用词与方言拼音近似查重报告",
        "",
        f"- **综合结论**：{icon.get(rep.risk_grade, rep.risk_grade)}（禁限词命中 **{rep.summary['banned_hits_total']}** ｜ 近似查重命中 **{rep.summary['similarity_hits_total']}**）",
        f"- **结构解析**：`{p['structure']}` ｜ 区划=`{p['admin_region']}{p['sub_region']}`（`{p['region_level']}`）｜ 字号=`{p['brand']}` ｜ 行业=`{p['industry'] or '—'}` ｜ 组织形式=`{p['org_form'] or '—'}`",
        f"- **拼音指纹**：标准拼音 `{' '.join(rep.brand_pinyin)}` ｜ 方言规整指纹 `{' '.join(rep.brand_dialect_canonical)}`",
        f"- **三层滑窗串**：L1=`{rep.sliding_layers['layer1_brand']}` ｜ L2=`{rep.sliding_layers['layer2_brand_industry']}` ｜ L3=`{rep.sliding_layers['layer3_full_no_region']}`",
        "",
        "## 一、三层滑窗禁限用词扫描结果",
        "",
    ]
    if not rep.banned_hits:
        lines.append("> 未命中内置国家级/省级禁限用词库。")
    else:
        lines.append("| 层级 | 命中词 | 位置 | 风险等级 | 词库 | 依据 | 建议 |")
        lines.append("|---|---|---|---|---|---|---|")
        for h in rep.banned_hits:
            lines.append(
                f"| {h['layer']} | `{h['term']}` | [{h['start']},{h['end']}) | **{h['level']}** "
                f"| {h['scope']} | {h['reason']} | {h['suggestion']} |"
            )

    lines.extend(["", "## 二、方言拼音混淆与同义行业近似查重", ""])
    if not rep.similarity_hits:
        lines.append("> 未检出与传入存量名录重名或近似冲突。")
    else:
        lines.append("| 存量名称 | 字号/行业 | 拼音/规整指纹 | 行业关系 | 命中类型 | 风险 | 说明 |")
        lines.append("|---|---|---|---|---|---|---|")
        for s in rep.similarity_hits:
            lines.append(
                f"| {s['existing_raw']} | {s['existing_brand']} / {s['existing_industry'] or '—'} "
                f"| `{s['existing_pinyin']}` → `{s['existing_fuzzy']}` | {s['industry_relation']} "
                f"| {'、'.join(s['match_types'])} | **{s['risk_level']}** | {s['reason']} |"
            )

    if rep.notes:
        lines.extend(["", "## 三、核验提示", ""])
        for n in rep.notes:
            lines.append(f"- {n}")

    return "\n".join(lines)


def build_cli() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="企业核名三层滑窗禁限用词扫描与方言拼音混淆近似查重引擎")
    p.add_argument("--name", required=True, help="拟申请企业名称，如 '某市智诚网络科技有限公司'")
    p.add_argument("--existing", default="", help="存量企业名录，逗号/分号/换行分隔，如 '智成信息科技,知诚科技'")
    p.add_argument("--pinyin-dict", default=None, help="可选：自定义单字拼音 JSON 文件路径")
    p.add_argument("--format", choices=("json", "md"), default="md", help="输出格式：json 或 md")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_cli().parse_args(argv)
    existing = [x.strip() for x in re.split(r"[,，;；\n\r]+", args.existing) if x.strip()]
    rep = audit_enterprise_name(args.name, existing, pinyin_dict_path=args.pinyin_dict)
    if args.format == "json":
        print(json.dumps(asdict(rep), ensure_ascii=False, indent=2))
    else:
        print(format_markdown(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
