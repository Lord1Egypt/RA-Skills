"""名称归一化、泛称过滤和粗粒度相似度。"""

import re

# 这些别名指向的是"身份"而不是"某个人"，参与归并会误伤
GENERIC_ALIASES = {
    "师兄", "师姐", "师弟", "师妹", "师父", "师傅", "师叔", "师伯",
    "长老", "前辈", "道友", "老祖", "大人", "公子", "姑娘", "小姐",
    "掌门", "宗主", "陛下", "殿下", "阁下", "兄台", "老大",
}

# 序数称谓（二夫人、三娘、五小姐……）指向位份而非具体人，不能拿来归并；
# 颜色+衣着（蓝衣人、白衣少女、青衫老者……）只是当场的视觉描述，跨批次极易撞车
GENERIC_ALIAS_RE = re.compile(
    r"^[一二三四五六七八九十]+(夫人|太太|奶奶|娘|姨|小姐|公子|少爷|爷)$"
    r"|^(蓝|白|青|灰|黑|黄|绿|红)衣(人|青年|老者|少女|女子|汉子)$"
)

# 姓氏+氏（李氏、王氏）重名极多，不能只凭名字跨阵营合并
GENERIC_NAME_RE = re.compile(r"^[\u4e00-\u9fa5]{1,2}氏$")

# 体格/年龄/外貌称谓本身不含身份信息，两个不同的人在同一段里都可能是"巨汉"。
# 这批词一旦参与并簇，会把互不相干的人串成一条（某个壮汉因"巨汉"并进另一个人，
# 再被带进主角，就是这么发生的），所以单列一份。
GENERIC_ALIAS_EXTRA = {
    "大汉", "巨汉", "恶汉", "壮汉", "汉子", "胖子", "瘦子", "矮子",
    "老者", "老翁", "老道", "老头", "青年人", "青年", "男子", "女子",
    "少女", "少妇", "妇人", "老人", "中年人", "中年男子", "中年妇人",
    "修士", "道人", "道士", "儒生", "书生", "和尚", "女子",
    "大汉", "巨汉", "黑汉", "壮汉", "精壮汉子", "魁梧汉子", "虬须大汉",
    "光头大汉", "络腮胡子大汉", "白面书生", "白须老者", "白发老者",
    # 组织职务：不指向具体的人。两个不同角色都可能被叫「大长老」，共享这类
    # 别名会把分属两派的长老并成一个人，所属与境界随之张冠李戴。
    # （掌门、宗主、师兄、道友等已在 GENERIC_ALIASES 里，不重复列。）
    "大长老", "太上长老", "门主", "教主", "族长", "家主", "堂主",
    "阁主", "岛主", "城主", "国主", "圣主", "护法",
    # 泛称称呼：叙述者对"那个老修士/小家伙"的代称，同样不指向具体的人。
    # 两个角色的记录共用这类别名，会把互不相干的人并成一条。
    "老怪物", "老家伙", "老东西", "老鬼", "老怪",
    "小家伙", "小丫头", "小娃", "小子", "此子", "此女", "此人",
    # 自称/身份代词：说话人换个场景就不指同一个人，不能当别名。
    "本侯", "本座", "本尊", "本宫", "老夫", "贫道", "在下", "晚辈",
    "妾身", "小女子", "侍妾", "道侣",
}

# 「外貌/衣着修饰 + 人称」的复合写法：光头大汉、冷艳女子、蒙面修士……
_APPEARANCE = (r"(大|小|胖|瘦|高|矮|壮|精壮|魁梧|虬须|虬髯|络腮|络腮胡|秃|秃眉|光头"
               r"|披发|白发|白须|银发|灰发|锦袍|黑袍|白袍|青衫|蓝衫|灰衣|黄衫|皂袍"
               r"|黑衫|儒衫|冷艳|妖艳|艳丽|娇媚|妩媚|美艳|绝美|秀美|清秀|清丽|俏丽"
               r"|貌美|蒙面|蒙脸|面纱|干瘦|枯瘦|白净)")
