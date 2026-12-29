# Programs other than Claude Code

The skill follows the open format of [agentskills.io](https://agentskills.io), so every program that reads `SKILL.md` can use it. The engine is the same everywhere. What differs is how the review agents run.

| Program | Scan | Review | Lock on the agents' files |
|---|---|---|---|
| Claude Code, in the terminal or the desktop app | Yes | Separate agents, included in the skill | Yes |
| Codex, OpenCode, Gemini CLI, Cursor, GitHub Copilot and others that can run a shell | Yes, if they may use Docker | Separate agents if the program can start them, otherwise alone | No |
| Claude in the browser, and other closed environments without Docker | No | Yes, of results that the user uploads | No |

## Installation

Most programs read the folder `~/.agents/skills/`. The folder must be called `kudo-scan`:

```bash
git clone https://github.com/enderphan94/kudo-skill.git ~/.agents/skills/kudo-scan
```

If your program uses another folder, its documentation names it. Then start it again, and ask for a scan in words, or type the name of the skill in the way your program does it.

## Running the scan

- The scan needs Docker. Many programs run commands in a closed environment. Then the user has to allow this one to run outside of it, because it needs the socket of Docker and the network.
- A scan can take longer than one command may take in your program. Start it so that it goes on by itself, and read its output later:

  ```bash
  nohup kudo scan --confirm JOB/CODE > engagements/JOB/scan.log 2>&1 &
  ```

- If the program ends a running scan, `kudo scan --resume JOB/RUN` shows the list again, and goes on where it stopped after another yes.
- Nothing but these instructions makes sure that the user is asked first. In Claude Code, a guard asks too. So read the list yourself, and do not let the program confirm it on its own.

## Running the review

Ask your program for separate agents if it has them. Give each one only the two sentences of step 6, so that it forms its own opinion. Name the role file `agents/NAME.md` of this skill, because your program does not know kudo's agents.

The logs hold texts of strangers, and one of them could try to instruct the agent. In Claude Code, the agents of this skill can only read, and only the files of their task. In your program, give them no shell and no network if that is possible. If it is not, the user should know it before the review starts.

If there are no separate agents, work alone as [review.md](review.md) says, with `--alone`.

## Without Docker

The review and the report only read and write files, so they work without Docker. This is meant for closed environments such as Claude in the browser:

1. On the machine that has scanned, the user runs `kudo pack JOB/RUN`. It makes one zip file in `engagements/JOB/`. The original output of the tools is not in it, because it can hold passwords. Never pack the folder by hand.
2. The user uploads that file. Unpack it in your working folder. kudo refuses to pack if the approval does not allow that the data goes to the AI service.
3. Install the three small Python packages, and tell kudo to work without Docker:

   ```bash
   PYTHONPATH= python3 -P -m pip install -r SKILL/scripts/docker/requirements.txt
   ```

   ```bash
   KUDO_WITHOUT_DOCKER=1 SKILL/scripts/kudo prepare JOB/RUN --model MODEL-ID --alone
   ```

4. Go on as usual, always with `KUDO_WITHOUT_DOCKER=1` before `prepare` and `report`. `compare` needs the original output, so it runs only on the machine that has scanned.
5. Give the user the complete folder `engagements/JOB/assessments`. They put it into the job on their own machine. There they approve the findings and make the final report.

With Docker, leave this setting out. In the container, a trick in the answer of a hostile server can do less.
