#!/usr/bin/env python3
"""专项施工计划生成器。

依据：
    某施工企业《项目计划工作指引（试行）》2.1.2「三级 20 项专项计划」
    公司《施工管理手册》施工管理手册 2024 版 3.2 项目管理策划 / 3.3 项目实施计划
    公司表单：F30104 技术方案清单及编制计划、F30120/21 工程收尾实施计划表、
              F30123 物资设备月计划、EQ-F30204 工艺试验及现场检（试）验计划

本模块只生成"框架 + 日期 + 责任岗位"——数量、金额、产值一律留空标【待填】，
不替商务、物资、试验人员编数字。日期全部由主进度计划的 CPM 结果倒推，不另设一套。

用法：
    python3 special_plans.py 项目配置.json -o 专项计划 -d 交付目录
    python3 special_plans.py 项目配置.json -o 专项计划 --asof 2026-12-20
    python3 special_plans.py 项目配置.json -o 专项计划 --only 试验,方案
"""

import argparse
import json
import os
from datetime import date, timedelta

import plan_engine as pe

TBD = "【待填】"
TODAY = date.today()
LEFT_COLS = {"手续名称", "前置条件（资料）", "策划项目", "主要内容", "方案名称",
             "名称", "检（试）验项目", "代表批量/检测次数", "物资名称", "规格型号",
             "本月形象进度", "收尾项目", "销项名称", "未完原因", "备注"}


def _due_note(due):
    """计划日已过的，提醒核实——不写"已完成"，因为没依据。"""
    return "计划日已过，核实是否已完成" if (due and due < TODAY) else ""


# ---------------------------------------------------------------- 日期锚点
TID_COL = "关联任务编号"
ORPHAN = []


def _keys(t):
    """一条任务的三个可匹配形态：全编号、去掉楼层后缀、去掉楼栋序号。"""
    tid = t.get("id", "")
    base = tid.split("@F")[0]
    root = base.rsplit("_", 1)[0] if "_" in base else base
    return tid, base, root


def _loc(tasks, *keys):
    """按任务编号或名称关键词找工作，返回 (start, end, tid)。

    三级优先：精确编号 → 去掉楼栋序号的根编号（E04 命中 E04_1/E04_2）→ 名称包含。
    返回 None 表示没挂上——这种情况必须报出来，不能静默给个日期糊过去。
    """
    for level in ("exact", "root", "name"):
        for k in keys:
            if not k:
                continue
            for t in tasks:
                tid, base, root = _keys(t)
                if level == "exact":
                    ok = tid == k or base == k
                elif level == "root":
                    ok = root == k
                else:
                    ok = k in t.get("name", "")
                if ok:
                    return t.get("s"), t.get("e"), tid
    return None


def _find(tasks, *keys):
    """兼容旧调用：只要日期。"""
    r = _loc(tasks, *keys)
    return (r[0], r[1]) if r else None


def _tag(plan_name, row, tid, why):
    """把挂接结果写进行里；挂不上就登记为孤儿。"""
    row[TID_COL] = tid or "未挂接"
    if not tid:
        ORPHAN.append((plan_name, row, why))
        row["备注"] = (row.get("备注", "") + "；未挂接主计划，需人工确认对应工序").lstrip("；")
    return row


def _last_end(tasks, *keys):
    """取一组任务里最晚的完成日——用于"分部收尾"这类派生日期。"""
    ends = []
    for t in tasks:
        tid, base, root = _keys(t)
        if any(k and (tid == k or base == k or root == k or k in t.get("name", ""))
               for k in keys):
            if t.get("e"):
                ends.append((t["e"], tid))
    if not ends:
        return None, None
    e, tid = max(ends)
    return e, tid



def _shift(d, days):
    return None if d is None else d + timedelta(days=int(days))


def attach_dates(tasks, cal):
    """给任务补上 s/e 日期字段。所有 plan_* 都靠 s/e 取锚点，
    调用方（本模块 main、link_check、任何外部脚本）都必须先调一次——
    漏了这步，所有锚点会静默变成 None，专项计划就整片"未挂接"。"""
    for t in tasks:
        if not t.get("s"):
            t["s"] = cal.date(t["es"])
            t["e"] = cal.date(max(t["ef"] - 1e-9, t["es"]))
    return tasks


