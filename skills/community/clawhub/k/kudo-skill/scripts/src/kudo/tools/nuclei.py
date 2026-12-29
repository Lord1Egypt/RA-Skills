"""Known vulnerabilities, visible admin pages, readable files."""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from itertools import islice, takewhile
from pathlib import Path
from urllib.parse import urlsplit

from kudo.attempts import Attempt
from kudo.facts import Facts
from kudo.names import is_website
from kudo.results import INCONCLUSIVE, PARTIAL, Endpoint, Results
from kudo.run import Run, SavedCommand, commands_of, failed, lines_of, rows, text_of
from kudo.targets import MAX_RANGE, Scope, Sites
from kudo.tools import nerva, nmap
from kudo.tools.testssl import WITH_TLS

NAME = "nuclei"
NEEDS = ("nmap", "nerva")  # if one of these steps finds something new, this one is done again
VERSION = "3.11.1"
TEMPLATES = Path("/opt/nuclei-templates")
PROFILE = "/opt/kudo/config/nuclei-readonly.yml"
KNOWN = Path("/opt/kudo/config/nuclei-known-exploited.txt")  # checks for holes that attackers use. The log has no tags
SITE_LIMIT, SERVICE_LIMIT, PORT_LIMIT = 3_600, 3_600, 600  # seconds
BLOCKED = ("202", "403", "405", "406", "418", "429", "503")  # how firewalls refuse. 202 is a question for the browser
MOST_MATCHES = 300  # of one website. More of them come from a trap for scanners
LONGEST_ANSWER = 20_000  # bytes of each answer that Nuclei saves
# Nmap's name of a service: the tag of its checks, and the port that these checks use without being told
SERVICES = {
    "redis": ("redis", 6379), "mongodb": ("mongodb", 27017), "mongod": ("mongodb", 27017), "mysql": ("mysql", 3306),
    "postgresql": ("postgresql", 5432), "memcached": ("memcached", 11211), "memcache": ("memcached", 11211),
    "ms-sql-s": ("mssql", 1433), "oracle-tns": ("oracle", 1521), "cassandra": ("cassandra", 9042),
    "cassandra-native": ("cassandra", 9042), "docker": ("docker", 2375), "zookeeper": ("zookeeper", 2181),
    "kafka": ("kafka", 9092), "amqp": ("rabbitmq", 5672), "mqtt": ("mqtt", 1883), "vnc": ("vnc", 5900),
    "ms-wbt-server": ("rdp", 3389), "ldap": ("ldap", 389), "rsync": ("rsync", 873), "ajp13": ("ajp", 8009),
    "X11": ("x11", 6000), "ftp": ("ftp", 21), "ssh": ("ssh", 22), "smtp": ("smtp", 25), "telnet": ("telnet", 23),
    "imap": ("imap", 143), "pop3": ("pop3", 110), "microsoft-ds": ("smb", 445), "netbios-ssn": ("smb", 445),
}  # fmt: skip
DATABASES = {
    "redis",
    "mongodb",
    "mysql",
    "postgresql",
    "memcached",
    "mssql",
    "oracle",
    "cassandra",
    "zookeeper",
    "kafka",
    "rabbitmq",
    "elasticsearch",
    "couchdb",
    "influxdb",
    "clickhouse",
    "neo4j",
    "tidb",
    "mqtt",
    "rocketmq",
}
# Templates whose name says more than their folder. An empty text: a match only tells what is there
BY_NAME = {
    "ssh-cbc-mode-ciphers": "SSH.CIPHER",
    "ssh-weak-algo-supported": "SSH.CIPHER",
    "ssh-weak-mac-algo": "SSH.MAC",
    "ssh-weakkey-exchange-algo": "SSH.KEX",
    "ssh-weak-public-key": "SSH.KEYSIZE",
    "eol-openssh-debian": "SVC.SUPPORT",
    "smb-anonymous-access": "SVC.SHARE",
    "mysql-native-password": "",
    "tidb-native-password": "",
}
# Several checks look for these files, and all of them mean the same problem
SAME_FILE = re.compile(r"/\.env|/\.git/|/\.svn/|/\.DS_Store|phpinfo|/info\.php")
FILE_TITLES = {
    "/.env": "A settings file (.env) can be read without a login",
    "/.git/": "The source code folder (.git) can be read without a login",
    "/.svn/": "The source code folder (.svn) can be read without a login",
    "/.DS_Store": "A list of files (.DS_Store) can be read without a login",
    "phpinfo": "A page with the settings of PHP can be read without a login",
    "/info.php": "A page with the settings of PHP can be read without a login",
}
LITTLE = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N"  # a file that tells only a little
WANTS_LOGIN = re.compile(r"(?i)NOAUTH|WRONGPASS|authentication (?:is )?required|access denied")
# What these checks read out is a version or a name
OPEN_RESULTS = ("http/technologies/", "ssl/", "network/detection/", "javascript/detection/")
OPEN_RESULTS += ("javascript/enumeration/", "network/enumeration/")
STATUS_CHECKS = ("network/misconfig/", "network/exposures/", "javascript/misconfiguration/", *OPEN_RESULTS)


