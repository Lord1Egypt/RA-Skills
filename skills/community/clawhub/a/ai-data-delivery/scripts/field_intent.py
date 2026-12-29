"""Bind one controlled question to one active capability. No history or scoring.

Callers supply only cards valid for this project and month. Literal templates
stay exact. In a spoken question each span belongs to exactly one declared
phrase, unit, date or query word. Ticket independence is established upstream.
"""
import re
import unicodedata


_PERIOD = re.compile(r"[0-9]{4}-(?:0[1-9]|1[0-2])")
_NUMERALS = "一 二 三 四 五 六 七 八 九 十 十一 十二".split()
_DATE = re.compile(
    r"(?<!\d)(?:(\d{4})年)?(\d{1,2}|十[一二]?|[一二三四五六七八九])月份?"
    r"|(?<!\d)(\d{4})[-/](\d{1,2})(?!\d)"
)
# These refer to the host's chosen reporting month, never the system clock.
# A month is one whole span. It cannot be used twice or split a business word.
_REPORT_MONTH = re.compile(r"这个月|这月|当月|本月")
# Closed vocabulary. Object, scope, unit, comparison and business actions
# must never be guessed from the project name or silently dropped.
_REQUEST = (
    "请问 请 麻烦 劳烦 帮我 帮忙 给我 告诉我 我想知道 我想看 我想问 我想了解 "
    "我想问下 我想问一下 想知道 想问下 问一下 问下 查询 查一下 查一查 查下 查查 查 "
    "帮查一下 帮查下 帮查 帮看一下 帮看下 帮看 "
    "看一下 看一看 看下 看看 看 算一下 算一算 算下 算算 "
    "统计一下 统计下 统计 显示 报一下 报下 说一下 说下 "
    "一共 总共 合计 总计 共有 共 到底 为 有 是 的 了 呢 吗 呀 啊 吧 来着 , "
    "算出来 帮忙看一下 帮我看看 帮我查查 麻烦帮我查一下 帮忙查一下 能帮我查查 说说"
).split() + [" "]
# A bare modal can change meaning, e.g. 能修好的 and 修好的.
_REQUEST.extend(prefix + action for prefix in ("能", "能否", "能不能", "可以", "方便")
                for action in ("帮我", "帮忙", "给我", "告诉我"))
_OPENING = re.compile(r"^(?:想(?:知道|问|看|查|了解)|再(?:报|查|说|看)(?:一下|下))")


def _clean(value):
    if not isinstance(value, str):
        raise ValueError("名称、短语或单位须是非空文本")
    text = unicodedata.normalize("NFKC", value).strip().rstrip("?!。").strip()
    if not text:
        raise ValueError("名称、短语或单位不能留空")
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+|\s+(?=[\u4e00-\u9fff])", "", text)
    return re.sub(r"\s+", " ", text)


def _words(values):
    if not isinstance(values, list) or not values:
        raise ValueError("请为每个词组或模板提供非空短语列表")
    return [_clean(word) for word in values]


def _templates(patterns, month):
    patterns = _words(patterns)
    for pattern in patterns:
        literal = pattern.replace("{month}", "", 1)
        if not literal.strip() or "{" in literal or "}" in literal:
            raise ValueError("整句模板只允许一个可选的 {month} 参数，须包含业务词")
    if month is None:
        return patterns
    year, mm = month.split("-")
    forms = {"", month, month.replace("-", "/")}
    for number in {mm, str(int(mm)), _NUMERALS[int(mm) - 1]}:
        for suffix in ("月", "月份"):
            forms.update((number + suffix, year + "年" + number + suffix))
    # No user-supplied regexes or formatting expressions.
    return {_clean(pattern.replace("{month}", form)) for pattern in patterns for form in forms}


def _language(card, month):
    if not isinstance(card, dict):
        raise ValueError("请检查能力定义")
    exclude = _words(card["exclude"]) if card.get("exclude", []) != [] else []
    units = {_clean(card["unit"])} if "unit" in card else set()
    if "grammar" not in card:
        templates = _templates(card["patterns"], month) if "patterns" in card else None
        groups = card.get("terms", [])
        if not isinstance(groups, list) or (not groups and (templates is None or "terms" in card)):
            raise ValueError("请登记非空的 terms、patterns 或 grammar")
        return [_words(group) for group in groups], [], units, exclude, templates

    grammar = card["grammar"]
    if "patterns" in card or "terms" in card:
        raise ValueError("grammar 不能与 terms 或 patterns 同时登记")
    if not isinstance(grammar, dict) or set(grammar) - {"required", "optional", "units", "topics"}:
        raise ValueError("grammar 仅支持 required、optional、units 和 topics")
    required, optional = grammar.get("required"), grammar.get("optional", {})
    if not isinstance(required, dict) or not required or not isinstance(optional, dict):
        raise ValueError("grammar 须按名称登记词组，required 至少包含一组业务词")
    if "topics" in grammar:
        # Recognizing what an unsupported question is about must not authorize a number.
        topics = _words(grammar["topics"])
        if any(len(v) < 2 or v in _REQUEST or v == "多少" or "{" in v or "}" in v for v in topics):
            raise ValueError("topics 只能登记可识别的业务对象词")
    if "units" in grammar:
        if not units:
            raise ValueError("请先登记能力的输出单位 unit，再提供等价单位别称 units")
        units.update(_words(grammar["units"]))
    names, seen, groups = set(), set(), []
    for name, words in (*required.items(), *optional.items()):
        label = _clean(name)
        aliases = set(_words(words))
        if label in names or aliases & seen:
            raise ValueError(f"请检查 {label}，不同词组不能共用名称或短语")
        if any("{" in word or "}" in word or word in _REQUEST or word == "多少" for word in aliases):
            raise ValueError(f"请为 {label} 提供业务短语，勿使用占位符或通用问词")
        names.add(label)
        seen.update(aliases)
        groups.append(aliases)
    return groups[:len(required)], groups[len(required):], units, exclude, None


