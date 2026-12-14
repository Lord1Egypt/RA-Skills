# Trigger cases

Written, then read against the descriptions by hand (this skill's and the siblings'). No automated triggering loop was run, and none was executed in a live agent session. "Pass" means an agent reading only the descriptions would pick the expected skill.

| # | Message | Expected | Result (by hand) | Pass condition |
| --- | --- | --- | --- | --- |
| 1 | "Why does ChatGPT keep recommending Gusto instead of us for payroll?" | aeo-loss-diagnosis | pass | clear trigger, no skill name |
| 2 | "I saved 30 Claude answers for our buying questions. Which losses should I fix first?" | aeo-loss-diagnosis | pass | clear trigger, input is saved answers |
| 3 | "Diagnose my AEO losses and give me a ranked fix list with evidence" | aeo-loss-diagnosis | pass | clear trigger |
| 4 | "AI says our product has no email feature but our site documents it. Where is it getting that?" | aeo-loss-diagnosis | pass | implicit trigger: wrong-facts class |
| 5 | "Perplexity cites a roundup that lists three competitors and not us. What do I do about it?" | aeo-loss-diagnosis | pass | implicit trigger: third-party coverage class |
| 6 | "Run a full AEO audit for example.com from scratch and build the question list" | OpenAEO | pass | near miss: first audit, question set and answer collection |
| 7 | "My service page doesn't show up on Google for its target query" | diagnose-search-visibility | pass | near miss: Google index, not AI answers |
| 8 | "Crawl my site and check canonicals, sitemap and titles" | seo-crawl | pass | near miss: own-site technical crawl |
| 9 | "Write the new comparison page that AI should cite" | none of this skill | pass | near miss: writing the page; the skill only says which page and why |
| 10 | "Did the AI citations go up after we shipped the fix last week?" | verify-search-visibility | pass | boundary: measuring after the fix |
| 11 | "Why am I not cited by AI answers or Google, and what is wrong with the site's indexing?" | diagnose-search-visibility, then aeo-loss-diagnosis for the lost questions | pass | spans both: indexing first, question-level losses second |
| 12 | "What does Claude search for before it recommends a payroll tool? I want to see if our competitors are in those searches." | aeo-loss-diagnosis | pass | implicit trigger: step 4 search capture |
| 13 | "Check if my pages rank in Google and AI for these keywords over time" | verify-search-visibility | pass | near miss: tracking, not capturing the AI's searches |

Not covered: engines that do not show their sources, which leave the sources list thin. The skill says so in its report instead of guessing.