# --- which sites and services are tested


def web_ports(run: Run, attempt: Attempt, hosts: dict[str, nmap.Host]) -> list[tuple[str, int, str]]:
    """Every port with a website. A port without a known service is asked, because Nmap misses some websites."""
    found, unknown = [], []
    for host in hosts.values():
        for port in host.open("tcp"):
            if port.named and is_website(port.name):
                found.append((host.address, port.number, "https" if port.tls or WITH_TLS.match(port.name) else "http"))
            elif not port.named and port.number not in nmap.PRINTERS:
                unknown.append((host.address, port.number))

    def ask(place: tuple[str, int]) -> None:
        for scheme in ("https", "http"):
            name = f"probe-{place[0].replace(':', '_')}-{place[1]}-{scheme}"
            about = {"address": place[0], "port": str(place[1]), "scheme": scheme}
            if status_of(run, attempt, name, url_of(Endpoint(*place), scheme), about) != "000":
                found.append((*place, scheme))
                return

    run.parallel(ask, unknown, workers=8)
    return sorted(found)


def url_of(endpoint: Endpoint, scheme: str) -> str:
    host = endpoint.name or (f"[{endpoint.address}]" if ":" in endpoint.address else endpoint.address)
    usual = (scheme, endpoint.port) in (("http", 80), ("https", 443))
    return f"{scheme}://{host}" + ("" if usual else f":{endpoint.port}")


def status_of(run: Run, attempt: Attempt, name: str, url: str, about: dict[str, str]) -> str:
    """The HTTP status of a page. Its content is not read."""
    parts, address = urlsplit(url), about["address"]
    port = parts.port or (443 if parts.scheme == "https" else 80)
    pin = ["--resolve", f"{parts.hostname}:{port}:{f'[{address}]' if ':' in address else address}"]
    pin = pin if about.get("name") else []  # an address leads only to itself, and curl cannot pin an IPv6 one
    argv = ["curl", "-sk", "-m", "15", "-o", "/dev/null", "-w", "%{http_code}", *pin, url]
    result = run.command(attempt, name, argv, 30, about=about)
    return text_of(result.stdout).strip()[:3] or "000"


def base(attempt: Attempt) -> list[str]:
    return [
        "nuclei",
        "-duc",
        "-no-stdin",
        "-ni",
        "-nc",
        "-ts",
        "-ud",
        str(TEMPLATES),
        "-profile",
        PROFILE,
        "-r",
        "resolvers.txt",
        "-eh",
        "exclude.txt",
        "-dc",
        "-retries",
        "1",
        "-stats",
        "-sj",
        "-si",
        "30",
        "-hps",
        "-jsonl",
        "-rss",
        str(LONGEST_ANSWER),
    ]