def validate_card(card):
    """Validate the wording contract even before any example has matched."""
    _language(card, None)


def _covers(parts, required, optional, units):
    """Parse from left to right. Keep alternatives for overlapping phrases.

    The bit mask records phrases already used. A date is a hard break so a
    business phrase cannot be synthesized by deleting the middle of a word.
    """
    vocabulary = {}

    def add(phrase, bit):
        vocabulary.setdefault(phrase[0], []).append((phrase, bit))

    # Two extra slots prevent a second quantity or a repeated unit request.
    quantity, measure = 1, 2
    for word in _REQUEST:
        add(word, 0)
    add("多少", quantity)
    for unit in units:
        for prefix in ("多少", "几"):
            add(prefix + unit, quantity | measure)
        for phrase in (f"按{unit}算", f"按{unit}计", f"以{unit}为单位", f"({unit})"):
            add(phrase, measure)
        # A nominal request still names an exact approved unit. Do not
        # accept a standalone classifier or prefixes of an unapproved unit.
        for phrase in (f"给我个{unit}数", f"给我一个{unit}数"):
            add(phrase, measure | quantity)
    for index, group in enumerate(required + optional, start=2):
        for word in group:
            add(word, (1 << index) | (quantity if "多少" in word else 0))
    needed = ((1 << len(required)) - 1) << 2
    masks = {0}
    for index, part in enumerate(parts):
        positions = {0: masks}
        opening = _OPENING.match(part) if index == 0 else None
        if opening:
            positions[opening.end()] = set(masks)
        for i, char in enumerate(part):
            current = positions.pop(i, None)
            if not current:
                continue
            for phrase, bit in vocabulary.get(char, ()):
                if part.startswith(phrase, i):
                    positions.setdefault(i + len(phrase), set()).update(
                        mask | bit for mask in current if not mask & bit
                    )
        masks = positions.get(len(part), set())
        if not masks:
            return False
    return any(mask & needed == needed for mask in masks)


def _result(status, reason, key=None):
    return {"status": status, "reason": reason, "id": key}


def route(question, month, cards, tickets=None):
    """Return BOUND only for one unambiguous, covered question and consistent votes."""
    if not isinstance(month, str) or not _PERIOD.fullmatch(month):
        return _result("CLARIFY", "请提供 YYYY-MM 格式的查询月份")
    try:
        query = _clean(question)
    except ValueError:
        return _result("UNSUPPORTED", "请提供非空的业务问题")

    dates = list(_DATE.finditer(query))
    for match in dates:
        year, number, iso_year, iso_number = match.groups()
        number = _NUMERALS.index(number) + 1 if number in _NUMERALS else int(number or iso_number)
        if (year or iso_year or month[:4]) != month[:4] or number != int(month[-2:]):
            return _result("CLARIFY", "问题中的月份与查询月份不符，请确认年月")
    selected = list(_REPORT_MONTH.finditer(query))
    if len(dates) + len(selected) > 1:
        return _result("CLARIFY", "请按单个月份提问")
    periods = dates or selected
    parts = [query]
    if periods:
        span = periods[0]
        tail = query[span.end():]
        parts = [query[:span.start()], tail.removeprefix("整月")]

    matches = []
    candidates = 0
    try:
        if not isinstance(cards, dict):
            raise ValueError
        for key, card in cards.items():
            if not isinstance(key, str) or not key.strip() or not isinstance(card, dict):
                raise ValueError
            groups, optional, units, exclude, templates = _language(card, month)
            if any(term in query for term in exclude):
                continue
            if not all(any(term in query for term in group) for group in groups):
                continue
            if templates is not None and query not in templates:
                continue
            candidates += 1
            if (templates is not None or _covers(parts, groups, optional, units)
                    or selected and _covers([query], groups, optional, units)):
                matches.append(key)
    except ValueError as exc:
        return _result("UNSUPPORTED", str(exc) or "请检查能力名称、词组及整句模板，不能留空")

    if not matches and candidates > 1:
        return _result("CLARIFY", "多个口径或条件，请拆分问题明确范围")
    if not matches and candidates:
        return _result("UNSUPPORTED", "问题含有未覆盖的单位、对象、条件或说法，请按登记问法单独查询")
    if not matches:
        return _result("UNSUPPORTED", "本项目本月没有覆盖该问法的能力")
    if len(matches) != 1:
        return _result("CLARIFY", "问题对应多个口径，请明确要查哪一个")
    key = matches[0]
    if tickets is not None and (not isinstance(tickets, list) or tickets != [key, key]):
        return _result("CLARIFY", "两份解读均须与原问题唯一匹配的口径一致，请复核")
    return _result("BOUND", "问题唯一匹配本月已登记的口径", key)