# ---------------------------------------------------------------- 一、前期报批报建
def plan_permit(cfg, cal, tasks, asof):
    """报批报建计划（局 20 项专项计划第 1 项）。

    时限按《建筑工程施工许可管理办法》及地方审批惯例填写；
    每个项目实际办结时间不同，计划完成日按"开工前 N 天"倒排，开工后按实际调整。
    """
    start = cal.date(0)
    anchor = _loc(tasks, "S02", "施工许可及前期手续", "施工许可")
    tid = anchor[2] if anchor else None
    items = [
        ("项目立项（备案）", "发改委/行政审批局", "项目建议书、投资计划", 120, "建设单位"),
        ("建设用地规划许可证", "自然资源和规划局", "土地出让合同、用地红线图", 110, "建设单位"),
        ("不动产权证（土地）", "不动产登记中心", "出让金缴纳凭证、契税", 100, "建设单位"),
        ("建设工程规划许可证", "自然资源和规划局", "方案批复、施工图、日照分析", 90, "建设单位"),
        ("施工图设计文件审查", "施工图审查机构", "全套施工图、计算书、地勘报告", 60, "设计/总工"),
        ("消防设计审查", "住建局消防审验科", "消防设计文件、规划许可", 55, "设计/机电"),
        ("人防工程建设审批", "人防办", "人防设计文件、规划许可", 55, "设计"),
        ("质量安全监督登记", "质安监督站", "施工合同、监理合同、五方责任主体", 30, "项目经理"),
        ("建筑工程施工许可证", "行政审批局", "用地、规划、图审、中标通知书、资金证明", 20, "项目经理"),
        ("临水临电报装", "水务/供电公司", "用电负荷、平面布置图", 25, "机电经理"),
        ("占道及渣土运输许可", "城管局", "占道方案、渣土处置计划", 15, "生产经理"),
        ("排水许可（施工期）", "水务局", "排水方案、沉淀池设计", 15, "生产经理"),
    ]
    rows = []
    for i, (name, org, pre, days_before, resp) in enumerate(items, 1):
        due = _shift(start, -days_before)
        row = {
            "序号": i, "手续名称": name, "审批/办理部门": org,
            "前置条件（资料）": pre,
            "计划完成": due.strftime("%Y-%m-%d") if due else TBD,
            "责任岗位": resp, "实际完成": "",
            "备注": _due_note(due),
        }
        rows.append(_tag("前期报批报建计划", row, tid, "整表挂施工许可工序"))
    return rows


# ---------------------------------------------------------------- 二、项目策划
def plan_setup(cfg, cal, tasks, asof):
    """项目策划（前期策划）编制计划，依据手册 3.2 与 3.3 的时限要求。

    手册时限：策划审批后 1 天出任务分工、3 天内完成编制、1 天审核、1 天汇总、1 天审批、
    审批后 2 天内交底。这里以进场日为基准排出可执行日期。
    """
    start = cal.date(0)
    anchor = _loc(tasks, "S01", "场地移交")
    tid = anchor[2] if anchor else None
    items = [
        ("项目概况及管理目标", "工程概况、合同目标、创优目标", "项目经理", 3),
        ("施工部署与总平面策划", "分区流水、垂直运输、临建布置、总平转换", "项目总工", 5),
        ("施工方案与工艺策划", "主要分部施工方案清单、四新技术", "项目总工", 5),
        ("资源配置策划", "劳动力曲线、主材需用、机械配置", "生产经理/物资", 6),
        ("进度计划策划", "总控计划、里程碑、穿插模型", "生产经理", 6),
        ("质量与创优策划", "质量目标、样板引路、实测实量", "质量总监", 6),
        ("安全与环境策划", "危大工程清单、安全文明、绿色施工", "安全总监", 6),
        ("商务与成本策划", "合约规划、成本目标、二次经营", "商务经理", 7),
        ("设计与深化策划", "出图计划、深化设计清单、BIM 应用", "项目总工", 7),
        ("风险识别与应对", "工期、质量、安全、资金、舆情风险清单", "项目经理", 7),
        ("项目策划书汇总报审", "汇总成册、公司/二级单位审批", "项目经理", 10),
        ("策划交底", "向全体管理人员及分包交底并留影像", "项目经理", 12),
    ]
    rows = []
    for i, (name, content, resp, day) in enumerate(items, 1):
        row = {
            "序号": i, "策划项目": name, "主要内容": content,
            "计划完成": (_shift(start, day) or start).strftime("%Y-%m-%d"),
            "责任岗位": resp, "审批人": "公司/二级单位", "备注": "",
        }
        rows.append(_tag("项目策划编制计划", row, tid, "整表挂场地移交工序"))
    return rows


