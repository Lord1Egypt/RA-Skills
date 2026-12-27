# Sources

The method draws on practical experience and on these.

- Annie Duke, [Mental Models to Help You Cut Your Losses](https://behavioralscientist.org/annie-duke-quit-mental-models-to-help-you-cut-your-losses/), Behavioral Scientist. Setting kill criteria in advance, each with a state and a date.
- US government, [Business continuity planning](https://www.ready.gov/business/emergency-plans/continuity-planning), Ready.gov. Short videos on preparing a plan, finding the risks, choosing how to recover, and testing it.
- Jeff Bezos, [2015 letter to shareholders](https://www.sec.gov/Archives/edgar/data/1018724/000119312516530910/d168744dex991.htm). One-way doors need care, and two-way doors deserve a lighter process.

For websites, data and tools.

- Google, [Data Integrity](https://sre.google/sre-book/data-integrity/), in Site Reliability Engineering. It says that nobody really wants backups, they want restores. Also covers soft deletion and testing recovery.
- Google, [Canarying Releases](https://sre.google/workbook/canarying-releases/), in The Site Reliability Workbook. Releasing to a small part first and judging it before going on.
- GitLab, [Postmortem of database outage of January 31](https://about.gitlab.com/blog/postmortem-of-database-outage-of-january-31/). A command meant for one server ran on another, and the backups people reached for weren't there.
- Benj Edwards, [Two major AI coding tools wiped out user data after making cascading mistakes](https://arstechnica.com/information-technology/2025/07/ai-coding-assistants-chase-phantoms-destroy-real-user-data/), Ars Technica. One agent moved files into a folder that was never made. Another said a database rollback was impossible, and Jason Lemkin then found that it worked.
- Danilo Sato, [Parallel Change](https://martinfowler.com/bliki/ParallelChange.html). Adding the new version beside the old one, moving over, then removing the old one.
- Simon Willison, [Designing agentic loops](https://simonwillison.net/2025/Sep/30/designing-agentic-loops/). Sandboxes and tightly limited credentials for agents that run commands.
- SQLite, [Using the SQLite Online Backup API](https://www.sqlite.org/backup.html). When a backup restarts, and why it may never finish.
- Anthropic, [Checkpointing](https://code.claude.com/docs/en/checkpointing). What rewinding in Claude Code does and doesn't restore.
