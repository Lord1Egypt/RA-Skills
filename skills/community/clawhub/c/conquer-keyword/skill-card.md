## Description:

Conquer a keyword by rewriting the connected WordPress site's best-matching page for it and proposing the change as a reviewable diff with a before/after summary.

This skill is ready for commercial/non-commercial use.

## Publisher:

[conqueror](https://clawhub.ai/user/conqueror)

### License/Terms of Use:

MIT-0

## Use Case:

External users and site operators use this skill to improve an existing WordPress page for a target keyword, compare the proposed title, excerpt, structure, and content changes, and open a reviewable Conqueror revision before anything is applied to the live site.

### Deployment Geography for Use:

Global

## Known Risks and Mitigations:

Risk: The connected Conqueror MCP server can read WordPress content and create proposed revisions.

Mitigation: Install only for projects where that access is acceptable, and review the proposed diff before applying it to the live site.

Risk: SEO rewrites could introduce incorrect, unsupported, or misleading content.

Mitigation: Review the before/after summary and diff, and verify factual claims, links, images, prices, and statistics before applying the revision.

Risk: WordPress editor structure can be damaged if block comments or shortcodes are not preserved.

Mitigation: Preserve Gutenberg block comments and shortcodes from the original post when preparing the proposed rewrite.

## Reference(s):


## Skill Output:

**Output Type(s):** [text, markdown, guidance]

**Output Format:** [Markdown before/after summary with a review link and next-step guidance]

**Output Parameters:** [1D]

**Other Properties Related to Output:** [Produces proposed revisions for human review; it does not apply, publish, or roll back WordPress changes.]

## Skill Version(s):

1.0.0 (source: server release evidence)

## Ethical Considerations:

Users should evaluate whether this skill is appropriate for their environment, review any generated or modified files before relying on them, and apply their organization's safety, security, and compliance requirements before deployment.
