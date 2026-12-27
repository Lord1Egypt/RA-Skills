#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gen_query_benchmark.py — S0 Query 基准集生成器（mod-v1.0.0）

生成可人工校正的种子集（source=seed）：
  4 类型 × 中/英 × 短词/长尾，默认 300 条，输出 JSONL。
字段：{id, query, type, lang, length, source, note}

用法：
  python scripts/gen_query_benchmark.py --n 300 --out references/query-benchmark-v1.jsonl
"""
import argparse
import json
from pathlib import Path

SUBJECTS = {
    'finance': {
        'zh': ['美股财报', 'A股半导体公司', '新能源车企', '银行净息差', '白酒行业',
               '光伏组件', '储能企业', '医药集采', '房地产销售', '券商佣金',
               '港股互联网公司', '消费电子供应链', '锂矿价格', '保险保费', '城投债'],
        'en': ['US tech earnings', 'semiconductor valuation', 'EV maker margin',
               'bank net interest margin', 'china property sales', 'solar module price',
               'biotech funding', 'retail sales', 'hedge fund returns', 'IPO pipeline'],
    },
    'tech': {
        'zh': ['大模型推理成本', 'AI芯片算力', '开源智能体框架', '自动驾驶激光雷达',
               '云计算数据中心', '国产GPU生态', '机器人具身智能', '半导体先进制程',
               '向量数据库', '多模态模型', '边缘计算', 'AI编程助手', '算力租赁',
               '模型蒸馏', '推理加速'],
        'en': ['LLM inference cost', 'AI chip benchmark', 'open source agent framework',
               'autonomous driving lidar', 'cloud data center power', 'GPU ecosystem',
               'embodied AI robot', 'advanced semiconductor node', 'vector database',
               'multimodal model evaluation'],
    },
    'sentiment': {
        'zh': ['品牌舆情', '产品争议', '监管处罚', '用户口碑', '公关危机',
               '数据泄露事件', '食品安全投诉', '售后纠纷', '股价异动评论',
               '裁员传闻', '供应链断供', '广告争议', '直播带货翻车',
               '企业社会责任', '召回事件'],
        'en': ['brand reputation crisis', 'product recall backlash', 'regulatory penalty',
               'customer complaints', 'data breach response', 'layoff rumors',
               'supply chain disruption', 'advertising controversy', 'lawsuit coverage',
               'public sentiment analysis'],
    },
    'general': {
        'zh': ['个税专项扣除', '公积金提取', '医保报销比例', '落户政策', '学区划分',
               '新能源补贴', '房贷利率', '护照办理', '驾照换证', '社保转移',
               '签证材料', '养老金计算', '失业保险', '公租房申请', '灵活就业参保'],
        'en': ['visa application requirements', 'tax deduction rules', 'health insurance coverage',
               'remote work policy', 'public school district', 'electric vehicle subsidy',
               'mortgage rate comparison', 'passport renewal', 'social security benefits',
               'rental housing application'],
    },
}

INTENTS = {
    'finance': ['最新财报 营收 利润', '估值 PE 对比', '股价 走势 分析',
                '融资 并购 进展', '分红 回购 计划', '市场份额 排名'],
    'tech': ['技术原理 对比', '性能 基准 测试', '落地 案例 2026', '成本 下降 趋势',
             '开源 项目 推荐', '架构 设计 取舍'],
    'sentiment': ['事件 时间线 梳理', '各方 回应 汇总', '媒体报道 倾向',
                  '用户 评价 统计', '监管 表态 追踪', '后续 处理 结果'],
    'general': ['办理 流程 材料', '最新 政策 2026', '常见 问题 解答',
                '条件 门槛 要求', '线上 办理 入口', '注意事项 清单'],
}

EN_INTENTS = {
    'finance': ['latest earnings revenue profit', 'valuation PE comparison',
                'stock price trend analysis', 'funding M&A progress',
                'dividend buyback plan', 'market share ranking'],
    'tech': ['technical comparison', 'benchmark performance 2026',
             'production case study', 'cost reduction trend',
             'open source recommendation', 'architecture tradeoffs'],
    'sentiment': ['event timeline', 'official response summary',
                  'media coverage tone', 'user review statistics',
                  'regulatory statement', 'follow up outcome'],
    'general': ['application process documents', 'latest policy 2026',
                'common questions answers', 'eligibility requirements',
                'online application portal', 'checklist notes'],
}

QUALIFIERS_ZH = ['2026年', '最新', '一线城市', '中小企业', '对比去年', '行业报告']
QUALIFIERS_EN = ['2026', 'latest', 'enterprise', 'compared to last year', 'industry report']


def build(n=300):
    per_type = max(1, n // 4)
    out, seen = [], set()
    counts = {t: {'zh': 0, 'en': 0, 'mixed': 0}
              for t in ('finance', 'tech', 'sentiment', 'general')}

    def add(q, typ, lang, length):
        q = ' '.join(str(q).split())
        if not q or q in seen:
            return False
        seen.add(q)
        out.append({'id': f'q{len(out) + 1:04d}', 'query': q, 'type': typ,
                    'lang': lang, 'length': length, 'source': 'seed',
                    'note': '合成种子，需目标机人工校正'})
        counts[typ][lang] += 1
        return True

    for typ in ('finance', 'tech', 'sentiment', 'general'):
        zh_target = int(per_type * 0.6)
        en_target = int(per_type * 0.9)
        # 中文短词（约 12%）
        for s in SUBJECTS[typ]['zh']:
            if counts[typ]['zh'] >= max(1, int(zh_target * 0.12)):
                break
            add(s, typ, 'zh', 'short')
        # 中文长尾：subject × intent × qualifier 笛卡尔积
        done = False
        for ql in QUALIFIERS_ZH:
            for it in INTENTS[typ]:
                for s in SUBJECTS[typ]['zh']:
                    if counts[typ]['zh'] >= zh_target:
                        done = True
                        break
                    add(f'{s} {it} {ql}', typ, 'zh', 'longtail')
                if done:
                    break
            if done:
                break
        # 英文短词（约 15%）
        for s in SUBJECTS[typ]['en']:
            if counts[typ]['en'] >= max(1, int(en_target * 0.15)):
                break
            add(s, typ, 'en', 'short')
        # 英文长尾
        done = False
        for ql in QUALIFIERS_EN:
            for it in EN_INTENTS[typ]:
                for s in SUBJECTS[typ]['en']:
                    if counts[typ]['zh'] + counts[typ]['en'] >= en_target:
                        done = True
                        break
                    add(f'{s} {it} {ql}', typ, 'en', 'longtail')
                if done:
                    break
            if done:
                break
        # 中英混合补足
        i, guard = 0, 0
        while (counts[typ]['zh'] + counts[typ]['en'] + counts[typ]['mixed'] < per_type
               and guard < 5000):
            s = SUBJECTS[typ]['zh'][i % len(SUBJECTS[typ]['zh'])]
            it = EN_INTENTS[typ][i % len(EN_INTENTS[typ])]
            add(f'{s} {it} mixed analysis', typ, 'mixed', 'longtail')
            i += 1
            guard += 1
    return out[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=300)
    ap.add_argument('--out', default='references/query-benchmark-v1.jsonl')
    a = ap.parse_args()
    rows = build(a.n)
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    stats = {}
    for r in rows:
        stats[(r['type'], r['lang'], r['length'])] = stats.get((r['type'], r['lang'], r['length']), 0) + 1
    print(f'[OK] {len(rows)} 条 → {p}')
    print(json.dumps({'total': len(rows),
                      'by_type': {t: sum(1 for r in rows if r['type'] == t)
                                  for t in ('finance', 'tech', 'sentiment', 'general')},
                      'by_lang': {l: sum(1 for r in rows if r['lang'] == l)
                                  for l in ('zh', 'en', 'mixed')}},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
