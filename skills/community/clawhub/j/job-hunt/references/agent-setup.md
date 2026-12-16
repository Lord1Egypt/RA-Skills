# Agent-managed first-run setup

The user installs job-hunt only. It includes the AnySearch client, browser
reader and OpenCLI CDP patches. The agent runs setup, verifies the required
tools and resumes the user's task. Do not install or invoke another skill.
Respect an explicit no-install preference and actual host permissions.
Never use browser extensions, including already installed ones.

## First run on a new machine

Start from the user's actual request, for example “帮我找上海的数据分析实习，列出岗位要求和投递入口”.
Keep that request through setup and continue the search when ready. No separate
setup prompt is needed. A pasted JD or a writing task can use the offline setup.

Use the directory containing `SKILL.md` as the working directory. Confirm the
installation includes `scripts/setup_dependencies.py`, `requirements.txt`,
`assets/opencli-cdp/manifest.json`, `third_party/anysearch/anysearch_cli.js` and
`references/agent-setup.md`. If files are missing, restore the full [job-hunt package](https://github.com/addsumtech/job-hunt)
at the same revision before continuing. Copying just the instructions omits the tools.

### Prepare Python once

Locate the skill root. Select a working Python 3.10+ from the host runtime or
installed interpreters; `python3` can still be macOS's older system Python. If
none exists, the agent prepares Python from an official distribution or an
available OS package manager. Do not ask the user to install each dependency.
On Linux, a Python without `venv`/`ensurepip` may need its distribution's matching
venv package. If the host requires an approval the agent cannot provide, state
that specific blocker after completing independent preparation.

In the examples, replace `python3` throughout with the working interpreter
(for example `py -3` on Windows). Check it with
`python3 -c "import sys, ssl, venv; print(sys.version); assert sys.version_info >= (3, 10)"`.
If needed, use the [official Windows installer](https://www.python.org/downloads/windows/),
the [macOS installer](https://www.python.org/downloads/macos/) or the host
package manager. On Debian/Ubuntu with Python 3.10+ install `python3` and
`python3-venv` if missing. Rerun the check with the installed executable.

### Choose one setup command

For offline work run the following from the skill root.

```sh
python3 scripts/setup_dependencies.py
```

This creates/reuses a private virtual environment and installs `requirements.txt`
(PyYAML, python-docx, PyMuPDF), without touching system Python. For live discovery,
add `--discovery` and the customer's selected daily browser:

```sh
python3 scripts/setup_dependencies.py --discovery --browser chrome
```

Use `edge` when that is the customer's browser. Infer the choice from the
session when known, otherwise clarify it. The discovery command also does the following.

- Reuses Node 22+ or downloads an official Node 22 LTS binary, verifies its
  SHA-256 against the official release manifest, and extracts it privately.
- Installs OpenCLI 1.8.7 in a private npm prefix with lifecycle hooks disabled,
  then applies the bundled, checksum-guarded CDP-only patches. No extension is
  installed or contacted. An existing private installation is reused; unknown
  edits are preserved and reported. Global OpenCLI and custom adapters remain
  untouched. This version is pinned because the patches target its exact bytes.
  Ignore OpenCLI's generic global upgrade notice. Verify the private version
  through the wrapper.
- Checks the bundled AnySearch client's offline `doc` command. It requires no
  npm packages, account registration, API key or separate skill installation.

The default runtime root is `~/.local/share/job-hunt` (`%LOCALAPPDATA%/job-hunt`
on Windows); `--root PATH` selects another user-writable location. `runtime.json`
stores executable paths, browser selection and the delivery root. Setup and
`doctor.py` test whether the delivery folder can be written. If Downloads is
unavailable, they try `~/Documents/job-hunt` and `~/job-hunt`, save the working
path and print it for the user. If all of those folders fail, ask where to
save the job-search files, pass the user's full path to `deliver.py --to`,
and give the user the full delivery path. `--node PATH`
can select an existing Node 22+ executable. Setup requires internet access for
missing packages; it does not imply an offline installation bundle.

If a compatible Node is missing npm, use a [Node distribution with npm](https://nodejs.org/en/download)
and pass its executable with `--node PATH`. If a download fails, identify
the failing package or host, restore access and rerun the same setup command.
Keep checksum verification enabled. Never replace an unrecognized local edit.

## Source tools

The discovery command above prepares everything in the first five rows.
Use only the sources needed for this task. See [source selection](supplementary-sources.md)
for the reading rules and [search coverage](search-coverage.md) for recorded searches.

| Source | Tool and preparation | What to verify on the requested task |
|---|---|---|
| 51job, BOSS, Indeed, LinkedIn, Upwork, Nowcoder | Private OpenCLI. Check the selected adapter as shown below. | Match a result to the actual detail and read the relevant text. Follow [regional limits](discovery-sources.md). |
| Employer sites, public announcements, news, specialist searches | Bundled AnySearch HTTP client. Use the original site for evidence. | A relevant result and the underlying original page. |
| WeChat public accounts | OpenCLI `weixin download`. Use `weixin search` on Sogou for missing leads. | Original article text or a verified poster. Keep the page open if verification is required. |
| Xiaohongshu and Toutiao | OpenCLI `xiaohongshu search` and `note`. For Toutiao, confirm the missing public adapter in 1.8.7 and use the bundled CDP reader. | The exact note or the article body matching the requested ID. Inspect images visually if needed. |
| Douyin, only if explicitly requested | OpenCLI `douyin search`. No creator sign-in or video tools. | Only the author's `desc`. Verify any vacancy at the original hiring source. |
| GitHub, only when relevant | Install [GitHub CLI](https://cli.github.com/) separately if missing. | Check `gh --version`, `gh auth status` and the relevant public result. |

For GitHub, use `brew install gh` on a Mac with Homebrew,
`winget install --id GitHub.cli --source winget` on Windows with WinGet,
or the [official Linux instructions](https://github.com/cli/cli/blob/trunk/docs/install_linux.md).
If authentication is needed, let the user complete the browser sign-in.
Never collect tokens in chat or save them in setup notes.

For a selected job adapter, replace `51job` below with its name. Run the
first command to check local files. Apply only recognized changes according
to [adapter compatibility](opencli-compat.md), then validate the adapter.
Keep custom overrides intact. Skip this step for sources outside the six
listed job adapters.

```sh
python3 scripts/run_tool.py python scripts/opencli_compat.py --site 51job
python3 scripts/run_tool.py python scripts/opencli_compat.py --site 51job --action apply
python3 scripts/run_tool.py opencli validate 51job
```

## Use the prepared runtime

Run these checks from the skill root. The wrapper selects the prepared
Python, Node and OpenCLI even when paths contain spaces. If a gate prints
`PYTHON_TOO_OLD`, check the interpreter used to run setup and invoke the
gate through the wrapper.

```sh
python3 scripts/run_tool.py python scripts/doctor.py --discovery
python3 scripts/run_tool.py opencli --version
python3 scripts/run_tool.py anysearch doc
python3 scripts/run_tool.py browser-session status
```

The checks above are for live search. The first one renders a small report PDF
and checks local search tools without compiling a CV or testing LibreOffice.
For a CV or letter, run `python3 scripts/run_tool.py python scripts/doctor.py`
instead. For discovery, expect OpenCLI
1.8.7, confirmed website CDP routing and readable AnySearch help. A stopped
session means the browser still needs connecting. A missing runtime requires
the setup command above. Missing optional typesetting tools do not block a search.
No global OpenCLI, separate AnySearch or web-access skill, CDP proxy service,
or browser extension is required.

The quick check runs on its own, every mode entry. It writes the result of
`doctor.fast_capabilities()` to the mode entry and prints
`NOTICE_MISSING_CAPABILITIES` for missing tools. Resolve only the ones this
task needs. Use the full doctor to verify a real PDF render. It can report
missing optional capabilities while bundled report PDFs still work.

Pass `--root PATH` before the tool name when setup used a custom root. The wrapper
adds the private executables to subprocess PATH; no shell-profile edit is needed.
All Python examples, including ad hoc `-c` and heredoc calls, use
`python3 scripts/run_tool.py python …` once setup finishes. The Node, OpenCLI
and AnySearch examples also use the corresponding prepared tools.

If status reports no session, run `python3 scripts/run_tool.py browser-session start`
as a long-running background process per [daily browser](daily-browser.md).
Recheck status after any consent prompt. Reuse a connected session. The wrapper sends both
OpenCLI and the bundled reader through that persistent connection, so separate
commands do not each trigger another consent prompt. Use `browser-session status`
to check it and `browser-session stop` when the task finishes. The session closes
after 30 idle minutes; a disconnected session never silently reconnects. `--browser edge` before `opencli` temporarily overrides the
saved choice. It never launches a separate browser, reads cookies/history,
changes settings, or operates existing tabs. Follow [daily-browser.md](daily-browser.md)
for browser support and connection consent. Verify OpenCLI's offline website
CDP routing with `doctor.py` before a site read; help/version success does not
prove the live connection. Diagnose unsupported routes before using the bundled
reader under [browser-fallback.md](browser-fallback.md).

AnySearch's bundled entry is `third_party/anysearch/anysearch_cli.js`. Read its
`doc` output for current command/parameter schemas. In discovery, run one recorded
`search` per query through `run_tool.py --workspace`; the recorded wrapper accepts
only one `search` per invocation, and an unrecorded `batch_search` leaves no
per-query evidence. It uses an HTTP API, not CDP. Anonymous quotas and service
failures are reported as such; do not rotate identities. An explicitly configured
API key can be inherited via environment without printing it.

## Prepare conditional capabilities only when needed

| Requested capability | Dependencies / preparation |
|---|---|
| Assess, interview, Markdown and Word documents | Default setup's Python environment |
| Consultation report PDF in Chinese, English, Japanese, Korean or Spanish | Default setup: PyMuPDF and bundled report fonts; no Pandoc or TeX required |
| Template-based CV/letter PDF | Tectonic or XeLaTeX (LuaLaTeX/pdfLaTeX for Latin script only), Poppler, and output-language fonts; no Pandoc. Agent installs missing tools and verifies a real render |
| Word page measurement (`check_pages.py` on `.docx`) | LibreOffice with `soffice` or `libreoffice` on PATH; without it `DOCX_NOT_MEASURED` blocks `check_apply` |
| A selected report font (`meta.cjk_font` applied to the report) | Pandoc plus Tectonic or XeLaTeX |
| CJK template-based CV PDF | A usable XeTeX engine plus xeCJK and the selected fonts; LuaLaTeX/pdfLaTeX alone do not satisfy this capability |
| Japanese form PDF | Follow the template's Word/LibreOffice export workflow; prepare its converter only when requested |
| GitHub-specific research | Reuse or prepare official GitHub CLI `gh`; existing login may be needed, and remains with the user |

For conditional tools, use an available OS package manager or official portable
release, verify package names for that OS, and prefer user-writable installs.
Reuse an existing compatible engine instead of installing a second one. Do not
assume apt or Homebrew exists everywhere. A doctor's missing optional capability
does not block a task that does not need it. `doctor.py --install` still only
installs Python packages; the setup entry above owns the broader common runtime,
and the agent prepares conditional tools as needed.

## Restricted renderer processes

An installed renderer can work on the host but fail inside an agent's restricted
subprocess. When `doctor.py` or a renderer reports `HOST_EXECUTION_REQUIRED`,
rerun only the document conversion/TeX render and its PDF verification using the
host's approved trusted or elevated execution route, then rerun the normal
gates. Keep the same source and output paths. Do not reinstall the renderer,
substitute a previous PDF, or claim the PDF was delivered before that rerun
passes. This diagnosis is independent of document language.

On macOS, `check_pages.py` automatically launches an installed LibreOffice app
through LaunchServices before falling back to its direct command, because recent
LibreOffice releases can abort when started directly with `--headless`.

## Finish and resume

The separate CDP patch sources are in `assets/opencli-cdp/`: based on
@jackwener/opencli 1.8.7 (https://github.com/jackwener/opencli, Apache-2.0),
modified by job-hunt on 2026-09-11 (direct CDP routing, daily-Chrome discovery,
task-owned browser sessions and cleanup, CDP diagnostics, extension notice removal)
and on 2026-12-12 (Sogou Weixin search form fallback, verified Yuanbao article links
and background handoff for login or verification, in clis/weixin/search.js and
browser/cdp.js). Only apply to the exact version and original file hashes in
manifest.json. AnySearch's source provenance is in `third_party/anysearch/UPSTREAM.md`
(AnySearch Skill, Copyright 2026 AnySearch, Apache-2.0).

Use the first planned query and original page as the live test. Check results
from each required route before claiming it worked. A tool version or a successful
connection alone cannot confirm a readable job. If the query needs AnySearch,
record the actual public search. Site login, verification challenges and browser connection
consent remain with the user. Local setup never clears a site's refusal lock.
Record reused/installed tools, exact runtime paths, verified capabilities and
remaining blockers in the task workspace's `setup.md`, without credentials.
Continue the original task. Retain active runtimes; remove disposable download
and installation scratch files.

A fresh prefix/virtualenv on an existing OS is not a clean-machine test. Report
separately whether missing-Node download, Python bootstrap, OS prompts, native
Windows/Linux behavior and actual site access were tested.