def starter(run: Run, attempt: Attempt) -> Callable[[str, list[str], float, dict[str, str]], None]:
    """Prepares the folder of Nuclei. Returns the function that starts it."""
    home = attempt.restricted / "home"
    (home / "nuclei").mkdir(parents=True, mode=0o700)
    if (TEMPLATES / ".nuclei-ignore").is_file():
        shutil.copy(TEMPLATES / ".nuclei-ignore", home / "nuclei")
    attempt.write(KNOWN.name, KNOWN.read_text(encoding="utf-8") if KNOWN.is_file() else "")
    env = {"XDG_CONFIG_HOME": str(home.absolute())}
    servers = re.findall(r"^nameserver\s+([0-9.]+)\s*$", Path("/etc/resolv.conf").read_text(encoding="utf-8"), re.M)
    attempt.write("resolvers.txt", "".join(f"{server}:53\n" for server in servers))
    attempt.write("exclude.txt", "".join(f"{network}\n" for network in exclusions(run.scope)))

    def nuclei(name: str, options: list[str], limit: float, about: dict[str, str]) -> None:
        argv = [*base(attempt), *options, "-o", f"{name}.jsonl", "-tlog", f"{name}.trace"]
        # Nuclei takes the first address of a name, so each run gets a hosts file with the one that it is meant to test
        hosts_file = attempt.write(f"{name}.hosts", run.hosts_for(about.get("name", ""), about.get("address", "")))
        more = {**env, "HOSTS_PATH": str(hosts_file.absolute())}
        run.command(attempt, name, argv, limit, about=about, env=more, cwd=attempt.restricted, log_stdout=False)

    return nuclei


def exclusions(scope: Scope) -> list[str]:
    """Without the ranges that are larger than any target: Nuclei writes every address of a range into its memory, and
    such a range leaves a whole target out or nothing of it, so kudo has dealt with it already. This file is only the
    second barrier. The first one is in the image: every check stays on the host that it was started for."""
    return [str(network) for network in scope.exclusions if network.num_addresses <= MAX_RANGE]


def check_again(run: Run, row: dict) -> None:
    """One check at one place. row: the match that Nuclei reported."""
    template, scheme = str(row.get("template-id", "")), urlsplit(str(row.get("matched-at", ""))).scheme
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]{0,200}", template):
        raise ValueError(f"this is not the name of a check: {template[:80]!r}")
    place, attempt = run.only, run.attempt(NAME, bad)
    about = {"address": place.address, "port": str(place.port), "name": place.name}
    if scheme in ("http", "https"):
        options = ["-type", "http,ssl", "-id", template, "-u", url_of(place, scheme)]
        starter(run, attempt)("web-again", options, PORT_LIMIT, {**about, "scheme": scheme})
    else:
        options = ["-type", "tcp,javascript", "-id", template, "-u", f"{place.address}:{place.port}"]
        starter(run, attempt)("port-again", options, PORT_LIMIT, about)
    run.finish(attempt, VERSION)


def got_answer(folder: Path, place: Endpoint) -> bool:
    """Whether a single check that is repeated reached its place."""
    good = [command for command in commands_of(folder) if not failed(command)]
    asked = {(host, str(place.port)) for host in (place.address, place.name)}
    rows_of_trace = [row for command in good for _, _, row in rows(file_of(command, "trace"))]
    return any(row.get("error") == "none" and place_of(str(row.get("address", ""))) in asked for row in rows_of_trace)


def bad(command: SavedCommand) -> bool:
    """curl reports a port without a website as an error, and that is a result too."""
    return failed(command) if command.name.startswith(("web-", "services", "port-")) else command.outcome != "finished"


