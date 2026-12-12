#!/usr/bin/env python3
"""一次性生成器：按索引生成各城市 YAML 文件（纯标准库，无 PyYAML 依赖）。
仅开发期使用，不属于 skill 运行时依赖。"""
import os

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tax_data")

LEGACY = [
    ("beijing",   "北京",   "北京",   6821, 35283, 2420, 0.12),
    ("shanghai",  "上海",   "上海",   7310, 36549, 2590, 0.07),
    ("guangzhou", "广州",   "广东",   5284, 26421, 2300, 0.05),
    ("shenzhen",  "深圳",   "广东",   5284, 26421, 2300, 0.05),
    ("hangzhou",  "杭州",   "浙江",   4812, 24060, 2280, 0.12),
    ("chengdu",   "成都",   "四川",   4246, 21228, 2100, 0.06),
    ("nanjing",   "南京",   "江苏",   4494, 24042, 2480, 0.08),
    ("wuhan",     "武汉",   "湖北",   4077, 23826, 2010, 0.08),
    ("xian",      "西安",   "陕西",   4559, 22795, 2160, 0.05),
    ("chongqing", "重庆",   "重庆",   4118, 20587, 2100, 0.07),
    ("tianjin",   "天津",   "天津",   4751, 23757, 2180, 0.11),
    ("suzhou",    "苏州",   "江苏",   4494, 24042, 2480, 0.08),
    ("zhengzhou", "郑州",   "河南",   3836, 19180, 1900, 0.08),
    ("changsha",  "长沙",   "湖南",   3726, 18600, 1900, 0.08),
]

NEW_CITIES = [
    # code, name, province, lower, upper, hf_lower, hf_rate, fallback_from, source
    ("hefei",    "合肥",   "安徽",   4218, 21060, 2010, 0.08, None,    "安徽省2025年度社保基数公告"),
    ("fuyang",   "阜阳",   "安徽",   4218, 21060, 2010, 0.08, "hefei", "同省参考（安徽省2025年度社保基数公告）"),
    ("nanchang", "南昌",   "江西",   3835, 19179, 1900, 0.08, None,    "江西省2025年度社保基数公告"),
    ("kunming",  "昆明",   "云南",   4070, 20352, 1980, 0.06, None,    "云南省2025年度社保基数公告"),
    ("harbin",   "哈尔滨", "黑龙江", 3659, 18296, 1800, 0.05, None,    "黑龙江省2025年度社保基数公告"),
]


def emit(code, name, prov, low, up, hf_low, hf_rate, fb=None, src=""):
    lines = []
    lines.append(f'# {name}社保公积金配置包')
    lines.append(f'# 数据来源：{src}')
    lines.append('')
    lines.append('code: "%s"' % code)
    lines.append('name: "%s"' % name)
    lines.append('province: "%s"' % prov)
    lines.append('province_name: "%s"' % prov)
    if fb:
        lines.append('fallback_from: "%s"' % fb)
        lines.append('coverage_note: "本地未单独公布基数，采用同省（%s）参考值，实际以当地社保局公布为准"' % prov)
    lines.append('source: "%s"' % (src or f'{prov}2025年度社保基数公告'))
    lines.append('updated: "2026-01-01"')
    lines.append('')
    lines.append('# 社保缴费基数上下限（元/月）')
    lines.append('bases:')
    for key in ("pension", "medical", "unemployed", "injury", "maternity"):
        lines.append('  %s: { lower: %d, upper: %d }' % (key, low, up))
    lines.append('  housing_fund: { lower: %d, upper: %d }' % (hf_low, up))
    lines.append('')
    lines.append('# 缴费比例（个人 / 单位；未列项走 index.yaml 的 default_rates）')
    lines.append('rates:')
    lines.append('  personal: { housing_fund: %.2f }' % hf_rate)
    lines.append('  company:  { housing_fund: %.2f }' % hf_rate)
    return "\n".join(lines) + "\n"


def main():
    d = os.path.join(BASE, "cities")
    os.makedirs(d, exist_ok=True)
    n = 0
    for code, name, prov, low, up, hf_low, hf_rate in LEGACY:
        with open(os.path.join(d, code + ".yaml"), "w", encoding="utf-8") as f:
            f.write(emit(code, name, prov, low, up, hf_low, hf_rate))
        n += 1
    for code, name, prov, low, up, hf_low, hf_rate, fb, src in NEW_CITIES:
        with open(os.path.join(d, code + ".yaml"), "w", encoding="utf-8") as f:
            f.write(emit(code, name, prov, low, up, hf_low, hf_rate, fb, src))
        n += 1
    print("generated %d city files -> %s" % (n, d))


if __name__ == "__main__":
    main()