# ---------------------------------------------------------------- 三、方案计划
def plan_scheme(cfg, cal, tasks, asof):
    """技术方案清单及编制计划（F30104）。

    完成时间＝对应工序开始前 15 天；危大工程另留专家论证，论证在工序开始前 7 天完成。
    """
    anchors = [
        ("施工组织设计", "开工前", None, False, False, "项目总工"),
        ("土方开挖及基坑支护专项方案", "土方开挖及支护", 30, True, True, "项目总工"),
        ("桩基工程施工方案", "桩基工程", 20, False, False, "项目总工"),
        ("模板及支撑体系专项方案", "主体结构", 30, True, False, "技术负责人"),
        ("脚手架工程专项方案", "主体结构", 30, True, False, "技术负责人"),
        ("塔式起重机安装（拆卸）方案", "塔吊基础及安装", 20, True, False, "机电经理"),
        ("施工升降机安装（拆卸）方案", "二次结构", 20, True, False, "机电经理"),
        ("大体积混凝土施工方案", "基础及地下室结构", 20, False, False, "技术负责人"),
        ("钢筋工程施工方案", "主体结构", 15, False, False, "技术负责人"),
        ("混凝土工程施工方案", "主体结构", 15, False, False, "技术负责人"),
        ("砌体工程施工方案", "二次结构", 15, False, False, "技术负责人"),
        ("屋面工程施工方案", "屋面工程", 15, False, False, "技术负责人"),
        ("建筑装饰装修施工方案", "粗装饰", 20, False, True, "技术负责人"),
        ("外墙装饰及幕墙专项方案", "外墙装饰", 30, True, True, "项目总工"),
        ("机电安装施工方案", "机电安装", 20, False, False, "机电经理"),
        ("建筑节能专项方案", "粗装饰", 20, False, False, "技术负责人"),
        ("季节性施工方案（冬/雨季）", "主体结构", 20, False, False, "项目总工"),
        ("绿色施工与扬尘防治方案", "开工前", None, False, False, "安全总监"),
        ("施工现场临时用电方案", "场地移交", 10, False, False, "机电经理"),
        ("应急救援预案", "开工前", None, False, False, "安全总监"),
    ]
    rows = []
    i = 0
    for name, anchor, lead_days, expert, owner_confirm, resp in anchors:
        i += 1
        if anchor in ("开工前", None):
            a = _loc(tasks, "S01", "场地移交")
            lead = 15          # 施组、绿色施工、应急预案须开工前 15 天完成审批
        else:
            a = _loc(tasks, anchor)
            lead = lead_days
        due = _shift(a[0], -lead) if (a and lead) else (a[0] if a else cal.date(0))
        arg = _shift(due, -7) if (expert and due) else None
        row = {
            "序号": i, "方案名称": name,
            "编制人/单位": resp,
            "计划完成": due.strftime("%Y-%m-%d") if due else TBD,
            "专家论证时间": arg.strftime("%Y-%m-%d") if arg else "不需论证",
            "是否需建设单位确认": "是" if owner_confirm else "否（按合同核定）",
            "审批": "公司/二级单位", "备注": _due_note(due),
        }
        rows.append(_tag("方案编制计划", row, a[2] if a else None, f"锚定工序「{anchor}」"))
    return rows