def collect(run: Run) -> None:
    hosts = nmap.read(run.attempts(nmap.NAME), run.scope.addresses())
    if all(host.status["tcp"] == "missing" for host in hosts.values()):
        run.skip(NAME, "The port scan has no result, so there is nothing to test.", "incomplete")
        return
    if not any(any(host.open("tcp")) for host in hosts.values()):
        run.skip(NAME, "No open port was found.")
        return
    attempt, names = run.attempt(NAME, bad), Sites(run.scope)
    nuclei = starter(run, attempt)
    sites = [
        (Endpoint(address, port, name=name), scheme)
        for address, port, scheme in web_ports(run, attempt, hosts)
        for name in names.of(address)
    ]

    def site(entry: tuple[Endpoint, str]) -> None:
        endpoint, scheme = entry
        url, about = (
            url_of(endpoint, scheme),
            {"address": endpoint.address, "port": str(endpoint.port), "name": endpoint.name, "scheme": scheme},
        )
        slug = re.sub(
            r"[^A-Za-z0-9.-]", "_", f"{scheme}_{endpoint.name or endpoint.address}_{endpoint.address}_{endpoint.port}"
        )
        if f"web-{slug}" not in attempt.taken_over:  # an old status says nothing about a new scan
            run.give_back(attempt, [f"before-{slug}", f"after-{slug}"])
        status_of(run, attempt, f"before-{slug}", url, about)
        nuclei(f"web-{slug}", ["-rl", "75", "-c", "25", "-type", "http,ssl", "-u", url], SITE_LIMIT, about)
        status_of(run, attempt, f"after-{slug}", url, about)

    run.parallel(site, sites, workers=4)
    services = sorted({host.address for host in hosts.values() if any(host.open("tcp")) and ":" not in host.address})
    if services:
        attempt.write("service-hosts.txt", "".join(f"{address}\n" for address in services))
        nuclei(
            "services",
            ["-rl", "300", "-c", "50", "-type", "tcp,javascript", "-l", "service-hosts.txt"],
            SERVICE_LIMIT,
            {},
        )
    labels = nerva.labels(run)
    for host in hosts.values():
        for port in host.open("tcp"):
            label = labels.get((host.address, port.number))
            tag, usual = SERVICES.get(label.name if label else port.name if port.named else "", ("", 0))
            if tag and port.number != usual and ":" not in host.address:
                nuclei(
                    f"port-{host.address}-{port.number}",
                    ["-type", "tcp,javascript", "-tags", tag, "-u", f"{host.address}:{port.number}"],
                    PORT_LIMIT,
                    {"address": host.address, "port": str(port.number)},
                )
    run.finish(attempt, VERSION)


# --- judging


def judge(run: Run, facts: Facts) -> None:
    for folder, command in run.commands():
        source = f"{NAME}/{folder.name}"
        if command.name.startswith("web-"):
            Site(facts, source, command, {other.name: other for other in commands_of(folder)}).judge()
        elif command.name.startswith(("services", "port-")):
            judge_services(facts, source, command)
        elif command.name.startswith("probe-"):
            name_website(facts, source, command)
    general = [folder for folder, command in run.commands() if command.name == "services" and not failed(command)]
    if general:
        not_reached(facts, f"{NAME}/{general[-1].name}")


def name_website(facts: Facts, source: str, command: SavedCommand) -> None:
    """A port that Nmap could not name, and that answered the request for a page."""
    status, scheme = text_of(command.stdout).strip()[:3], command.about["scheme"]
    if status.isdigit() and status != "000":
        argv, time = command.argv, command.started
        proof = facts.results.evidence(source, command.stdout, 1, f"HTTP status {status}", command=argv, time=time)
        label = nerva.Label(scheme, source, None, scheme == "https", proof)
        facts.named(command.about["address"], int(command.about["port"]), label)


def not_reached(facts: Facts, source: str) -> None:
    """The open ports about which Nuclei has nothing to say."""
    for host in facts.hosts.values():
        kinds = facts.endpoints.get(host.address, {})
        tested = {endpoint.port for kind in ("web", "service") for endpoint in kinds.get(kind, [])}
        for port in host.open("tcp"):
            if port.number in tested:
                continue
            endpoint = Endpoint(host.address, port.number)
            facts.found("service", endpoint)
            why = "No check of Nuclei got an answer from this service."
            if ":" in host.address:
                why = "Nuclei tests services other than websites only over IPv4."
            for check_id in ("CVE.KEV", "CVE.CHECK"):
                facts.results.judge(check_id, endpoint, [source], INCONCLUSIVE, why)


def place_of(text: str) -> tuple[str, str]:
    """Host and port of example.org:80, [2001:db8::10]:80 or 2001:db8::10:80."""
    host, _, port = text.rpartition(":")
    return host.strip("[]"), port


def file_of(command: SavedCommand, ending: str) -> Path:
    return command.stdout.parent / f"{command.name}.{ending}"


def known_exploited(command: SavedCommand) -> dict[str, list[str]]:
    """The checks for known-exploited holes, as they were in this attempt."""
    path = command.stdout.parent / KNOWN.name
    return dict.fromkeys(path.read_text(encoding="utf-8").split(), ["kev"]) if path.is_file() else {}


