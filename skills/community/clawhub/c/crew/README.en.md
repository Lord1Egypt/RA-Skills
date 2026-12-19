# crew

English · [中文](README.md)

**Put Claude, Codex and Gemini agents on one screen and have them work as a team.** You talk to one agent. It opens the others, hands out the work, follows progress and brings back results. Every member runs in a split pane in front of you, and you can step in at any time.

![Main session on the left, two members (neon and astra) in split panes on the right messaging each other; save and one-click restore below](docs/crew.svg)

## Why you would want it

You probably use several AI coding tools already: one writes solid code, one makes the best-looking frontend, one finds the most bugs. They do not know each other.

- To have A review what B wrote, you copy and paste between them.
- With three windows running, you check each one to see who finished and who is stuck.
- After a reboot the windows, the conversations and the division of work are gone.
- One subscription runs out of quota while the other two sit mostly unused.

crew makes them one group, led by the agent you are already talking to.

## What you get

| Benefit | What it means |
|---|---|
| **Three vendors, one team** | Agents from Claude Code, Codex and Antigravity join the same group and each does what it is best at: one coordinates, one writes code, one builds the frontend, one tests. |
| **Visible, and you can step in** | Every member is a real terminal pane, not a background black box. You see what it is thinking and which files it changes. If it drifts, type a correction in its pane. |
| **They talk to each other** | Members message each other directly, so you are not the messenger. A message never lands in the middle of what you are typing. |
| **It tells you when work is done** | Hand out work and walk away. When a member finishes, gets stuck or needs your approval, the main agent is woken and tells you. |
| **A second vendor checks for hallucinations** | Think the conversation is making things up? One sentence opens a read-only reviewer from another vendor that checks the files and command output in your project. |
| **Quota goes where it matters** | Before opening a member, crew looks at what each subscription has left. Say "neon for frontend, astra for testing" and it follows that, and recommends the next choice when quota runs low. Name a model family and you get its newest version. |
| **Shut down without losing the work** | Save before you stop. After a reboot, double-click one file and the whole group returns to the same panes with its conversations. |
| **Roles can be handed over** | When a member's work reaches a stopping point, it writes a one-page handover card and leaves. Later a new member reads that page and carries on, without rereading days of chat. |
| **Everything stays on your machine** | crew itself never goes online and uploads nothing. Group state, conversation backups and the member roster are local files. |

## How one feature gets built

![You describe the feature; main plans and picks models; the frontend and coding members agree on the API directly; the testing member checks and sends faults straight to the owner; once it passes, main sums up and reports; you can correct any member in its pane at any time](docs/flow.en.svg)

| Stage | You say | What happens |
|---|---|---|
| Form the team | "Open one for the frontend and one for the service" | main reads the remaining quota of all three and picks models by your preferences. Once you confirm, two members appear in panes on the right. |
| Hand out work | "Frontend builds the login page, service provides the API, sync with each other when done" | main gives each its task. The two members message each other about the API and send main only a one-line conclusion. |
| Wait | Nothing. Do something else | When a member finishes, gets stuck or needs approval, main is woken with the last thing that member said. |
| Test | "Have astra check it" | The testing member looks at the files changed in this round and sends each fault straight to the member responsible. |
| See the whole picture | "Where are we?" | One table: who is busy, on what, how far the key steps are, how much quota each vendor has left. |
| Stop for the day | "Save the group" | Next day, double-click `<folder>-crew.command` in the project and everyone is back in the same pane, in yesterday's conversation. |
| Hand over | "Retire design" | It writes a handover card and leaves. Weeks later, "bring design back" starts a new member that reads the card and takes over. |

## Three more everyday uses

**You suspect the AI is making things up.** Say "have astra review this conversation". A read-only reviewer appears beside it, reads the whole conversation, checks files and command output in the project, and points out the claims that have nothing behind them. It cannot change anything and does not disturb the original conversation. Reviewer and reviewed can come from different vendors.

