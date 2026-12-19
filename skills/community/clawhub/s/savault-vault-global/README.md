# Savault Global Agent Skill

This [MIT-0 (MIT No Attribution)](LICENSE) documentation-only skill guides an AI coding agent to invoke a user-installed local Savault Global `1.0.0` Node.js CLI with explicit per-step confirmation and least-privilege folder boundaries.

## Manual user setup

1. Download `Savault-Global-CLI.zip` (`v1.0.0`) from the official GitHub release listed in [SKILL.md](SKILL.md), verify its SHA-256 digest (`1624c954617a2be69eeb2bcab8a1386d18d67b2cd5dabac3c65c380c63b057d4`), and extract it to a local folder of your choice (`<cli-dir>`).
2. Confirm Node.js `>=20.18.1` is installed and test read-only status manually: `node "<cli-dir>/bin/savault.js" status --json`.
3. Manually place the `savault-vault-global` folder into your agent client's local skills directory according to your client's documentation.
4. Provide your `<cli-dir>`, target `<library>` folder, and authorized public URLs in your prompt, and confirm each write or optional model step before execution.

Local Markdown archiving (up to 50 cumulative public sources) and local search work on Free Starter without an account. Optional Obsidian/Notion export, organization, and user-configured model Q&A use the local app's Pro entitlement. This skill contains no executable scripts and never stores credentials.

Dream Bridge Labs LLC · https://yourdreamlab.net/apps/savault/
