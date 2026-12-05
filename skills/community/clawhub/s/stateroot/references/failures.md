# Bootstrap failures

Authoritative: https://stateroot.dev/docs/reference/faq

Quote CLI output. Do not hand-write `.stateroot/`, `~/.stateroot/`, or harness stubs.

| Symptom | Action |
| --- | --- |
| `version 'GLIBC_2.xx' not found` | Check that the verified release asset matches the host. Linux requires glibc 2.17 or later. |
| `stateroot --version` works, harnesses have no hooks | Run `stateroot setup` (this skill still applies). `stateroot install` is harness wiring only. |
| macOS Intel / unsupported architecture | Current macOS releases target Apple Silicon. Build from source (see install.md). |
| `doctor` non-zero | Broken local setup. Quote the output. Missing synthesis keys are not a failure. |
| Checksum mismatch or download failure | Check the exact asset and tag against [the bundled pins](install.md). Keep the file out of the install path until verification succeeds. |
| `not a stateroot project` | Project command on a tree with no `.stateroot/`. Run `stateroot init` from the repo root if the user wants this project on StateRoot — then expire this skill. |
| Setup already configured | Default is skip-unless-reconfigure. Do not pass `--blank-slate` unless they asked. |
| Public GitHub API quota exhausted | Use the exact tagged download URL in [the installation reference](install.md). Bootstrap needs no API token. |
| Want resume / checkpoint / memory | This skill has expired if setup ran. `stateroot skill show stateroot`. |