# ---------------------------------------------------------------- 四、试验检测
def plan_test(cfg, cal, tasks, asof):
    """工艺试验及现场检（试）验计划（EQ-F30204）。

    清单照抄公司表单的 17 类；"代表批量"给的是规范常见值，
    实际执行以现行 GB 50204、GB 50203、GB 50208 等为准，项目试验员按进场批次核定。
    """
    items = [
        ("钢筋原材", "屈服强度、抗拉强度、伸长率、冷弯、重量偏差", "同一牌号同一规格每 60t 为一批"),
        ("钢筋焊接接头", "拉伸、弯曲", "每 300 个同类型接头为一批"),
        ("钢筋机械连接", "工艺检验、接头拉伸", "每 500 个接头为一批"),
        ("钢筋拉拔（植筋/锚固）", "拉拔力", "按设计要求，每检验批不少于 3 根"),
        ("回填土", "击实试验、干密度", "每层每 100～200m² 一点"),
        ("混凝土配合比", "稠度、抗压强度、表观密度", "每种强度等级开工前做一次"),
        ("普通混凝土（标养）", "抗压强度", "每 100m³ 或每工作班一组"),
        ("混凝土（同条件）", "抗压强度（拆模/结构实体）", "按施工需要留置"),
        ("抗渗混凝土", "抗压强度、抗渗等级", "每 500m³ 留置一组抗渗试件"),
        ("砂浆配合比", "稠度、分层度、抗压强度", "每种强度等级开工前做一次"),
        ("砂浆试块", "抗压强度", "每 250m³ 砌体或每楼层一组"),
        ("砌块（砖）", "抗压强度、密度", "同一厂家同一品种每 1 万块为一批"),
        ("防水材料", "拉力、延伸率、不透水性", "同一厂家同一品种每 1000m² 为一批"),
        ("保温材料", "导热系数、密度、压缩强度", "同一厂家同一品种每 5000m² 为一批"),
        ("饰面砖", "粘结强度", "每 300m² 同类墙体一组"),
        ("外窗", "气密性、水密性、抗风压", "同一厂家同一类型每 500 樘为一批"),
        ("幕墙", "风压变形、空气渗透、雨水渗漏、平面内变形", "每项工程至少一组"),
        ("室内环境", "甲醛、苯、TVOC、氡、氨", "每 1000m² 不少于 3 点"),
        ("室内石材", "放射性", "同一厂家同一品种为一批"),
        ("钢结构焊缝", "超声波/射线探伤（内部缺陷）", "一级焊缝 100%，二级 20%"),
        ("螺栓（高强）", "扭矩系数、紧固轴力", "每 3000 套为一批"),
        ("桩基", "完整性、承载力", "按设计及 JGJ 106 抽检"),
        ("结构实体", "混凝土强度、钢筋保护层厚度", "每层每 1000m² 不少于 3 处"),
        ("防雷接地", "接地电阻", "每个接地装置一组"),
        ("节能现场检测", "外墙传热系数、窗气密性", "每种做法不少于 1 组"),
    ]
    rows = []
    for i, (name, item, batch) in enumerate(items, 1):
        a = _loc(tasks, *TEST_ANCHOR.get(name, ("E01_1", "土方开挖")))
        row = {
            "序号": i, "名称": name, "检（试）验项目": item,
            "检测试验机构": "有资质的第三方检测机构",
            "代表批量/检测次数": batch,
            "计划送检时间": a[0].strftime("%Y-%m-%d") if (a and a[0]) else "随施工进度",
            "责任人": "项目试验员", "备注": "",
        }
        rows.append(_tag("试验检测计划", row, a[2] if a else None,
                         f"挂接工序「{TEST_ANCHOR.get(name, ('土方开挖',))[0]}」"))
    return rows


TEST_ANCHOR = {
    "钢筋原材": ("E04_1", "主体结构"),
    "钢筋焊接接头": ("E04_1", "主体结构"),
    "钢筋机械连接": ("E04_1", "主体结构"),
    "钢筋拉拔（植筋/锚固）": ("E04_1", "主体结构"),
    "回填土": ("E03_1", "基础及地下室结构"),
    "混凝土配合比": ("E03_1", "基础及地下室结构"),
    "普通混凝土（标养）": ("E04_1", "主体结构"),
    "混凝土（同条件）": ("E04_1", "主体结构"),
    "抗渗混凝土": ("E03_1", "基础及地下室结构"),
    "砂浆配合比": ("E05_1", "二次结构"),
    "砂浆试块": ("E05_1", "二次结构"),
    "砌块（砖）": ("E05_1", "二次结构"),
    "防水材料": ("E03_1", "基础及地下室结构"),
    "保温材料": ("E07_1", "外墙装饰"),
    "饰面砖": ("E09_1", "粗装饰"),
    "外窗": ("E10_1", "精装修"),
    "幕墙": ("E07_1", "外墙装饰"),
    "室内环境": ("V04", "竣工验收"),
    "室内石材": ("E10_1", "精装修"),
    "钢结构焊缝": ("E04_1", "主体结构（本项目无钢结构，有则改挂钢结构工序）"),
    "螺栓（高强）": ("E04_1", "主体结构（同上）"),
    "桩基": ("E02_1", "桩基工程"),
    "结构实体": ("E04_1", "主体结构"),
    "防雷接地": ("E08_1", "机电安装"),
    "节能现场检测": ("V03a_1", "节能验收"),
}


