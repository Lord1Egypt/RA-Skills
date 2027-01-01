## Description:

Find keyword opportunities for a site: discover seeds, score volume, difficulty and intent, check SERPs, and save the winners. Use when deciding what to target. Requires a connected Conqueror MCP server.

This skill is ready for commercial/non-commercial use.

## Publisher:

[conqueror](https://clawhub.ai/user/conqueror)

### License/Terms of Use:

MIT-0

## Use Case:

SEO practitioners, content strategists, and agents use this skill to turn seed topics, competitor inputs, rankings, Search Console queries, and local SEO signals into prioritized keyword opportunities.

### Deployment Geography for Use:

Global

## Known Risks and Mitigations:

Risk: The skill depends on a connected Conqueror MCP server that may read SEO project data, Search Console performance, rankings, SERPs, and local SEO data for the selected project.

Mitigation: Install and run the skill only when the connected Conqueror MCP server and project access are trusted.

Risk: Saving keyword selections can persist changes to the connected Conqueror workspace.

Mitigation: Follow the skill guardrail requiring explicit user confirmation before calling save_keywords.

## Reference(s):


## Skill Output:

**Output Type(s):** [text, markdown, API Calls, guidance]

**Output Format:** [Markdown recommendation summary and keyword opportunity table]

**Output Parameters:** [1D]

**Other Properties Related to Output:** [May include keyword priorities, SERP caveats, save recommendations, and next actions; missing Conqueror metrics should be shown as unknown.]

## Skill Version(s):

1.0.0 (source: server release evidence)

## Ethical Considerations:

Users should evaluate whether this skill is appropriate for their environment, review any generated or modified files before relying on them, and apply their organization's safety, security, and compliance requirements before deployment.
