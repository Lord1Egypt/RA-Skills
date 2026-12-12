"""Run the checked-in Blender Task JSONL modeling and crash-resume fixtures."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="dcc-cua source checkout")
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new report directory")
    args = parser.parse_args()

    runner = args.repo / "scripts" / "test_blender_workflows.py"
    for path in (runner, args.binary, args.blender):
        if not path.is_file():
            parser.error(f"file does not exist: {path}")
    args.output.mkdir(parents=True, exist_ok=False)
    command = [
        sys.executable, "-B", str(runner.resolve()),
        "--binary", str(args.binary.resolve()), "--blender", str(args.blender.resolve()),
        "--entry", "task-jsonl", "--response-projection", "structured_only",
    ]
    for flag, report in (
        ("--terminal-snapshot", "modeling.json"),
        ("--checkpoint-resume", "resume.json"),
    ):
        subprocess.run([*command, flag, "--report", str(args.output.resolve() / report)], check=True)


if __name__ == "__main__":
    main()
