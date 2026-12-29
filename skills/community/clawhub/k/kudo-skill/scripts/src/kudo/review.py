"""The commands of the AI review: prepare says what comes next, and report builds the report."""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from kudo.assessment import STEPS, Assessment, Task
from kudo.command import agent, kudo
from kudo.evidence import Evidence, check_commands
from kudo.folders import write_private
from kudo.intake import InputError
from kudo.report import HOW, Report, approve
from kudo.runner import Stop
from kudo.saved import only_one, open_run

APPROVAL = "approval.json"


@contextmanager
def evidence_of(name: str, folder: str, say: Callable[[str], None]) -> Iterator[Evidence]:
    run, _ = open_run(name, folder, Stop(), say, None)
    if not run.approval.ai_review_allowed:
        raise InputError("The approval does not allow that the client's data goes to the AI service.")
    check_commands(run)
    with only_one(run.results):
        yield Evidence(run)


def prepare(name: str, folder: str, new: bool, model: str, alone: bool, say: Callable[[str], None]) -> int:
    """Checks the answers that are there, and prepares the briefs that come next. alone: one AI does every step."""
    if model and not re.fullmatch(r"[\w.:/@-]{1,80}", model):
        raise InputError("Give the ID of the model after --model, such as claude-opus-5-6.")
    with evidence_of(name, folder, say) as evidence:
        review = Assessment.of(evidence, new)
        review.record_model(model)
        review.record_alone(alone)
        step = review.advance()
        say(f"{review.folder.name} of the run {name}. {STEPS.get(step, 'All answers are complete.')}")
        warn(review, say)
        wrong = [task for task in review.tasks if task.problems]
        if review.tasks:
            show(review.tasks, review.alone, say)
            say(f"Then run again: {kudo('prepare', name, folder=folder)}")
            return 1 if wrong else 0
        again = [one for one, found in review.decisions.items() if found.get("repeat")]
        repeated = {one["issue_id"] for one in evidence.rechecks}
        if wanted := [one for one in again if one in evidence.issues and one not in repeated]:
            say("Optional: the reviewer wants to see these checks again. This contacts the targets:")
            for one in wanted:
                issue = evidence.issues[one]
                say(f"  {one}  {visible(issue['endpoint'])}  {visible(issue['title'])}")
            say(f"  {kudo('recheck', name, *wanted, folder=folder)}")
        say(f"Build the report: {kudo('report', name, folder=folder)}")
        return 0


def warn(review: Assessment, say: Callable[[str], None]) -> None:
    if review.alone:
        say("One AI does every step of this review, so nobody checks the issues independently. The report says so.")
    elif names := review.unlimited():
        more = f" and {len(names) - 10} more" if len(names) > 10 else ""
        say(f"The agents were not limited to their files for {', '.join(names[:10])}{more}.")
        say("In Claude Code, the session is then older than the skill, the folder is not trusted, or the version is")
        say("older than 2.1.295. The user decides: start a new session and let new agents repeat these answers, or go")
        say("on. Then the report says that nobody has checked it. Other programs have no such lock: go on there.")
        say("These would be the tasks:")
        for one in names[:10]:
            say(f"  {task_line(review.folder / 'briefs' / f'{one}.md', review.folder / 'answers' / f'{one}.json')}")
    if files := {file for _, word, file in review.reads() if word == "refused"}:
        say(f"An agent tried to open a file that its brief does not name ({len(files)}). change-log.md has the list.")


def task_line(brief: Path, answer: Path) -> str:
    """With complete paths, because an agent can start in another folder than the user."""
    return f"{brief.absolute()} -> {answer.absolute()}"


def show(tasks: list[Task], alone: bool, say: Callable[[str], None]) -> None:
    fresh, wrong = ([task for task in tasks if bool(task.problems) == bad] for bad in (False, True))
    if fresh:
        many = f"{len(fresh)} briefs need an answer" if len(fresh) > 1 else "1 brief needs an answer"
        who = f"Start the agent {agent(fresh[0].agent)} once for each"
        if alone:
            who = "Carry it out yourself" if len(fresh) == 1 else "Carry them out yourself, one after the other"
        say(f"{many}. {who}. BRIEF -> ANSWER:")
        for task in fresh:
            say(f"  {task_line(task.brief, task.answer)}")
    for task in wrong:
        who = "" if alone else f", agent {agent(task.agent)}"
        say(f"This answer needs a correction: {task.answer.absolute()} (brief {task.brief.absolute()}{who})")
        for problem in task.problems[:20]:
            say(f"    {visible(problem)}")
        if len(task.problems) > 20:
            say(f"    and {len(task.problems) - 20} more")


def visible(text: str) -> str:
    """One line in which a text of a scanned system cannot move the cursor, colour the screen or begin a new line."""
    return "".join(one if one.isprintable() else ascii(one)[1:-1] for one in text)


def report(name: str, folder: str, final: bool, ask: Callable[[str], str], say: Callable[[str], None]) -> int:
    with evidence_of(name, folder, say) as evidence:
        review = Assessment.of(evidence)
        if review.advance():
            raise InputError(f"The review is not complete. Run {kudo('prepare', name, folder=folder)}")
        built, path = Report(review), review.folder / APPROVAL
        saved = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        valid = saved.get("digest") == built.digest() and not built.open_findings()
        approval, old = saved if valid else None, built.outdated
        if final:
            built.save(None)  # so that the engineer sees the present state, also if something is still open
            draft = review.info["draft"]
            review.record_draft(built.digest())
            approval = approve(built, ask, sys.stdin.isatty(), draft)
            write_private(path, json.dumps(approval, indent=1) + "\n")
        built.save(approval)
        review.record_draft(built.digest())
        waiting, rejected = len(built.open_findings()), len(built.rejected)
        more = f" and {rejected} rejected report{'' if rejected == 1 else 's'}" if rejected else ""
        say(f"{len(built.findings)} findings{more}, {waiting} of them not approved yet.")
        if review.corrections:
            many = "1 result" if len(review.corrections) == 1 else f"{len(review.corrections)} results"
            say(f"The logs have lowered {many}. change-log.md says why.")
        if old:
            say(
                f"These decisions in findings.csv no longer count, because the text has changed: {'; '.join(old[:10])}."
            )
            say("The old file is still there, as findings-before-1.csv or with the next number.")
        say(f"Report   {review.folder / 'report.md'}{'' if approval else ' (draft)'}")
        say(f"Approve  {review.folder / 'findings.csv'}")
        if waiting:
            say(HOW)
        elif not approval:
            say("Every finding is approved. For the final report, an engineer runs:")
            say(f"  {kudo('report', name, '--final', folder=folder)}")
        return 0
