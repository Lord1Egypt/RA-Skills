"""Bounded supervisor. No eval, model-selected commands, or implicit authorization."""

import json
from pathlib import Path
import threading
from types import SimpleNamespace


def review(value, rules):
    if not isinstance(value, dict) or not value:
        return "请提交非空 JSON 对象"
    for key, rule in rules.items():
        item = value
        for part in key.split("."):
            if not isinstance(item, dict) or part not in item:
                return "缺少字段 " + key
            item = item[part]
        if "equals" in rule:
            if type(item) is not type(rule["equals"]) or item != rule["equals"]:
                return key + " 应为 " + json.dumps(rule["equals"], ensure_ascii=False)
        else:
            if (
                not isinstance(item, str)
                or not item.strip()
                or len(item) > rule["max_chars"]
            ):
                return f"{key} 应为非空文本，最多 {rule['max_chars']} 字"
            for token in rule.get("contains", []):
                if token not in item:
                    return key + " 需要包含 " + token
    return None


def supervise(c, db, home, a):
    require = c.require
    spec = json.loads(a.policy.read_text(encoding="utf-8-sig"))
    require(
        isinstance(spec, dict) and set(spec) == {"answers", "checks"},
        "Expected answers and checks",
    )
    answers, rules = spec["answers"], spec["checks"]
    require(
        isinstance(answers, dict)
        and all(
            k.strip() and isinstance(v, str) and v.strip() and len(v) <= 2000
            for k, v in answers.items()
        ),
        "Invalid answers",
    )
    require(isinstance(rules, dict) and rules, "Checks required")
    for k, r in rules.items():
        require(
            all(x.strip() for x in k.split(".")) and isinstance(r, dict),
            "Invalid field",
        )
        if set(r) == {"equals"}:
            require(
                type(r["equals"]) in (int, str, bool) and str(r["equals"]).strip(),
                "Expected nonempty scalar",
            )
        else:
            require(
                set(r) <= {"max_chars", "contains"}
                and type(r.get("max_chars")) is int
                and 1 <= r["max_chars"] <= 4000
                and isinstance(r.get("contains", []), list)
                and all(
                    isinstance(t, str) and t.strip() for t in r.get("contains", [])
                ),
                "Invalid text check",
            )
    require(1 <= a.limit, "Use a positive launch limit")
    first = c.job(db, a.id)
    require(not first["peer"], "Separate peer review requires manual mode")
    if first["agent"] in c.REAL:
        require(
            a.live == first["agent"] and a.live in c.REAL and a.exe,
            "Explicit matching live CLI required",
        )
        detected = c.discover()[a.live]["path"]
        require(
            detected
            and Path(a.exe).is_absolute()
            and Path(a.exe).resolve() == Path(detected).resolve()
            and not c.re.search(r'[&|<>^%!"\r\n]', a.exe),
            "Verify CLI path",
        )
        a.exe = str(Path(a.exe).resolve())
    else:
        require(not a.live, "Mock only")
    a.only = a.id
    c.options.prepare(db, home, a, first, a.live or "mock")
    a.zero_cost = True
    launches = 0

    def pause(reason):
        c.log(db, a.id, "paused", reason)
        db.commit()
        c.say(dict(state="paused", reason=reason, launches=launches))

    while True:
        db.execute("BEGIN IMMEDIATE")
        j = c.job(db, a.id)
        state = j["state"]
        if state == "accepted":
            db.commit()
            c.say(dict(state=state, launches=launches, retries=j["retries"]))
            return
        if state == "review":
            raw = c.read_verified(home, j)
            try:
                reason = review(json.loads(raw), rules)
            except json.JSONDecodeError:
                reason = "请按要求交付有效 JSON 对象"
            if not reason:
                c.control(
                    db,
                    home,
                    SimpleNamespace(
                        command="approve",
                        id=a.id,
                        hash=j["hash"],
                        text="自动验收通过，文件哈希及字段已检查："
                        + ", ".join(rules)[:400],
                    ),
                )
                db.commit()
                continue
        elif state == "waiting":
            answer = answers.get(j["note"].strip())
            if not answer:
                return pause("未匹配预设答复，保留问题")
        elif state == "failed" and j["note"] in (
            "ValueError: Missing required text",
            "ValueError: Expected JSON object",
        ):
            reason = j["note"]
        elif state != "queued":
            return pause("停止于 " + state + "，不自动重试")
        mode, allowed, used = db.execute("SELECT * FROM policy").fetchone()
        if launches >= a.limit or (a.live and c.budget.blocked(db, a.id)):
            return pause("启动次数已达上限")
        if state == "waiting":
            ref = db.execute(
                "select max(seq) from events where id=? and kind='waiting'", (a.id,)
            ).fetchone()[0]
            c.control(
                db,
                home,
                SimpleNamespace(command="answer", id=a.id, ref=ref, text=answer),
            )
        elif state in ("review", "failed"):
            if j["retries"] >= c.MODES[mode][1]:
                return pause("返工次数已达上限：" + reason)
            c.retry(db, j, "自动审查未通过：" + reason)
        db.commit()
        a.claimed = threading.Event()
        c.worker(home, a)
        if not a.claimed.is_set():
            return pause("依赖未满足、并发占用或额度不足")
        launches += 1
