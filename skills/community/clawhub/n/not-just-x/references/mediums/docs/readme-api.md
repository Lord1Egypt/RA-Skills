# README, quickstart and API reference
Use when: READMEs, quickstarts, API references, CLI and SDK docs, configuration tables and tutorials.

## Specific checks
- Read the code, diff, configuration or incident behind the text. Verify each command, path, flag, version, default and behaviour. If you cannot check a claim, say so or turn it into a question.
- Know the audience: a new user needs the smallest working path; an operator needs commands and symptoms; a maintainer needs the decision and trade-offs. Do not mix all three before the install section.
- README: what it is, who it is for, install, the smallest example that runs, then requirements, limits, licence. Quickstart: the one path that works, exact commands, expected output; no background history before the first command.
- API reference: what the call does, arguments, return value, errors, types, defaults, side effects, one example. Cut narration of internals and adjectives such as "powerful".
- Headings name the task or the finding: "Send your first message", "Why the worker restarts at midnight". Not "Overview" or "Introduction".
- Lead each section with the point or command. Keep prerequisites and warnings before the step they affect. Numbered steps when order matters, bullets for lookup, prose when the reason matters.
- Keep commands, flags, versions, paths, URLs, environment variables, config keys, error codes, permissions, numbers and defaults exact. Tested code examples and real output stay; if you edit an example, it must still run.
- Keep the reader's language: Indonesian docs use imperative verbs (*Pasang*, *Jalankan*, *Periksa*), standard technical terms and one consistent *Anda* or *kamu*.

## Avoid
- "Tidemark is a powerful, seamless and robust CLI that empowers developers to effortlessly manage database migrations."
- "production-ready", "blazing fast", "simply", "just", "easily"; a feature wall; a file tree nobody needs; sections for things that do not exist.
- "Overview", "Introduction" and other headings that name nothing.
- Template closers ("Happy coding!", "Semoga artikel ini bermanfaat", "Gimana menurut kalian?") that add no next step.

## Example
Before: "Tidemark is a powerful, seamless and robust CLI that empowers developers to effortlessly manage database migrations."
After: "Tidemark runs database migrations from the command line. Each migration runs in a transaction, except on MySQL."
