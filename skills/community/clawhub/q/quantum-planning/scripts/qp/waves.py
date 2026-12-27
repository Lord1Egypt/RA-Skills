from datetime import datetime, timedelta

from qp.store import FINDING_KINDS, KEY, PlanError, now, require

from qp import build
from qp import claims
from qp import types
from qp import views

MAX_WAVES = 3
MAX_PROBES = 3
WAVE_MINUTES = 45


def wave_expired(wave):
    return now() >= datetime.fromisoformat(wave["opened_at"]) + timedelta(minutes=WAVE_MINUTES)


def wave_exhausted(wave):
    return len(wave["probes"]) >= MAX_PROBES or wave_expired(wave)


def unrecorded_probes(wave):
    return [probe for probe in wave["probes"] if "evidence" not in probe]


def open_wave(plan, data):
    require(plan["phase"] == "exploration", "Waves require an ODD plan in exploration.", "wrong_phase")
    if plan["waves"]:
        require("decision" in plan["waves"][-1], "Close the current wave first.", "wrong_phase")
    require(len(plan["waves"]) < MAX_WAVES, "Ask the user how to proceed or promote to SDD.", "escalate")
    wave = {
        "number": len(plan["waves"]) + 1, "opened_at": now().isoformat(), "probes": [],
        "hypothesis": types.string(data.get("hypothesis"), "hypothesis"),
        "criterion": types.string(data.get("criterion"), "observable confirmation or rejection criterion"),
    }
    claims.ensure_coordinator(plan)
    plan["waves"].append(wave)
    return {"wave": wave}, True


USER_GATE = ("A user must approve this step. Send it only when the user approved it or the brief explicitly "
             "authorizes approvals; otherwise stop and report the pending gate.")
ESCALATE_HINT = ('Escalating needs the user: ask how to proceed. With their approval, send the escalate revise with '
                 '"hard": ["requested-spec"], plus any other hard signal that applies, and their decision as "reason"; '
                 'the plan becomes a gated SDD plan at requirements.')


def wave_budget(plan):
    """How many more waves exploration accepts; once none remain, how to escalate, and after a kept wave the
    escalation it also offers, for evidence that supports no task. Every view of the state carries it, refusals
    included."""
    if plan["phase"] != "exploration":
        return {}
    remaining = MAX_WAVES - len(plan["waves"])
    budget = {"waves_remaining": remaining}
    if remaining == 0 and "decision" in plan["waves"][-1]:
        budget["hint"] = ESCALATE_HINT
    if remaining == 0 and plan["waves"][-1].get("decision") == "keep":
        budget["commands"] = {"escalate": {"command": "revise", "request": {"key": plan["key"], "hard": None,
                                                                            "reason": None}}}
    return budget


def active_wave(plan):
    require(plan["phase"] == "exploration" and plan["waves"] and "decision" not in plan["waves"][-1],
            "There is no open wave.", "wrong_phase")
    return plan["waves"][-1]


def probe_wave(plan, data):
    wave = active_wave(plan)
    if "probe_id" in data:
        number = data["probe_id"]
        require(type(number) is int and 1 <= number <= len(wave["probes"]), "Unknown probe.", "not_found")
        probe = wave["probes"][number - 1]
        require("evidence" not in probe, "This probe already has evidence.")
        probe["evidence"] = types.string(data.get("evidence"), "probe evidence")
    else:
        require(len(wave["probes"]) < MAX_PROBES and not wave_expired(wave),
                "Close the wave with evidence and a decision.", "budget_exceeded")
        number = len(wave["probes"]) + 1
        wave["probes"].append({"id": number, "probe": types.string(data.get("probe"), "probe")})
    claims.ensure_coordinator(plan)
    return {"probe_id": number, "remaining": MAX_PROBES - len(wave["probes"])}, True


def close_wave(plan, data):
    wave = active_wave(plan)
    evidence = types.string(data.get("evidence"), "wave evidence")
    decision = types.choice(data.get("decision"), {"keep", "kill", "pivot"}, "decision")
    require(all("evidence" in probe for probe in wave["probes"]),
            "Record the outcome of each reserved probe, including failed or interrupted probes.")
    claims.ensure_coordinator(plan)
    wave.update(decision=decision, evidence=evidence, closed_at=now().isoformat())
    build.audit(plan, "wave-close", f"Wave {wave['number']} {decision}")
    result = {"wave": wave, **wave_budget(plan)}
    remaining = result["waves_remaining"]
    if remaining == 0 and decision == "keep":
        # A kept last wave either converges to tasks or, without actionable work, escalates like a killed one.
        result["hint"] = ("No waves remain. Send next_request (converge) with the tasks the kept evidence supports. "
                          "If it supports none, escalate with commands.escalate. " + ESCALATE_HINT)
    elif remaining == 0:
        result["hint"] = "No waves remain. Escalate with next_request. " + ESCALATE_HINT
    return result, True


def converge(plan, data):
    require(plan["phase"] == "exploration", "Only an exploring ODD plan can converge.", "wrong_phase")
    require(not plan["waves"] or "decision" in plan["waves"][-1],
            "Close the current wave with evidence first.", "wrong_phase")
    # Spent waves without a kept one leave no evidence for tasks: the user decides through the escalation (odd.md).
    require(len(plan["waves"]) < MAX_WAVES or plan["waves"][-1]["decision"] == "keep",
            "No waves remain and the last wave was not kept, so nothing supports tasks yet: stop and ask the user.",
            "escalate", next_request={"command": "revise", "request": {"key": plan["key"], "hard": None, "reason": None}},
            user_gate={"action": "escalate", "rule": USER_GATE}, waves_remaining=0, hint=ESCALATE_HINT)
    evidence = types.string(data.get("evidence"), "convergence evidence")
    tasks = build.build_tasks(data.get("tasks"), plan["tasks"])
    require(tasks, "Converge to at least one actionable task.")
    plan["tasks"] = tasks
    plan["phase"] = "ready"
    build.audit(plan, "converge", evidence)
    return {**views.progress_result(plan), **views.pending_warnings(plan)}, True
