"""The commands that an engineer types."""

from __future__ import annotations

import argparse
import functools
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from kudo import __version__
from kudo.approval import ApprovalError
from kudo.command import is_from_ai, network
from kudo.confirm import accept, accept_run, both, confirmed, describe_run, propose, propose_run, run_to_go_on
from kudo.doctor import examine
from kudo.folders import FolderError
from kudo.intake import InputError, Options, UnconfirmedError, prepare, read_path
from kudo.lookup import Dig, Providers, Resolver
from kudo.pack import pack
from kudo.pipeline import STEP_FAILED, WRONG_INPUT, compare_runs, judge_again, resume, scan
from kudo.recheck import recheck
from kudo.redact import KEY_START
from kudo.review import prepare as prepare_review
from kudo.review import report
from kudo.run import Settings
from kudo.runner import Stop
from kudo.services import ApprovedPorts
from kudo.targets import ListError, Scope, decode
from kudo.tools import versions

UNCONFIRMED = 5  # exit code: the list was shown, and waits for the yes of the user
PROVIDER_LIST = Path("/opt/providers/cloud_providers_v3.json")
SAY = functools.partial(print, flush=True)  # each line at once, also into a file


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise InputError(f"{message}. See {self.prog} --help.")


def build_parser() -> argparse.ArgumentParser:
    parser = Parser(
        prog="kudo",
        allow_abbrev=False,
        description="Runs infrastructure scanners on targets that the owner has authorised.",
    )
    parser.add_argument("--version", action="version", version=f"kudo {__version__}")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    approve = commands.add_parser("approve", help="check and confirm the targets, and scan nothing", allow_abbrev=False)
    add_target_options(approve)
    start = commands.add_parser("scan", help="scan the targets and write File A and File B", allow_abbrev=False)
    add_target_options(start)
    start.add_argument("--approved-ports", help="the client's list of ports that may be open")
    start.add_argument("--company-ca", help="certificates of the client's own authority, in PEM format")
    start.add_argument(
        "--zone-export",
        action="append",
        default=[],
        help="a zone file from the client, named after its domain: example.org.zone. Can be repeated",
    )
    start.add_argument("--quick", action="store_true", help="20 important TCP ports instead of all 65,535")
    start.add_argument("--resume", help="continue a run that was stopped or failed, such as LAB-01/R-20261228-01")
    again = commands.add_parser(
        "judge", help="judge the saved files of a run again, and scan nothing", allow_abbrev=False
    )
    again.add_argument("run", help="such as LAB-01/R-20261228-01")
    one_issue = commands.add_parser("recheck", help="repeat the check behind an issue", allow_abbrev=False)
    one_issue.add_argument("run", help="such as LAB-01/R-20261228-01")
    one_issue.add_argument("issue", nargs="+", help="one or several issue IDs from File A, such as A-1234abcd")
    both = commands.add_parser("compare", help="after a retest: what became of the issues", allow_abbrev=False)
    both.add_argument("old", help="the earlier run")
    both.add_argument("new", help="the later run")
    review = commands.add_parser(
        "prepare", help="the AI review: check the answers and prepare the next step", allow_abbrev=False
    )
    review.add_argument("run", help="such as LAB-01/R-20261228-01")
    review.add_argument("--new", action="store_true", help="start another review of this run. The earlier one is kept")
    review.add_argument("--model", default="", help="ID of the AI model that works on it, for the report")
    review.add_argument("--alone", action="store_true", help="one AI does every step, without separate agents")
    result = commands.add_parser("report", help="build the report from a complete review", allow_abbrev=False)
    result.add_argument("run", help="such as LAB-01/R-20261228-01")
    result.add_argument(
        "--final", action="store_true", help="the approved report. Only an engineer at a terminal can do this"
    )
    one_file = commands.add_parser(
        "pack", help="one file for a review without Docker, without the original output", allow_abbrev=False
    )
    one_file.add_argument("run", help="such as LAB-01/R-20261228-01")
    for one in (again, one_issue, both, review, result, one_file):
        one.add_argument("--folder", default="engagements", help="folder for all engagements")
    commands.add_parser(
        "update", help="download the lists of known vulnerabilities and support dates", allow_abbrev=False
    )
    commands.add_parser("doctor", help="check the tools, the network and DNS, and scan nothing", allow_abbrev=False)
    return parser


def add_target_options(parser: argparse.ArgumentParser) -> None:
    add = parser.add_argument
    add("-t", "--targets", help="one target, or several separated by commas")
    add("-f", "--file", help="a file with one target per line, or the CSV with the eight columns")
    add("--exclude", default="", help="addresses, ranges or names to leave out, separated by commas")
    add("--exclude-file", help="a file with one exclusion per line")
    add("--engagement", help="name of the job. Each one has its own folder")
    add("--viewpoint", help="where the scan runs from: external or internal")
    add("--until", help="last day of the approval, such as 2026-12-31. Without it: seven days")
    add("--ai-review", help="whether the client's data may go to the AI service: yes or no")
    add("--delete-after", help="the date agreed with the client for deleting the data")
    add("--approval", help="a saved approval.json, for a run without a person")
    add("--confirm", metavar="CODE", help="the user has said yes to the list with this code. Nobody is at a terminal")
    add("--names-checked", action="store_true", help="the user has checked the addresses of the names")
    add("--folder", default="engagements", help="folder for all engagements")