class Site:
    """One website in one attempt."""

    def __init__(self, facts: Facts, source: str, command: SavedCommand, commands: dict[str, SavedCommand]):
        self.facts, self.results, self.source, self.command = facts, facts.results, source, command
        about = command.about
        self.endpoint = Endpoint(about["address"], int(about["port"]), name=about["name"])
        self.host = str(urlsplit(command.argv[command.argv.index("-u") + 1]).hostname)
        self.place = self.host, about["port"]
        self.answered: Counter[str] = Counter()
        self.failed: Counter[str] = Counter()
        self.count()
        slug = command.name.removeprefix("web-")
        self.pages = [
            text_of(page.stdout).strip() for name in (f"before-{slug}", f"after-{slug}") if (page := commands.get(name))
        ]

    def count(self) -> None:
        """For each group of checks: how many got an answer from this site, and how many did not."""
        state: dict[str, bool] = {}
        for _, _, row in rows(file_of(self.command, "trace")):
            if row.get("type") == "http" and place_of(str(row.get("address", ""))) == self.place:
                template = str(row.get("template", ""))
                state[template] = state.get(template, True) and row.get("error") == "none"
        known = known_exploited(self.command)
        for template, good in state.items():
            (self.answered if good else self.failed)[group_of(template, known.get(template, []))] += 1

    def counted(self) -> tuple[int, dict[str, int]]:
        """The line where Nuclei starts to count the status codes at the end of its output, and the numbers. The lines
        before it have parts of the answers of the site, so only the last heading counts."""
        lines = [re.sub(r"\x1b\[[0-9;]*m", "", line) for line in lines_of(self.command.stdout)]
        start = max((n for n, line in enumerate(lines, start=1) if line.strip() == "Top Status Codes:"), default=0)
        found = (re.fullmatch(r"\s*(\d{3}):\s+(\d+)\s*", line) for line in lines[start:] if start)
        return start, {code[1]: int(code[2]) for code in takewhile(bool, found)}

    def codes(self) -> dict[str, float]:
        """The share of every status code."""
        codes = self.counted()[1]
        return {code: number / sum(codes.values()) for code, number in codes.items()}

    def status(self, matches: list[dict]) -> tuple[str, str]:
        good, bad = self.answered.total(), self.failed.total()
        log, codes = text_of(self.command.stderr), self.codes()
        refused = sum(codes.get(code, 0) for code in BLOCKED)
        usual = max(codes, key=codes.get, default="404")
        elsewhere = [address for row in matches if (address := ip_of(row)) not in ("", self.endpoint.address)]
        if self.command.outcome != "finished":
            return "incomplete", f"Nuclei did not finish: {self.command.outcome}."
        if self.command.exit_code != 0:
            return "incomplete", f"Nuclei ended with exit code {self.command.exit_code}."
        if "Scan completed" not in log:
            return "incomplete", "Nuclei did not say that it has completed the scan."
        if elsewhere:
            return "another address", f"Nuclei reached {elsewhere[0]} instead of the approved address."
        if len(matches) > MOST_MATCHES:
            return "trap", f"The site matches more than {MOST_MATCHES} checks, so it is a trap for scanners."
        if not good:
            return "no answer", "The site answered none of the checks."
        if refused > 0.5:
            return "blocked", f"{refused:.0%} of the answers were refusals. A firewall answered instead of the site."
        if len(self.pages) == 2 and self.pages[0] != self.pages[1]:
            return (
                "changed",
                f"The start page gave status {self.pages[0]} before the scan and {self.pages[1]} after it.",
            )
        if re.search(rf"Skipped \[?{re.escape(self.host)}\]?:{self.endpoint.port} ", log):
            return "stopped", "Nuclei gave up on the site after too many errors."
        if self.pages == ["000", "000"]:
            return (
                "stopped",
                "The start page did not answer kudo itself, so a change during the scan would not be seen.",
            )
        # About every fifth check asks for the start page. If that page is closed, its refusals are normal
        if refused > (0.3 if self.pages[:1] and self.pages[0] in BLOCKED else 0.1):
            return "stopped", f"{refused:.0%} of the answers were refusals. A firewall can hide a part of the results."
        # Every web server refuses broken requests, so these answers say nothing about pages
        broken = sum(codes.get(code, 0) for code in ("400", "501") if code != usual)
        if usual != "404" and codes[usual] > 0.95 * (1 - broken):
            why = f"{codes[usual]:.0%} of the answers had status {usual}, also for pages that cannot exist."
            return "stopped", f"{why} A firewall or a page that catches everything can hide the rest."
        return "assessed", f"{good:,} of {good + bad:,} checks got an answer."

    def judge(self) -> None:
        for kind in ("web", "service"):
            self.facts.found(kind, self.endpoint)
        matches = list(islice(rows(file_of(self.command, "jsonl")), MOST_MATCHES + 1))
        status, detail = self.status([row for _, _, row in matches])
        for number, _, row in matches if status != "trap" else ():
            report(self.results, self.source, self.command, self.endpoint, number, row)
        for check_id in ("INF.PANEL", "INF.FILES", "CVE.KEV", "CVE.CHECK"):
            failed, answered = self.failed[check_id], self.answered[check_id]
            if status not in ("assessed", "stopped"):
                how_far, text = INCONCLUSIVE, detail
            elif status == "stopped" or failed or not answered:
                how_far = PARTIAL if answered else INCONCLUSIVE
                text = f"{answered:,} of {answered + failed:,} checks of this kind got an answer. " + (
                    detail if status == "stopped" else ""
                )
            else:
                how_far, text = "complete", f"All {answered:,} checks of this kind got an answer."
            self.results.judge(check_id, self.endpoint, [self.source], how_far, text.strip(), self.proof())

    def proof(self) -> list[str]:
        """How often the site gave which status. That is all that a website without a problem leaves behind."""
        start, codes = self.counted()
        if not codes:
            return []
        text = "\n".join(["Top Status Codes:", *(f"  {code}: {number}" for code, number in codes.items())])
        argv, time = self.command.argv, self.command.started
        return [self.results.evidence(self.source, self.command.stdout, start, text, command=argv, time=time)]