**Quota is running low.** Say "show quota" to see what each of the three has left and when it resets. Then "open one for the frontend" avoids the one that is nearly empty. You can also set a rule: "from now on, astra does the testing". It is recorded and followed.

**The project runs for weeks.** Each module gets a long-term owner that remembers its own history. When an owner changes, the retiring member leaves a handover card and a full backup of its conversation. Every member ever opened on this machine, and what it was responsible for, is in the roster: ask "show the roster".

## Start in three minutes

1. Install. From ClawHub:

   ```bash
   clawhub install crew
   ```

   Or from GitHub:

   ```bash
   git clone https://github.com/garmanwu/crew ~/.claude/skills/crew
   ```

2. To use it from Codex and Antigravity too, link the same folder:

   ```bash
   ln -s ~/.claude/skills/crew ~/.codex/skills/crew
   mkdir -p ~/.gemini/config/skills && ln -s ~/.claude/skills/crew ~/.gemini/config/skills/crew
   ```

3. Restart the CLI. In a project folder, say "open a codex agent to review this plan", or type `/crew`.

You need macOS, cmux or iTerm2 as the terminal, `tmux`, and at least one logged-in CLI (`claude`, `codex`, `agy`). The system Python is enough.

## Things you can say

| You say | Result |
|---|---|
| `/crew` | Lists the models you can open and each vendor's remaining quota; reply with one line |
| "Open astra with effort high" | A Codex member appears beside you on the newest astra |
| "Open one for the frontend" | Recommends a model from your preferences and quota, opens it once you confirm |
| "Ask design to look at section 3 of SPEC" | Sends member design a message |
| "Tell me when they are done" | main is woken when there is a result |
| "What did design change?" | Lists the files it changed this round, with a diff |
| "Have opus review this conversation" | Opens a read-only reviewer that checks for hallucinations |
| "Show quota" | Remaining quota and reset times for all three |
| "From now on, neon does the frontend" | Recorded in your preferences and followed afterwards |
| "Save the group" | Creates a file you double-click to restore |
| "Retire design" / "Bring design back" | Leaves with a handover card / a new member takes over from the card |

It is `/crew` in Claude Code and `$crew` in Codex; in Antigravity just say it.

## When to use it, and when not

| What you are doing | Use |
|---|---|
| A multi-day project in modules that you want to watch, with a long-term owner per module | **crew** |
| A one-off job with clear edges: review some code, look into one problem, read many files and conclude | Each vendor's own sub-agents |
| Large batches of stateless calls: grading answers, labeling images | Direct command-line calls, which a crew member can run in the background |

The three combine well. crew's weak points, stated up front: members share one working folder, so two of them editing the same file is yours to coordinate, and it depends on terminal windows and tmux, which takes more care than a background sub-task. The full comparison (in Chinese) is in [references/compare.md](references/compare.md).

## Good to know

- **macOS only**, in cmux or iTerm2.
- **Codex members start with full access by default**: no sandbox and no approval prompts, for the whole machine. Without that a Codex member cannot message the others. To keep the sandbox, say so when you open it; it can then be read but cannot send messages.
- **Privacy**: crew's scripts make no network requests. Reading quota, exporting conversations and the roster all happen on your machine; only the CLIs themselves go online. Details (in Chinese): [references/privacy.md](references/privacy.md).
- **Models follow the newest version**: a family name such as "astra", "neon" or "opus" means the newest version at that moment. A member that is already open keeps its model.
- **After a CLI update**, have main run the self-check once ("run crew doctor"). It checks dependencies, model lists and quota reading.

## More

- The full instructions agents read: [SKILL.md](SKILL.md) (in Chinese)
- Details by topic (in Chinese): [message delivery](references/messaging.md), [waiting and changes](references/work.md), [choosing models](references/models.md), [cross-review](references/review.md), [save and restore](references/save-restore.md), [roster and handover](references/roster.md), [in cmux](references/cmux.md)
- Version history: [CHANGELOG.md](CHANGELOG.md)
- License: MIT-0