# ---------------------------------------------------------------- 五、物资计划
def plan_material(cfg, cal, tasks, asof):
    """月度物资设备计划（F30123）。

    只给"要什么、什么时候进场"，数量与规格由物资主管按图纸算量填。
    进场时间＝对应工序开始前 3 天（甲供/加工周期长的另计）。
    """
    items = [
        ("钢筋", "HRB400", "t", "桩基工程"),
        ("商品混凝土", "C30/C35/C40", "m³", "基础及地下室结构"),
        ("砌块", "蒸压加气混凝土砌块", "m³", "二次结构"),
        ("预拌砂浆", "干混砌筑/抹灰砂浆", "t", "二次结构"),
        ("防水卷材", "SBS 改性沥青", "m²", "基础及地下室结构"),
        ("保温板", "岩棉/挤塑板", "m³", "外墙装饰"),
        ("模板", "覆膜多层板", "张", "主体结构"),
        ("木方", "50×100", "m³", "主体结构"),
        ("钢管扣件", "Φ48.3×3.6", "t", "主体结构"),
        ("安全网", "密目式", "m²", "主体结构"),
        ("门窗", "断桥铝合金", "m²", "外墙装饰"),
        ("涂料", "内外墙乳胶漆", "t", "粗装饰"),
        ("面砖", "外墙/内墙饰面砖", "m²", "粗装饰"),
        ("电线电缆", "低烟无卤", "m", "机电安装"),
        ("给排水管材", "PPR/镀锌钢管", "m", "机电安装"),
        ("配电箱", "成套配电箱", "台", "机电安装"),
        ("电梯", "乘客电梯", "台", "机电安装"),
        ("卫浴洁具", "坐便器/洗手盆", "套", "精装修"),
    ]
    rows = []
    for i, (name, spec, unit, anchor) in enumerate(items, 1):
        a = _loc(tasks, anchor)
        due = _shift(a[0], -3) if a else None
        row = {
            "序号": i, "物资名称": name, "规格型号": spec, "单位": unit,
            "计划总量": TBD, "已按计划采购量": TBD, "本次计划采购量": TBD,
            "计划进场时间": due.strftime("%Y-%m-%d") if due else TBD,
            "备注": "数量由物资主管按图算量填写；进场时间为工序开始前 3 天，采购周期另计",
        }
        rows.append(_tag("月度物资计划", row, a[2] if a else None, f"锚定工序「{anchor}」"))
    return rows


