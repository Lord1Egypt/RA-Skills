# Commands, options and files

`kudo` stands for the start command of the skill, `scripts/kudo`. Call it from the folder in which the user works.

## Commands

| Command | What it does | Contacts targets |
|---|---|---|
| `kudo doctor` | Checks Docker, the tools, the network and DNS | No |
| `kudo update` | Loads the lists of known vulnerabilities and support dates, about 4 GB. Renew them every few weeks. It needs the internet, so leave `KUDO_NETWORK` out if that network is closed | No |
| `kudo scan -t "A, B" ...` | Shows the list and a code | No, it only looks up names |
| `kudo scan --resume JOB/RUN` | Shows the list of a scan that was stopped or failed, who has approved it, and a code to go on with it | No |
| `kudo scan --confirm JOB/CODE` | Scans exactly the list that was shown, or goes on with that scan | **Yes** |
| `kudo approve ...` | Like `scan`, but only saves the approval, for a scan that starts later without a person | No |
| `kudo scan ... --approval engagements/JOB/scope/1/approval.json` | Starts at once, because the approval is the yes. For people and their timers only: kudo refuses it if an AI has started the command | **Yes** |
| `kudo prepare JOB/RUN --model ID` | The review: checks the answers and says what comes next. `--new` starts another review, `--alone` is for one AI without separate agents | No |
| `kudo report JOB/RUN` | Builds the draft, or builds it again after the user has edited `findings.csv` | No |
| `kudo report JOB/RUN --final` | The approved report. Only a person at a terminal can do this | No |
| `kudo recheck JOB/RUN A-1234abcd` | Repeats the check behind one or several issues. `prepare` names their places first. Then run `prepare` again | **Yes** |
| `kudo compare JOB/OLD JOB/NEW` | What became of the issues of an earlier scan | No |
| `kudo judge JOB/RUN` | Judges the saved files again with the present rules. An earlier result is kept | No |
| `kudo pack JOB/RUN` | One file for a review in a place without Docker, without the original output of the tools | No |

The start command shows people the same list, and asks them to type the name of the job instead of giving out a code.

## Options of a scan

| Option | Meaning |
|---|---|
| `-t "A, B"` | Targets, separated by commas |
| `-f FILE` | Targets from a file, see below |
| `--engagement NAME` | Name of the job, with letters, digits, `-` and `_` |
| `--viewpoint external` or `internal` | Where the scan runs from. Private addresses are scanned only with `internal` |
| `--ai-review yes` or `no` | Whether the results may go to the AI service |
| `--exclude "A, B"`, `--exclude-file FILE` | What is left out. An exclusion always wins |
| `--until 2026-12-31` | Last day of the approval. Without it: seven days |
| `--delete-after 2027-03-31` | The day on which the data must be deleted, as agreed with the client. kudo writes it down, and a person deletes |
| `--approved-ports FILE` | The ports that may be open. Every other open port becomes an issue |
| `--company-ca FILE` | Certificates of the client's own authority, in PEM format, so that its certificates count as trusted |
| `--zone-export FILE` | A zone file from the client, named after its domain: `example.org.zone`. kudo compares it with what the name servers say. Can be repeated |
| `--quick` | 20 important TCP ports instead of all 65,535. Good for a first look, but services on other ports stay unseen |
| `--names-checked` | The user has checked the addresses of the names, although this network answers DNS questions itself |
| `--folder FOLDER` | Another folder than `engagements` for all jobs. The guard in Claude Code protects less there |

## Target files

One target per line, or several with commas. A comment starts with `#`:

```text
192.0.2.10
192.0.2.16/28
portal.example.org     # the shop
2001:db8::10
```

A span such as `192.0.2.1-192.0.2.20` is refused, and kudo says how to write it as ranges. If a comment names something that looks like an exclusion, kudo stops and asks, so that no exclusion gets lost.

Or a table in the CSV format with exactly these columns. `kind` is `ip`, `cidr`, `domain` or `hostname`, `rule` is `include` or `exclude`, and an empty `viewpoint` counts for both:

```text
engagement_id,scope_revision,target_id,kind,value,owner,viewpoint,rule
LAB-01,1,T001,ip,192.0.2.10,Web team,external,include
LAB-01,1,T002,domain,example.org,Web team,,include
LAB-01,1,X001,ip,192.0.2.11,Partner,,exclude
```

A file with exclusions has one per line. A file with approved ports has lines such as `192.0.2.10:443/tcp`, or `192.0.2.0/28 80/tcp,443/tcp`.

## Results

| Path in `engagements/JOB/` | Content |
|---|---|
| `results/RUN/file-a-results.md` and `.jsonl` | File A: every target, every check with its state, every issue with its evidence |
| `results/RUN/file-b-logs.jsonl` | File B: every command and every line that the tools wrote. Secrets that kudo recognises are masked |
| `assessments/AS-01/report.md` | The report. The first line says whether it is a draft |
| `assessments/AS-01/findings.csv` | Here the user approves the findings |
| `assessments/AS-01/change-log.md` | What the review rejected, lowered or could not settle |
| `assessments/AS-01/coverage.csv` | Every check with its place and state |
| `assessments/AS-01/evidence-requests.csv` | Open questions, who can answer them, and what settles them |
| `scope/shown.txt` | The list that waits for the yes of the user |
| `scope/1/` | The approved list, its exclusions, and the DNS answers of that day |
| `runs/`, and folders called `restricted` | The original output of the tools. It can contain passwords. Closed for the AI |

All folders are private to the user. Git ignores the whole job, so `git clean -x` would delete it. When a job is over, the user deletes `engagements/JOB` on the agreed day.

## Settings for special cases

| Variable | Effect |
|---|---|
| `KUDO_NETWORK=container:vpn` | Uses the network of another container, for example one with a VPN. A yes counts only for the network in which the list was shown |
| `KUDO_DOCKER_OPTIONS="--cpus 4 --memory 8g"` | More options for Docker. The network belongs into `KUDO_NETWORK` |
| `KUDO_WITHOUT_DOCKER=1` | `prepare`, `report`, `compare` and `pack` without Docker, see [other-agents.md](other-agents.md) |

The commands that kudo prints already contain the variables that were set. If the options could hold a password, the command only refers to the variable.