def group_of(template: str, tags: list[str]) -> str:
    """The check that a template of Nuclei belongs to. Empty: it only tells what is there."""
    path = template.removeprefix(f"{TEMPLATES}/")
    if Path(path).stem in BY_NAME:
        return BY_NAME[Path(path).stem]
    if re.search(r"(?:^|/)CVE-\d{4}-\d+", path):
        return "CVE.KEV" if "kev" in tags else "CVE.CHECK"
    if path.startswith(("http/exposed-panels/", "http/iot/")):
        return "INF.PANEL"
    if path.startswith("http/takeovers/"):
        return "CLD.TAKEOVER"
    if path.startswith(("http/exposures/", "http/misconfiguration/")) or {"exposure", "config"} <= set(tags):
        return "INF.FILES"
    if path.startswith(("network/misconfig/", "network/exposures/", "javascript/misconfiguration/")):
        return "DB.NOAUTH" if DATABASES & set(tags) else "SVC.MGMT"
    if path.startswith(("http/vulnerabilities/", "http/cnvd/", "dast/", "network/cves/", "javascript/cves/")):
        return "CVE.CHECK"
    return ""


EXPECTED = {
    "INF.PANEL": "reachable only for administrators", "INF.FILES": "not readable without a login",
    "CVE.KEV": "a version without this hole", "CVE.CHECK": "a version without this hole",
    "CLD.TAKEOVER": "a resource that the client still owns, or no record", "DB.NOAUTH": "every question needs a login",
    "SVC.MGMT": "reachable only from the management network", "SVC.SHARE": "no share without a login",
    "SVC.SUPPORT": "a version that still gets updates", "SSH.KEYSIZE": "a longer key",
    **dict.fromkeys(("SSH.CIPHER", "SSH.MAC", "SSH.KEX"), "only algorithms of the baseline"),
}  # fmt: skip