# ---------------------------------------------------------------- 六、付款计划
def plan_payment(cfg, cal, tasks, asof):
    """资金（收付款）计划——局 20 项专项计划第 19 项。

    金额一律不预填：没有合同价、没有产值确认，填数字就是编数据。
    这里只把"月份 × 形象进度节点"排出来，金额由商务经理按合同与产值填。
    """
    rows = []
    start = cal.date(0)
    tc = max((t["ef"] for t in tasks), default=0)
    months = []
    d = date(start.year, start.month, 1)
    end = _shift(start, tc)
    while d <= end and len(months) < 40:
        months.append(d)
        d = date(d.year + (d.month // 12), d.month % 12 + 1, 1)

    for i, m in enumerate(months, 1):
        nxt = date(m.year + (m.month // 12), m.month % 12 + 1, 1)
        # 该月内的里程碑（按形象进度取 3 条以内）
        mile, mile_tid = [], []
        for t in sorted(tasks, key=lambda x: x.get("es", 0)):
            s, e = t.get("s"), t.get("e")
            if not s or not e:
                continue
            if s < nxt and e >= m and t.get("level", 0) <= 2:
                mile.append(t["name"].split(" ")[-1] if t.get("floor") else t["name"])
                mile_tid.append(t["id"])
            if len(mile) >= 3:
                break
        row = {
            "序号": i, "月份": f"{m.year}-{m.month:02d}",
            "本月形象进度": "、".join(mile) if mile else "—",
            "计划产值(万元)": TBD, "业主收款(万元)": TBD,
            "分包付款(万元)": TBD, "材料付款(万元)": TBD,
            "机械租赁(万元)": TBD, "净现金流(万元)": TBD,
            "备注": "由商务经理按合同节点与产值确认填列",
        }
        rows.append(_tag("资金收付款计划", row,
                         "、".join(mile_tid) if mile_tid else None, "该月形象进度里程碑"))
    return rows


# ---------------------------------------------------------------- 七、收尾计划
CLOSEOUT_ITEMS = [
    ("地基与基础", "地下室", "1", "后浇带封闭、降水井封堵、集水坑收口", ("E03_1", "E03_2")),
    ("主体结构", "各层", "全部", "预留洞封堵、结构缺陷修补、施工缝剔凿清理", ("E04",)),
    ("二次结构", "各层", "全部", "构造柱顶部塞缝、过梁搁置长度整改", ("E05",)),
    ("屋面", "屋面", "1", "女儿墙泛水、出屋面管道根部、排水口找坡", ("E06",)),
    ("外墙装饰", "外立面", "全部", "幕墙收口打胶、涂料色差修补、雨水管固定", ("E07",)),
    ("内装", "各层", "全部", "墙面空鼓修补、阴阳角顺直、门窗洞口收边", ("E10",)),
    ("楼地面", "各层", "全部", "起砂处理、伸缩缝切割、踢脚线收口", ("E09",)),
    ("门窗", "各层", "全部", "五金调试、打胶、纱窗安装", ("E10",)),
    ("机电", "管井/机房", "全部", "管道保温收口、支吊架防腐、标识张贴", ("E08",)),
    ("机电", "各层", "全部", "末端点位安装、系统调试、单机试运转", ("E08",)),
    ("电梯", "电梯井", "全部", "安装调试、监督检验、使用登记", ("E08",)),
    ("室外", "室外", "—", "管网接驳、道路面层、绿化补植", ("E11",)),
    ("资料", "—", "—", "竣工图绘制、资料组卷、竣工备案", ("C01", "V04")),
]


def plan_closeout(cfg, cal, tasks, asof):
    """工程收尾实施计划（1）——未完工程量盘点（F30120）。

    日期不是"竣工前 90 天 + 每行 5 天"这种平均摊派，而是：
        该分部在台账里的最后一条完成日 + 收尾作业缓冲（3 天），且不晚于竣工验收。
    分部完工才谈得上收尾；分部哪天完，台账说了算，这里只加缓冲。
    """
    v = _loc(tasks, "V04", "竣工验收")
    finish = v[0] if v else None
    rows = []
    for i, (fb, bw, cs, item, keys) in enumerate(CLOSEOUT_ITEMS, 1):
        e, tid = _last_end(tasks, *keys)
        due = _shift(e, 3) if e else None      # 分部完工后 3 天进场盘点，随分部滚动
        if due and finish and due > finish:
            due = finish                       # 不越过竣工验收
        row = {
            "序号": i, "分部": fb, "部位": bw, "层数": cs,
            "收尾项目": item, "数量": TBD, "未完原因": "",
            "责任人": "生产经理",
            "计划完成": due.strftime("%Y-%m-%d") if due else TBD,
            "备注": "数量按现场盘点填写；"
                    + (f"日期取该分部完工后 3 天（{tid}），随主计划滚动" if tid else "未取到分部完工日"),
        }
        rows.append(_tag("工程收尾计划", row, tid, f"挂接分部末道工序「{'/'.join(keys)}」"))
    return rows


# ---------------------------------------------------------------- 八、销项计划
def plan_selloff(cfg, cal, tasks, asof):
    """销项管理计划（关门计划）——工程收尾实施计划（2）（F30121）。

    规则：分部完工后的下一个销项会（每周五）关门。日期 = 该分部台账完工日 → 下一个周五，
    不到"竣工前 30 天 + 每行 2 天"那种平均摊派。分部完工日变了，销项批次自动跟着挪。
    """
    v = _loc(tasks, "V04", "竣工验收")
    finish = v[0] if v else None
    items = [
        ("二次结构", "地下室", "1", "砌体收口、构造柱塞缝", ("E05_1",)),
        ("二次结构", "标准层", "2-顶", "砌体收口、过梁整改", ("E05",)),
        ("粗装饰", "地下室", "1", "墙面修补、地面找平", ("E09",)),
        ("粗装饰", "标准层", "2-顶", "空鼓修补、阴阳角整改", ("E09",)),
        ("外墙", "外立面", "全部", "幕墙打胶、涂料修补、雨水管", ("E07",)),
        ("门窗", "各层", "全部", "五金调试、打胶、纱窗", ("E10",)),
        ("精装修", "标准层", "样板层", "收边收口、洁具安装", ("E10",)),
        ("机电", "管井", "全部", "保温收口、支吊架防腐", ("E08",)),
        ("机电", "机房", "全部", "设备调试、标识、试运行", ("E08",)),
        ("屋面", "屋面", "1", "泛水收口、排水口清理", ("E06",)),
        ("室外", "室外", "—", "管网接驳、道路修补", ("E11",)),
        ("资料", "—", "—", "竣工图、组卷、备案", ("C01",)),
    ]
    rows = []
    for i, (fb, bw, cs, item, keys) in enumerate(items, 1):
        e, tid = _last_end(tasks, *keys)
        due = _next_friday(e) if e else None
        if due and finish and due > finish:
            due = finish
        row = {
            "序号": i, "分部": fb, "部位": bw, "层数": cs,
            "销项名称": item,
            "计划完成": due.strftime("%Y-%m-%d") if due else TBD,
            "实际完成": "", "责任人": "生产经理", "监督人": "项目经理",
            "备注": (f"取分部完工（{tid}）后首个销项会" if tid else "未取到分部完工日"),
        }
        rows.append(_tag("销项（关门）计划", row, tid, f"挂接分部末道工序「{'/'.join(keys)}」"))
    return rows


def _next_friday(d):
    """分部完工后的下一个周五（销项会日）。当天是周五就顺延 7 天。"""
    if not d:
        return None
    add = (4 - d.weekday()) % 7
    return d + timedelta(days=add or 7)


# ---------------------------------------------------------------- 输出
PLANS = [
    ("前期报批报建计划", plan_permit,
     ["序号", TID_COL, "手续名称", "审批/办理部门", "前置条件（资料）", "计划完成", "责任岗位", "实际完成", "备注"],
     [5, 13, 24, 16, 38, 11, 12, 11, 18]),
    ("项目策划编制计划", plan_setup,
     ["序号", TID_COL, "策划项目", "主要内容", "计划完成", "责任岗位", "审批人", "备注"],
     [5, 13, 22, 42, 11, 12, 14, 16]),
    ("方案编制计划", plan_scheme,
     ["序号", TID_COL, "方案名称", "编制人/单位", "计划完成", "专家论证时间", "是否需建设单位确认", "审批", "备注"],
     [5, 13, 36, 12, 11, 12, 15, 12, 16]),
    ("试验检测计划", plan_test,
     ["序号", TID_COL, "名称", "检（试）验项目", "检测试验机构", "代表批量/检测次数", "计划送检时间", "责任人", "备注"],
     [5, 13, 18, 30, 18, 30, 12, 10, 18]),
    ("月度物资计划", plan_material,
     ["序号", TID_COL, "物资名称", "规格型号", "单位", "计划总量", "已按计划采购量", "本次计划采购量", "计划进场时间", "备注"],
     [5, 13, 14, 18, 7, 11, 13, 13, 12, 30]),
    ("资金收付款计划", plan_payment,
     ["序号", TID_COL, "月份", "本月形象进度", "计划产值(万元)", "业主收款(万元)", "分包付款(万元)",
      "材料付款(万元)", "机械租赁(万元)", "净现金流(万元)", "备注"],
     [5, 13, 8, 34, 13, 13, 13, 13, 13, 13, 24]),
    ("工程收尾计划", plan_closeout,
     ["序号", TID_COL, "分部", "部位", "层数", "收尾项目", "数量", "未完原因", "责任人", "计划完成", "备注"],
     [5, 13, 12, 11, 7, 34, 9, 14, 11, 11, 26]),
    ("销项（关门）计划", plan_selloff,
     ["序号", TID_COL, "分部", "部位", "层数", "销项名称", "计划完成", "实际完成", "责任人", "监督人", "备注"],
     [5, 13, 12, 11, 7, 30, 11, 11, 11, 11, 24]),
]

FORM_NO = {
    "前期报批报建计划": "—",
    "项目策划编制计划": "F30102",
    "方案编制计划": "F30104",
    "试验检测计划": "EQ-F30204",
    "月度物资计划": "F30123",
    "资金收付款计划": "—",
    "工程收尾计划": "F30120",
    "销项（关门）计划": "F30121",
}


def write_xlsx(path, cfg, data):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    thin = Side(style="thin", color="808080")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    wb = Workbook()
    wb.remove(wb.active)

    for name, fn, cols, widths in PLANS:
        rows = data[name]
        ws = wb.create_sheet(name[:31])
        n = len(cols)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n)
        c = ws.cell(1, 1, f"{cfg.get('project', '')}　{name}")
        c.font = Font(name="黑体", size=13, bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n - 1)
        c = ws.cell(2, 1, f"表格编号：{FORM_NO.get(name, '—')}　　共　页　第 1 页")
        c.font = Font(name="宋体", size=9)
        c.alignment = Alignment(horizontal="right")

        for j, h in enumerate(cols, 1):
            cell = ws.cell(3, j, h)
            cell.font = Font(name="黑体", size=9, bold=True)
            cell.fill = PatternFill("solid", fgColor="DDEBF7")
            cell.border = bd
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.row_dimensions[3].height = 30

        for i, row in enumerate(rows, 4):
            for j, h in enumerate(cols, 1):
                cell = ws.cell(i, j, row.get(h, ""))
                cell.font = Font(name="宋体", size=9)
                cell.border = bd
                cell.alignment = Alignment(
                    horizontal="left" if h in LEFT_COLS else "center",
                    vertical="center", wrap_text=True)
            if row.get(TID_COL) == "未挂接":
                for j in range(1, len(cols) + 1):
                    ws.cell(i, j).fill = PatternFill("solid", fgColor="FFF2CC")
            ws.row_dimensions[i].height = 22

        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
        ws.freeze_panes = "A4"
        pe.print_setup(ws, title_row=True, paper="A3", orient="landscape", margin=0.5)

    wb.save(path)
    return sum(len(v) for v in data.values())


def write_docx(path, cfg, data):
    from docx_writer import Docx

    d = Docx(page="A3", orient="landscape")
    d.title(f"{cfg.get('project', '')}　专项施工计划", size=16)

    for k, (name, fn, cols, widths) in enumerate(PLANS):
        if k:
            d.page_break()
        d.para(name, size=13, bold=True, align="center", space_before=2, space_after=4)
        rows = [cols]
        for r in data[name]:
            rows.append([str(r.get(h, "")) for h in cols])
        total = sum(widths)
        usable_cm = d.usable_width / 914400 * 2.54      # EMU → cm，别把两种单位混着算
        widths_cm = [max(0.9, usable_cm * w / total) for w in widths]
        aligns = ["left" if c in LEFT_COLS else "center" for c in cols]
        d.table(rows, widths_cm, font_pt=7, header_rows=1, row_h_cm=0.5, aligns=aligns)
        orphan = sum(1 for r in data[name] if r.get(TID_COL) == "未挂接")
        note = (f"注：{FORM_NO.get(name, '')} 表式；数量、金额、规格由相应岗位填写，"
                f"「{TID_COL}」对应任务台账唯一编号，计划日期由台账推导，随主进度计划同步调整；"
                f"危大工程论证范围、是否需建设单位确认，"
                f"按《危险性较大的分部分项工程安全管理规定》及合同约定核定。")
        if orphan:
            note += f" 本表有 {orphan} 行未挂接主计划（浅黄底），需人工指定对应工序。"
        d.para(note, size=7.5, color="404040", space_before=2)
        d.para("编制：___________　　审核：___________　　批准：___________　　"
               "日期：___________", size=8, space_before=4)
    d.save(path)
    return sum(len(v) for v in data.values())


def main():
    ap = argparse.ArgumentParser(description="生成专项施工计划（8 类）")
    ap.add_argument("config")
    ap.add_argument("-o", "--output", default="专项计划", help="输出文件名前缀")
    ap.add_argument("-d", "--dir", default=None, help="输出目录")
    ap.add_argument("--asof", default=None)
    ap.add_argument("--only", default=None, help="只出某几类，逗号分隔，如 试验,方案")
    ap.add_argument("--format", default="xlsx,docx")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    tasks, cal, tc, _, _, _ = pe.prepare(cfg)
    attach_dates(tasks, cal)

    data = {}
    ORPHAN.clear()
    for name, fn, cols, widths in PLANS:
        if args.only:
            keys = [x.strip() for x in args.only.split(",")]
            if not any(k in name for k in keys):
                continue
        data[name] = fn(cfg, cal, tasks, args.asof)

    total_rows = sum(len(v) for v in data.values())
    linked = sum(1 for v in data.values() for r in v if r.get(TID_COL) != "未挂接")
    print(f"挂接率：{linked}/{total_rows} 行已挂接主计划任务编号"
          f"（{linked / total_rows * 100:.0f}%）" if total_rows else "无数据")
    if ORPHAN:
        print(f"⚠ {len(ORPHAN)} 行未挂接，需人工指定工序：")
        for plan, row, why in ORPHAN[:12]:
            keyv = next((v for k, v in row.items() if k not in ("序号", TID_COL, "备注")
                         and isinstance(v, str) and len(v) > 2), "")
            print(f"  · [{plan}] {keyv[:26]}　←　{why}")

    outdir = args.dir or "."
    os.makedirs(outdir, exist_ok=True)
    total = 0
    fmts = [x.strip() for x in args.format.split(",")]
    if "xlsx" in fmts:
        p = os.path.join(outdir, f"{args.output}.xlsx")
        total = write_xlsx(p, cfg, data)
        print(f"已生成 {p}（{len(data)} 张计划、{total} 行）")
    if "docx" in fmts:
        p = os.path.join(outdir, f"{args.output}.docx")
        total = write_docx(p, cfg, data)
        print(f"已生成 {p}（{len(data)} 张表单）")
    for name in data:
        print(f"  · {name}：{len(data[name])} 行")


if __name__ == "__main__":
    import cli
    import sys
    sys.exit(cli.run(main))
