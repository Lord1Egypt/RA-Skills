"""List or replay synthetic tutoring scenarios, sequentially, with Codex CLI.

Collects responses for review. It never grades its own transcripts.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_release import NAME, portable_text, runtime_files

VARIANTS = ("current", "baseline", "none", "portable")
CODEX = os.environ.get("CODEX_BIN") or shutil.which("codex") or "codex"
MODEL = os.environ.get("CODEX_EVAL_MODEL")


def load_cases():
    def read(filename):
        return json.loads((HERE / filename).read_text(encoding="utf-8"))

    rows = read("evals.json")["evals"] + read("conversations.json") + read("edge-cases.json")
    for i, query in enumerate(read("triggers.json"), 1):
        rows.append({"id": f"trigger-{i:02}", "category": "trigger",
                     "prompt": query["query"], "split": query["split"],
                     "should_trigger": query["should_trigger"]})
    return rows


def install(folder, variant, probe):
    """Use a temporary project. Never install to a profile or change branches."""
    if variant in ("none", "portable"):
        return
    dest = folder / ".agents" / "skills" / NAME
    dest.mkdir(parents=True)
    if variant == "baseline":
        baseline = subprocess.check_output(
            ["git", "rev-list", "--max-parents=0", "HEAD"], cwd=ROOT, text=True
        ).strip()
        for rel in ("SKILL.md", "agents/openai.yaml"):
            path = dest / rel
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(subprocess.check_output(
                ["git", "show", f"{baseline}:{rel}"], cwd=ROOT
            ))
    else:
        for source in runtime_files():
            path = dest / source.relative_to(ROOT)
            path.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, path)
    if probe:
        # An inert marker in the temporary body identifies this particular copy.
        # Discovery metadata, user prompt and expected response stay unchanged.
        entry = dest / "SKILL.md"
        title = "# Adaptive Tutor"
        text = entry.read_text(encoding="utf-8")
        if title not in text:
            raise ValueError("Missing skill heading for trigger test")
        entry.write_text(text.replace(title, f"{title}\n<!-- {probe} -->", 1),
                         encoding="utf-8", newline="\n")


def assemble_prompt(row, history, turn, variant):
    parts = []
    if variant == "portable":
        parts.append(portable_text())
    elif variant != "none" and row["category"] != "trigger":
        parts.append(f"Read .agents/skills/{NAME}/SKILL.md and use it for the learner's request.")
    for rel in row.get("files", []):
        path = (ROOT / rel).resolve()
        if not path.is_relative_to(HERE / "fixtures"):
            raise ValueError(f"Unexpected fixture: {rel}")
        parts.append(f"Study material ({path.name})\n{path.read_text(encoding='utf-8')}")
    if history:
        previous = [history[-1]] if turn.get("restart_from_last_reply") else history
        parts.append("Previous exchange\n" + "\n".join(previous))
    parts.append(turn["prompt"])
    return "\n\n".join(parts)


def run_turn(work, prompt, probe):
    args = [CODEX, "exec", "--ephemeral", "--ignore-user-config",
            "--skip-git-repo-check", "--disable", "apps", "--sandbox", "read-only",
            "--color", "never", "--json", "-c", 'model_reasoning_effort="low"', "-"]
    if MODEL:
        args[-1:-1] = ["--model", MODEL]
    if sys.platform == "win32" and os.environ.get("CODEX_EVAL_WINDOWS_SANDBOX"):
        backend = os.environ["CODEX_EVAL_WINDOWS_SANDBOX"]
        if backend not in ("elevated", "unelevated"):
            raise ValueError("Choose a configured Windows sandbox backend")
        args[1:1] = ["-c", f'windows.sandbox="{backend}"']
    start = monotonic()
    proc = subprocess.run(args, cwd=work, input=prompt.encode(), capture_output=True, timeout=240)
    messages = []
    marker_read = False
    resource_reads = set()
    usage = None
    for raw in proc.stdout.splitlines():
        event = json.loads(raw)
        if event["type"] == "turn.completed":
            usage = event.get("usage", {})
        if event["type"] != "item.completed":
            continue
        item = event["item"]
        if item["type"] == "agent_message":
            messages.append(item["text"])
        if item["type"] == "command_execution" and item.get("exit_code") == 0:
            output = item.get("aggregated_output") or ""
            marker_read |= bool(probe and probe in output)
            if f"name: {NAME}" in output and "# Adaptive Tutor" in output:
                resource_reads.add("SKILL.md")
            for ref in (ROOT / "references").glob("*.md"):
                heading, lead = ref.read_text(encoding="utf-8").split("\n\n", 1)
                if heading in output and lead[:60] in output:
                    resource_reads.add(ref.name)
    if proc.returncode or usage is None or not messages:
        raise RuntimeError("No completed Codex response. Check CLI version, login and service availability.")
    result = {"messages": messages, "usage": usage, "seconds": round(monotonic() - start, 1)}
    result["observed_reads"] = sorted(resource_reads)
    if probe:
        result["load_evidence"] = "marker-read" if marker_read else "unobserved"
        if not marker_read and "SKILL.md" in resource_reads:
            result["load_evidence"] = "body-read-copy-uncertain"
    return result


def replay(row, variant):
    probe = ""
    if row["category"] == "trigger" and variant in ("baseline", "current"):
        probe = f"ALS-{secrets.token_hex(8)}"
    with tempfile.TemporaryDirectory(prefix="als-eval-") as tmp:
        work = Path(tmp)
        install(work, variant, probe)
        history = []
        turns = []
        for turn in [row, *row.get("turns", [])]:
            prompt = assemble_prompt(row, history, turn, variant)
            result = run_turn(work, prompt, probe)
            turns.append(result)
            if turn.get("restart_from_last_reply"):
                history = history[-1:]
            history.extend(["Learner: " + turn["prompt"], "Tutor: " + result["messages"][-1]])
    return {"id": row["id"], "variant": variant, "turns": turns}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+", help="IDs to run in the given order")
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=["current"])
    parser.add_argument("--run", action="store_true", help="send prompts to a model using account quota")
    parser.add_argument("--out", type=Path, help="new JSONL report path, outside the skill or under dist/")
    args = parser.parse_args()
    by_id = {case["id"]: case for case in load_cases()}
    if args.ids and set(args.ids) - by_id.keys():
        parser.error("unknown ID, use the no-argument listing")
    if (args.ids and len(args.ids) != len(set(args.ids))) or len(set(args.variants)) != len(args.variants):
        parser.error("duplicate ID or variant, use a separate report for each repeat")
    rows = [by_id[key] for key in (args.ids or by_id)]
    jobs = [(r, v) for r in rows for v in args.variants
            if r["category"] != "trigger" or v in ("current", "baseline")]
    calls = sum(1 + len(r.get("turns", [])) for r, _ in jobs)
    print(f"{len(jobs)} cases, {calls} sequential model calls", flush=True)
    if not jobs:
        parser.error("trigger tests require current or baseline")
    if not args.run:
        for row, variant in jobs:
            print(row["id"], variant, row["prompt"])
        return
    if not args.out:
        parser.error("--run requires --out")
    report = args.out.resolve()
    if report.is_relative_to(ROOT) and not report.is_relative_to(ROOT / "dist"):
        parser.error("keep generated logs under dist/ or outside the repository")
    if report.exists():
        parser.error("choose a new report filename")
    if report.parent == ROOT / "dist":
        report.parent.mkdir(exist_ok=True)
    # Fail before spending quota if a source archive or shallow clone lacks the baseline.
    if "baseline" in args.variants:
        with tempfile.TemporaryDirectory(prefix="als-baseline-") as tmp:
            install(Path(tmp), "baseline", "")
    version = subprocess.check_output([CODEX, "--version"], text=True).strip()
    with report.open("x", encoding="utf-8") as stream:
        for row, variant in jobs:
            print(f"{row['id']} {variant}", flush=True)
            result = replay(row, variant)
            record = {"client": version, "model": MODEL or "CLI default", **result}
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            stream.flush()


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