SETTING = re.compile(r"[ \t]{0,40}(?:export[ \t]{1,9})?[\"'$]?([A-Za-z_][\w.-]{0,39})[\"']?\]?[ \t]{0,9}(?:=>|[=:])")
WORDS = set(
    "access account admin api app auth aws bucket client cloud connection credential database db debug dsn email "
    "env ftp host id key ldap login mail mongo mysql name oauth pass password port postgres private pwd redis "
    "remote s3 salt secret sentry server session smtp sql ssh stripe token uri url user username webhook".split()
)
HEADERS = re.compile(r"(?i)^(?:content-type|content-length|server|date|last-modified):")
TITLE = re.compile(r"<title[^>]{0,200}>([^<]{1,200})", re.I)
VERSION_TEXT = re.compile(r"v?\d{1,5}(?:\.\d{1,8}){1,3}[a-z]?\d{0,3}")
SAFE = ("template-id", "matcher-name", "type", "host", "ip", "matched-at", "timestamp")


def safe_view(row: dict) -> str:
    """A match, from parts that hold no secret: place, time, status, title, versions, names such as DB_PASSWORD. The
    answer to a check for a hole can be the file with all passwords, so its text stays in the original report."""
    path = str(row.get("template", "")).removeprefix(f"{TEMPLATES}/")
    text = str(row.get("response") or "")
    head, _, body = text.partition("\r\n\r\n")
    if not re.match(r"HTTP/\d(?:\.\d)? \d{3}\b", head):
        head, body = "", text
    lines = [line[:200] for line in body[:100_000].splitlines()[:2_000]]
    names = dict.fromkeys(found[1] for line in lines if (found := SETTING.match(line)))
    shown = {name: row[name] for name in SAFE if row.get(name)}
    first, *rest = head.splitlines() or [""]
    results = [str(value)[:200] for value in row.get("extracted-results") or []]
    results = [value for value in results if path.startswith(OPEN_RESULTS) or VERSION_TEXT.fullmatch(value)]
    shown |= {"extracted-results": results[:10]} if results else {}
    shown |= {"title": " ".join(title[1].split())} if head and (title := TITLE.search(body[:100_000])) else {}
    if head or not path.startswith(STATUS_CHECKS):
        shown |= {"response": [first[:200], *(line[:200] for line in rest if HEADERS.match(line))]}
        shown |= {"settings": list(filter(is_plain, names))[:50], "all_settings": len(names)}
    else:  # a service that tells its status
        shown |= {"response": [text[:300]]}
    return json.dumps({**shown, "note": "The complete answer is in the original file"}, ensure_ascii=False)


def ip_of(row: dict) -> str:
    return str(row.get("ip") or "").strip("[]")


def is_plain(name: str) -> bool:
    """A name made of ordinary words. A piece of a key must not pass as a name."""
    parts = [part.lower() for part in re.split(r"[_.-]", name) if part]
    return all(re.fullmatch(r"[a-z]{1,14}\d?", part) for part in parts) and bool(WORDS & set(parts))


