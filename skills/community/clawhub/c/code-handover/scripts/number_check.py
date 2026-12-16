"""Find numbers in the notes that the code they cite does not contain.

A wrong limit is worse than a missing one, because nobody looks it up again. Each number in a cited sentence is
compared with the files the sentence cites, after converting units. A row means either that the number is wrong or that
the citation points past the line that sets it, so a later change to that line would go unnoticed.
"""

from decimal import Decimal
import re

from citations import CITATION, LIST, listed_files
from markdown_links import CODE


UNIT = (r"만|억|%|배|초|분|시간|일|주|개월|년|회|번|건|개|자|위|점|명|종|"
        r"MB|GB|KB|ms|seconds?|minutes?|hours?|days?|times|percent")
NUMBER = re.compile(rf"(?<![\w.,:/#~-])(\d{{1,3}}(?:,\d{{3}})+|\d+)(?![\d,])(\.\d+)?(?!\d)\s*({UNIT})?(?![\w.]*\.\w|[:/]\d|-\d)(?![A-Za-z])")
SOURCE_NUMBER = re.compile(r"(?<![A-Za-z_\d.])(?:\d[\d_]*(?:\.\d+)?|\.\d+)")
PRODUCT = re.compile(r"\d[\d_]*[lL]?(?:\s*\*\s*\d[\d_]*[lL]?)+")
# Clock times, dates, versions and ordinals are written differently in code.
OTHER_FORMS = re.compile(r"\d+\s*시(?!간)(?:\s*\d+\s*분)?|\d{4}-\d\d(?:-\d\d)?|\bv?\d+\.\d+\.\d+|\d{4}년|\d+월(?:\s*\d+일)?"
                         r"|\d+(?:번째|단계|장|쪽)|[가-힣A-Za-z]\s?\d+(?:\.\d+)?(?=[,)|]|\s*\()")
CLOCK = re.compile(r"(?<![\d:.])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])")
NOTE_LINK = re.compile(r"\]\([^)\s]+\.md(?:#[^)\s]*)?\)")
STATUS = range(200, 600)
SMALL = 3
UNITS = {"만": (10000,), "억": (100000000,), "%": ("0.01",), "percent": ("0.01",), "분": (60, 60000),
         "minute": (60, 60000), "초": (1000,), "second": (1000,), "시간": (60, 3600, 3600000),
         "hour": (60, 3600, 3600000), "일": (24, 1440, 86400, 86400000), "day": (24, 1440, 86400, 86400000),
         "주": (7, 168), "년": (365, 12), "개월": (30,), "MB": (1024, 1048576), "GB": (1024, 1073741824), "KB": (1024,)}


def source_numbers(text):
    found = {Decimal(match.replace("_", "")).normalize() for match in SOURCE_NUMBER.findall(text)}
    for match in PRODUCT.findall(text):  # 7 * 24 * 60
        value = Decimal(1)
        for part in match.split("*"):
            value *= Decimal(part.strip().rstrip("lL").replace("_", ""))
            found.add(value.normalize())
    return found


def accepted(value, unit):
    """The ways code may write the number in the sentence."""
    yield value
    unit = (unit or "").strip()
    for factor in UNITS.get(unit, UNITS.get(unit.rstrip("s"), ())):
        yield value * Decimal(factor)
    yield value - 1  # `< 31` is at most 30
    yield value + 1


def schedules(hour, minute, text):
    """Whether the source sets this time of day, as `03:00` or as a cron expression."""
    hour, minute = int(hour), int(minute)
    return re.search(rf"(?<!\d)0?{hour}:{minute:02d}(?!\d)|(?<![\d,/]){minute}\s+(?:[\d,]+,)?{hour}(?:,[\d,]+)?\s+[\d*?]"
                     rf"|LocalTime\.of\(\s*{hour}\s*,\s*{minute}\b", text) is not None


def cited_sentences(text, citations, cache, sources):
    """Each line of a note that cites source: its prose, the cited paths and the numbers in those files."""
    hints = listed_files(text)
    for line in CODE.sub(lambda match: "" if match["fence"] else match[0], LIST.sub("", text)).split("\n"):
        paths = [path for match in CITATION.finditer(line) for path in [citations.resolve(match[1], hints)[0]]
                 if path is not None]
        if not paths:
            continue
        numbers = set()
        for path in paths:
            if path not in cache:
                cache[path] = source_numbers("\n".join(sources.read(path) or []))
            numbers |= cache[path]
        prose = re.sub(r"^\s*(?:\d+\.|\|\s*\d+\s*\||[-*#|])\s*", "", CITATION.sub(" ", line))
        yield " ".join(prose.split()), list(dict.fromkeys(paths)), numbers


def doubtful_numbers(texts, citations, sources):
    """Cited sentences with a number that neither their cited files nor another cited sentence backs."""
    cache, backed, rows = {}, set(), []
    for text in texts:
        for prose, paths, numbers in cited_sentences(text, citations, cache, sources):
            found = []
            for match in NUMBER.finditer(OTHER_FORMS.sub(" ", prose)):
                value, unit = Decimal((match[1] + (match[2] or "")).replace(",", "")), match[3] or ""
                if value <= SMALL or (not unit and value in STATUS):
                    continue
                found.append((value, unit, f"{match[1]}{match[2] or ''}{unit}"))
            stated = {value for value, _, _ in found}
            missing = []
            for value, unit, shown in found:
                if any(item.normalize() in numbers for item in accepted(value, unit)) \
                        or any(value - other in stated and other != value - other for other in stated):  # 60 + 35 = 95
                    backed.add((value, unit))
                else:
                    missing.append((value, unit, shown))
            if not NOTE_LINK.search(prose):
                source = "\n".join(line for path in paths for line in sources.read(path) or [])
                # Never backed by another sentence: the time can be right and belong to another job.
                missing += [(None, match[0], match[0]) for match in CLOCK.finditer(prose)
                            if not schedules(match[1], match[2], source)]
            if missing:
                rows.append((missing, prose, paths))
    result = []
    for missing, prose, paths in rows:
        shown = [text for value, unit, text in missing if (value, unit) not in backed]
        if shown:
            result.append({"numbers": list(dict.fromkeys(shown)), "text": prose[:160], "cited": paths})
    return result
