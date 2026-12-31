"""Hook (伏笔) ledger validation against settlements and chapter text."""

from pathlib import Path

from .io import read_json, safe_id
from .state import _find_chapter_body_path as _chapter_body_path


class HookError(ValueError):
    pass


INTRODUCE = "introduce"
PROGRESS = "progress"
PAYOFF = "payoff"
RETIRE = "retire"

_STATES = (INTRODUCE, PROGRESS, PAYOFF, RETIRE)
_TERMINAL = (PAYOFF, RETIRE)
_NEXT = {
    INTRODUCE: (PROGRESS, PAYOFF, RETIRE),
    PROGRESS: (PROGRESS, PAYOFF, RETIRE),
    PAYOFF: (),
    RETIRE: (),
}


def _normalize(text):
    return " ".join(text.split())


def _load_settlements(root, chapters):
    settlements = {}
    for chapter in chapters:
        path = root / ".novelforge" / "settlements" / (chapter + ".json")
        if not path.is_file():
            raise HookError("chapter {} has no settlement".format(chapter))
        settlement = read_json(path)
        if not isinstance(settlement, dict) or settlement.get("chapter") != chapter:
            raise HookError("settlement for {} is invalid".format(chapter))
        if settlement.get("status") != "APPLIED":
            raise HookError("settlement for {} is not APPLIED".format(chapter))
        settlements[chapter] = settlement
    return settlements


def _hook_facts(settlements):
    """Map (chapter, hook id) to the hook fact recorded by that settlement."""
    facts = {}
    for chapter, settlement in settlements.items():
        entries = settlement.get("facts")
        if not isinstance(entries, list):
            raise HookError("settlement for {} has no facts".format(chapter))
        for fact in entries:
            if not isinstance(fact, dict) or fact.get("type") != "hook":
                continue
            hook_id = fact.get("id")
            if not safe_id(hook_id):
                raise HookError("hook fact in {} requires a safe id".format(chapter))
            facts[(chapter, hook_id)] = fact
    return facts


def _window(value, order, hook_id):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise HookError("hook {} requires window [start, end]".format(hook_id))
    bounds = []
    for item in value:
        if isinstance(item, bool):
            raise HookError("hook {} window bounds must be positions or chapter ids".format(hook_id))
        if isinstance(item, int):
            bounds.append(item)
        elif isinstance(item, str) and item in order:
            bounds.append(order[item])
        else:
            raise HookError("hook {} window references unknown chapter {!r}".format(hook_id, item))
    start, end = bounds
    if start < 0 or start > end:
        raise HookError(
            "hook {} window {} is invalid: start must be >= 0 and <= end".format(
                hook_id, list(value)
            )
        )
    return (start, end)


def _chapter_text(root, chapter, cache):
    if chapter in cache:
        return cache[chapter]
    path = _chapter_body_path(root, chapter)
    if path is None:
        raise HookError("chapter {} has no body to verify hook evidence".format(chapter))
    text = _normalize(path.read_text(encoding="utf-8"))
    cache[chapter] = text
    return text