def report(results: Results, source: str, command: SavedCommand, endpoint: Endpoint, number: int, row: dict) -> None:
    """Turns one match into an issue, or into an observation if it only says what is there."""
    info = row.get("info") or {}
    tags = [str(tag) for tag in info.get("tags") or []]
    template, where, level = str(row.get("template", "")), str(row.get("matched-at", "")), str(info.get("severity", ""))
    check_id = group_of(template, tags)
    if level == "info" and check_id.startswith(("INF.FILES", "DB.", "SVC.", "SSH.")):
        check_id = ""  # it only tells what is there. An admin page is an issue in itself, whatever Nuclei says
    if not check_id and level in ("medium", "high", "critical"):
        check_id = "CVE.CHECK"  # nobody gave this check a place, but it found something
    file, view = file_of(command, "jsonl"), safe_view(row)
    evidence = [results.evidence(source, file, number, view, command=command.argv, time=command.started)]
    address = ip_of(row)
    if address and address != endpoint.address:  # the name led somewhere else during the scan
        results.observe(endpoint, "other address", f"Nuclei reached {address} instead: {template}", [source], evidence)
        return
    name = str(info.get("name") or row.get("template-id"))
    if not check_id:
        results.observe(endpoint, "nuclei", f"{name} at {where}", [source], evidence, {"template": template})
        return
    about = info.get("classification") or {}
    cves = [cve.upper() for cve in about.get("cve-id") or [] if re.fullmatch(r"(?i)cve-\d{4}-\d{4,}", cve)]
    vector = str(about.get("cvss-metrics") or "")
    path = urlsplit(where).path if "://" in where else ""
    if "://" in where:  # a redirect can lead to another port of the same host
        endpoint = replace(endpoint, port=urlsplit(where).port or (443 if where.startswith("https:") else 80))
    # Several checks can name the same file. Everything else is told apart by the check itself
    same = check_id == "INF.FILES" and SAME_FILE.search(path)
    condition = f"file {path}" if same else str(row.get("template-id"))
    if check_id.startswith("SSH.") or check_id in ("DB.NOAUTH", "CLD.TAKEOVER"):
        condition = ""  # the same issue that ssh-audit, Nmap or BadDNS reports for this place
    pair, place = endpoint, None
    if check_id.startswith(("DB.", "SVC.")):
        pair, place = Endpoint(endpoint.address), endpoint
    elif check_id == "CLD.TAKEOVER":
        pair = Endpoint(name=endpoint.name) if endpoint.name else endpoint
    title = f"{cves[0]}: {name}" if cves and cves[0] not in name else name
    observed = f"{row.get('template-id')} matches at {where}"
    vector = vector if check_id.startswith("CVE") and vector.startswith("CVSS:3") else ""
    if same:
        title = next(text for part, text in FILE_TITLES.items() if part in path)
        settings = json.loads(view).get("settings", [])
        observed += f". It has the settings {', '.join(settings[:12])}" if settings else ""
    if check_id == "INF.FILES":  # said for every report, because the worst one decides
        vector = LITTLE if level == "low" else f"CVSS:3.1/{results.catalogue.checks[check_id].vector}"
    results.issue(
        check_id,
        pair,
        [source],
        title,
        observed,
        EXPECTED[check_id],
        evidence,
        condition=condition,
        cves=cves,
        tool_severity=level,
        place=place,
        vector=vector,
    )


def judge_services(facts: Facts, source: str, command: SavedCommand) -> None:
    """Databases, mail and other services. Each one that answered a check gets a result."""
    state: dict[
        Endpoint, dict[str, list[int]]
    ] = {}  # for each check and question: 0 no answer, 1 a login first, 2 full
    known = known_exploited(command)
    for _, _, row in rows(file_of(command, "trace")):
        address, port = place_of(str(row.get("address", "")))
        if port.isdigit() and address:
            answers = state.setdefault(Endpoint(address, int(port)), {}).setdefault(str(row.get("template", "")), [])
            error = str(row.get("error"))
            answers.append(2 if error == "none" else 1 if WANTS_LOGIN.search(error) else 0)
    for number, _, row in rows(file_of(command, "jsonl")):
        address, port = place_of(str(row.get("matched-at", "")))
        if port.isdigit():
            transport = "udp" if "udp" in (row.get("info") or {}).get("tags", []) else "tcp"
            report(facts.results, source, command, Endpoint(address, int(port), transport), number, row)
    finished = command.outcome == "finished" and command.exit_code == 0
    for endpoint, found in state.items():
        host = facts.hosts.get(endpoint.address, nmap.Host(""))
        if host.state("tcp", endpoint.port) != "open" or not any(map(any, found.values())):
            continue
        facts.found("service", endpoint)
        good, part, bad = Counter(), Counter(), Counter()
        for template, answers in found.items():
            # Some checks ask a service twice, once inside of TLS. Without TLS, only one of the questions gets an answer
            kind = good if min(answers) == 2 else part if any(answers) else bad
            kind[group_of(template, known.get(template, []))] += 1
        login = " The service asks for a login." if any(1 in answers for answers in found.values()) else ""
        for check_id in ("CVE.KEV", "CVE.CHECK"):
            asked = good[check_id] + part[check_id] + bad[check_id]
            text = f"{good[check_id]:,} of {asked:,} checks of this kind got an answer from this service"
            text += f", and {part[check_id]:,} got only a part of it." if part[check_id] else "."
            text = text if asked else "The safe checks of Nuclei have none of this kind for this service."
            some = good[check_id] + part[check_id]
            how_far = (
                INCONCLUSIVE if not finished or not some else "complete" if some == good[check_id] == asked else PARTIAL
            )
            facts.results.judge(check_id, endpoint, [source], how_far, text + login, [])