def listen(stop: Stop) -> None:
    """Ctrl+C ends the scan and still writes both files. Python allows this only in the main thread."""
    if threading.current_thread() is threading.main_thread():
        stop.listen()


def zone_file(path: str) -> tuple[str, str]:
    """The domain, which is the name of the file, and the text."""
    domain, text = re.sub(r"\.(zone|txt|db)$", "", Path(path).name.lower()), decode(read_path(path))
    if re.search(r"\$(INCLUDE|GENERATE)", text, re.I):  # anywhere, because BIND finds it in the middle of a line too
        raise InputError(f"{path} uses $INCLUDE or $GENERATE. Ask for a complete export in one file.")
    return domain, text


def settings_of(args: argparse.Namespace) -> Settings:
    """What the engineer chose for the scan, with the text of every file, so that it cannot change any more."""
    settings = Settings(quick=args.quick, network=network())
    if args.approved_ports:
        settings.approved_ports = decode(read_path(args.approved_ports))
        ApprovedPorts.read(settings.approved_ports)
    if args.company_ca:
        settings.company_ca = decode(read_path(args.company_ca))
        if "-----BEGIN CERTIFICATE-----" not in settings.company_ca:
            raise InputError("The file after --company-ca holds no certificate in PEM format.")
        if KEY_START.search(settings.company_ca):
            raise InputError("The file after --company-ca holds a private key too. Give only the certificates.")
    settings.zone_files = dict(map(zone_file, args.zone_export))
    return settings


def check_zones(settings: Settings, scope: Scope) -> None:
    for domain in settings.zone_files:
        if not any(row.value == domain and row.outcome == "assigned" for row in scope.rows):
            raise InputError(f"There is a zone export for {domain}, but {domain} is not a target.")


def only(parser: argparse.ArgumentParser, args: argparse.Namespace, option: str, reason: str) -> None:
    """For options that stand for a whole earlier command."""
    value = getattr(args, option.strip("-"))
    if vars(args) != vars(parser.parse_args([args.command, "--folder", args.folder, f"{option}={value}"])):
        raise InputError(f"{option} {reason}. Give nothing else.")


def main(
    argv: list[str] | None = None,
    ask: Callable[[str], str] | None = None,
    say: Callable[[str], None] = SAY,
    dns: Resolver | None = None,
    providers: Providers | None = None,
) -> int:
    person, ask = ask is not None or sys.stdin.isatty(), ask or input
    try:
        parser = build_parser()
        args = parser.parse_args(argv)
        dns = dns or Dig()
        providers = Providers.load(PROVIDER_LIST) if providers is None else providers
        if args.command == "update":
            return 0 if versions.update(say) else STEP_FAILED
        if args.command == "doctor":
            return 0 if examine(subprocess.run, dns, say, providers) else STEP_FAILED
        if args.command == "judge":
            return judge_again(args.run, args.folder, say)
        if args.command == "compare":
            return compare_runs(args.old, args.new, args.folder, say)
        if args.command == "prepare":
            return prepare_review(args.run, args.folder, args.new, args.model, args.alone, say)
        if args.command == "pack":
            return pack(args.run, args.folder, say)
        if args.command == "report":
            return report(args.run, args.folder, args.final, ask, say)
        stop = Stop()
        if args.command == "recheck":
            listen(stop)
            return recheck(args.run, args.issue, args.folder, stop, say)
        if args.command == "scan" and args.resume:
            only(parser, args, "--resume", "continues a run with its own targets and options")
            if not person:
                propose_run(args.resume, args.folder, [], say)
                return UNCONFIRMED
            run = run_to_go_on(args.resume, args.folder, say)
            describe_run(run, say)
            if ask(f"Type {run.engagement.name} to go on: ").strip() != run.engagement.name:
                raise InputError("The run was not confirmed. Nothing was scanned.")
            listen(stop)
            return resume(args.resume, args.folder, stop, say)
        if args.confirm is not None:
            only(parser, args, "--confirm", "stands for the list and the options that were shown")
            engagement, data = confirmed(args.confirm, args.command, args.folder)
            if "run" in data:
                name = accept_run(engagement, data, args.folder)
                listen(stop)
                return resume(name, args.folder, stop, say)
            intake, settings = accept(engagement, data, say)
        else:
            if args.approval and is_from_ai():
                raise InputError(
                    "An AI has started this command, and a saved approval is for scans that start without one. Leave"
                    " --approval out, show the user the list, and use the code."
                )
            settings = settings_of(args) if args.command == "scan" else Settings(network=network())
            chosen = {name: value for name, value in vars(args).items() if name in Options.__annotations__}
            lines: list[str] = []
            try:
                intake = prepare(Options(**chosen), ask, both(lines, say), dns, providers, person)
            except UnconfirmedError as asked:
                check_zones(settings, asked.intake.scope)
                propose(asked, settings, args.command, args.folder, lines, say)
                return UNCONFIRMED
            check_zones(settings, intake.scope)
        if args.command == "approve":
            return 0
        listen(stop)
        return scan(intake, settings, stop, say)
    except (InputError, ListError, ApprovalError, FolderError) as error:
        say(f"kudo stopped: {error}")
        return WRONG_INPUT
    except EOFError:
        say("kudo stopped: there is nobody to answer. Use --approval with a saved approval.")
        return WRONG_INPUT


if __name__ == "__main__":
    sys.exit(main())