def check_hooks(root, chapters, events, closing=False):
    """Validate hook events against settled chapters and chapter bodies.

    ``chapters`` is the ordered list of settled chapter ids; ``events`` is the
    ordered list of hook event mappings ``{id, chapter, state, quote,
    required, window}`` where ``state`` is introduce/progress/payoff/retire and
    the first event of each hook supplies ``required`` (bool) and ``window``
    (``[start, end]`` as positions in ``chapters`` or as settled chapter ids;
    ``end`` may point past the settled chapters). Each
    event must match the hook fact recorded by that chapter's settlement and
    quote text that appears in the chapter body. When ``closing`` is true,
    required hooks must be paid off and open hooks must not have outlived their
    window. Returns ``None`` or raises :class:`HookError` (a ``ValueError``).
    """
    root = Path(root).resolve()
    if not isinstance(chapters, (list, tuple)) or not chapters:
        raise HookError("chapters must be a non-empty ordered list")
    order = {}
    for chapter in chapters:
        if not safe_id(chapter):
            raise HookError("chapters must be safe chapter ids")
        if chapter in order:
            raise HookError("chapters must not repeat {}".format(chapter))
        order[chapter] = len(order)
    if not isinstance(events, (list, tuple)):
        raise HookError("hook events must be a list")

    settlements = _load_settlements(root, chapters)
    facts = _hook_facts(settlements)
    records = {}
    bodies = {}
    last_position = -1

    for event in events:
        if not isinstance(event, dict):
            raise HookError("hook event must be a mapping")
        hook_id = event.get("id")
        chapter = event.get("chapter")
        state = event.get("state")
        quote = event.get("quote")
        if not safe_id(hook_id):
            raise HookError("hook event requires a safe id")
        if chapter not in order:
            raise HookError("hook {} references unknown chapter {!r}".format(hook_id, chapter))
        if state not in _STATES:
            raise HookError("hook {} has unknown state {!r}".format(hook_id, state))
        if not isinstance(quote, str) or not quote.strip():
            raise HookError("hook {} in {} requires body evidence".format(hook_id, chapter))
        position = order[chapter]
        if position < last_position:
            raise HookError("hook events must follow chapter order at {}/{}".format(hook_id, chapter))
        last_position = position
        record = records.get(hook_id)
        if record is not None and record["chapter"] == chapter:
            raise HookError(
                "hook {} has more than one event in {}".format(hook_id, chapter)
            )

        fact = facts.get((chapter, hook_id))
        if fact is None:
            raise HookError(
                "hook {} is not recorded in the settlement of {}".format(hook_id, chapter)
            )
        if fact.get("state") != state:
            raise HookError(
                "hook {} state {} disagrees with settlement of {} ({!r})".format(
                    hook_id, state, chapter, fact.get("state")
                )
            )

        if record is None:
            if state != INTRODUCE:
                raise HookError("hook {} must start with introduce".format(hook_id))
            required = event.get("required")
            if not isinstance(required, bool):
                raise HookError("hook {} must declare required".format(hook_id))
            window = _window(event.get("window"), order, hook_id)
            record = {
                "required": required,
                "window": window,
                "state": state,
                "chapter": chapter,
            }
            records[hook_id] = record
        else:
            if state not in _NEXT[record["state"]]:
                raise HookError(
                    "hook {} cannot move {} -> {} in {}".format(
                        hook_id, record["state"], state, chapter
                    )
                )
            if event.get("required") is not None and event["required"] != record["required"]:
                raise HookError("hook {} required flag changed in {}".format(hook_id, chapter))
            if event.get("window") is not None:
                if _window(event["window"], order, hook_id) != record["window"]:
                    raise HookError("hook {} window changed in {}".format(hook_id, chapter))
            record["state"] = state
            record["chapter"] = chapter

        if fact.get("required") is not None and fact["required"] != record["required"]:
            raise HookError(
                "hook {} required flag disagrees with settlement of {}".format(hook_id, chapter)
            )
        if fact.get("window") is not None:
            if _window(fact["window"], order, hook_id) != record["window"]:
                raise HookError(
                    "hook {} window disagrees with settlement of {}".format(hook_id, chapter)
                )
        if record["required"] and state == RETIRE:
            raise HookError("required hook {} cannot retire in {}".format(hook_id, chapter))
        if state == PAYOFF and not (record["window"][0] <= position <= record["window"][1]):
            raise HookError(
                "hook {} pays off in {} outside its window {}".format(hook_id, chapter, list(record["window"]))
            )

        if _normalize(quote) not in _chapter_text(root, chapter, bodies):
            raise HookError(
                "hook {} quote not found in the body of {}".format(hook_id, chapter)
            )
        facts.pop((chapter, hook_id))

    if facts:
        chapter, hook_id = sorted(facts)[0]
        raise HookError(
            "hook {} recorded in the settlement of {} is missing from the hook events".format(
                hook_id, chapter
            )
        )

    if closing:
        end_position = len(chapters) - 1
        for hook_id in sorted(records):
            record = records[hook_id]
            if record["required"] and record["state"] != PAYOFF:
                raise HookError(
                    "required hook {} is not paid off at closing (state {})".format(
                        hook_id, record["state"]
                    )
                )
            if record["state"] not in _TERMINAL and record["window"][1] < end_position:
                raise HookError(
                    "hook {} missed its payoff window {} by closing".format(
                        hook_id, list(record["window"])
                    )
                )
    return None