_ROLE = (r"(汉|汉子|大汉|巨汉|老者|老翁|老道|青年|男子|女子|少女|少妇|妇人|人|子"
         r"|修士|女修|男修|道人|道士|儒生|师叔|师伯|师兄|师弟|师姐|师妹"
         r"|中年人|中年男子|中年妇人)")
GENERIC_ALIAS_EXTRA_RE = re.compile(rf"^{_APPEARANCE}+{_ROLE}$|^(老|小|胖|瘦){_ROLE}$")

# 「姓氏/氏 + 外貌身份」：文姓青年、云姓老者、宋姓女子、慕姓冷艳女子……
GENERIC_DESCRIPTOR_RE = re.compile(
    r"^[\u4e00-\u9fa5]{1,2}(姓|氏)[\u4e00-\u9fa5]{0,3}"
    r"(老者|青年|中年人|中年男子|中年妇人|男子|女子|少女|少妇|妇人"
    r"|修士|女修|男修|大汉|汉子|道人|儒生|人)?$")


def is_generic_alias(a):
    """该名字是否有资格参与"别名→实体"的归并。

    泛称、序数称谓、颜色+衣着、姓氏+氏、姓氏+外貌身份、体格/外貌称谓都不算：
    它们指向身份或当场外观，跨批次极易撞车。合并与检测共用这一处判定，避免
    两边口径漂移。
    """
    an = norm(a)
    if not an or len(an) < 2:
        return True
    return (an in GENERIC_ALIASES or an in GENERIC_ALIAS_EXTRA
            or bool(GENERIC_ALIAS_RE.match(an))
            or bool(GENERIC_ALIAS_EXTRA_RE.match(an))
            or bool(GENERIC_DESCRIPTOR_RE.match(an))
            or bool(GENERIC_NAME_RE.match(an)))


def alias_name_conflicts(records, name_index=None):
    """找出"某实体的别名恰好是另一个实体的正名"的情况。

    这类别名不是昵称，而是另一个人（杜东、紫灵仙子……）。直接据此并簇会把
    两个人并成一条，所以只做检测，由 merge_overrides.json 的 merge 白名单决定
    是否真的算同一人。

    records: 可迭代的 dict，需有 id / name / aliases。
    name_index: 正名 → 实体 id 的映射；不给就按 records 现场构建（同名取先出现者）。
    返回 [{"alias","owner_id","owner_name","target_id","target_name"}, ...]。
    """
    recs = list(records)
    if name_index is None:
        name_index = {}
        for r in recs:
            n = norm(r.get("name"))
            if n:
                name_index.setdefault(n, r.get("id"))
    out, seen = [], set()
    for r in recs:
        own = norm(r.get("name"))
        for a in r.get("aliases") or []:
            an = norm(a)
            if not an or an == own or is_generic_alias(an):
                continue
            target = name_index.get(an)
            if not target or target == r.get("id"):
                continue
            key = (r.get("id"), an, target)
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "alias": an,
                "owner_id": r.get("id"),
                "owner_name": r.get("name"),
                "target_id": target,
                "target_name": next((x.get("name") for x in recs
                                     if x.get("id") == target), an),
            })
    return out


def norm(s):
    """归一化名字用于匹配：去空格、去标点、全角转半角。"""
    s = (s or "").strip()
    s = s.replace("　", "").replace(" ", "")
    s = re.sub(r"[·・．.、，,（）()\[\]【】]", "", s)
    return s


def sim(a, b):
    """粗粒度相似度：完全包含或 2-gram Jaccard。"""
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if len(a) >= 2 and len(b) >= 2 and (a in b or b in a):
        return 0.75
    ga = {a[i:i + 2] for i in range(len(a) - 1)}
    gb = {b[i:i + 2] for i in range(len(b) - 1)}
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / len(ga | gb)
