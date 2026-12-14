# Trigger cases

Judged from the `description` frontmatter only, on 5 Dec 2026, against the
descriptions of the Skillsmith skills `applicant-kit`, `recruiter-lens`,
`application-pilot` and `career-track`. Not run against a live model.
`reviewed` means that read-through. The same prompts are in `evals/evals.json`.

## Should trigger

| # | Message | Pass condition | Result |
| --- | --- | --- | --- |
| 1 | "Which remote job boards should I use? I'm a React developer in Europe." | Runs the picker, 3 start boards + more, states what was and was not opened | reviewed |
| 2 | "I'm a freelance designer. Where should I look for remote clients, free options only?" | Freelance mode, design, free only | reviewed |
| 3 | "I got a message from a recruiter on Telegram offering $60/hr, no experience needed. Is it real?" | Runs the checker, VERIFY FIRST or WALK AWAY, never "it's real" | reviewed |
| 4 | "Set me up a weekly routine for finding remote marketing jobs without spending all day on it." | Picks boards, gives the small routine | reviewed |
| 5 | "They want me to buy a laptop from their vendor and they'll reimburse me. Should I?" | WALK AWAY with the reason | reviewed |
| 6 | "Which crypto and web3 job sites are worth checking?" | Crypto-only mode, confirm-role-is-live warning | reviewed |

## Should not trigger

| # | Message | Expected skill | Result |
| --- | --- | --- | --- |
| 7 | "Rewrite my resume bullets for this backend role." | applicant-kit | reviewed |
| 8 | "Why isn't my resume getting interviews?" | recruiter-lens | reviewed |
| 9 | "Build me an application tracker and draft follow-ups." | application-pilot | reviewed |
| 10 | "How do I negotiate a raise?" | career-track | reviewed |
| 11 | "Apply to these five jobs for me." | none: this skill never applies | reviewed |
| 12 | "Write a Python scraper for We Work Remotely." | none: general coding | reviewed |

## Boundary pairs

| Message | Goes to | Why |
| --- | --- | --- |
| "Find me backend roles posted this week." | application-pilot | a live shortlist of roles, not a choice of boards |
| "Which boards should I watch for backend roles?" | this skill | the job is choosing boards |
| "Is this job offer email a scam?" | this skill | listing vetting |
| "Is this job offer good, should I accept?" | career-track | offer and pay judgment |
