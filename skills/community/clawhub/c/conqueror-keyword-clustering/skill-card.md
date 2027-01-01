## Description:

Group keywords into page-level clusters and map each cluster to an existing or new page, flagging cannibalization.

This skill is ready for commercial/non-commercial use.

## Publisher:

[conqueror](https://clawhub.ai/user/conqueror)

### License/Terms of Use:

MIT-0

## Use Case:

SEO practitioners and content teams use this skill to cluster keyword sets, Search Console queries, or domain ranking data into page-level content plans. It maps clusters to existing or proposed pages and highlights cannibalization or consolidation issues.

### Deployment Geography for Use:

Global

## Known Risks and Mitigations:

Risk: The skill can use connected Conqueror projects and Search Console properties, which may expose account-specific SEO data during clustering.

Mitigation: Review which Conqueror projects and Search Console properties are connected before using the workflow.

Risk: Saving cluster tags can modify keyword organization in Conqueror.

Mitigation: Confirm final tag-saving actions before allowing the agent to call save_keywords.

Risk: Clusters based only on similar wording may produce misleading page recommendations.

Mitigation: Use SERP intent checks for important borderline terms and label proposed target pages when existing URL data is missing.

## Reference(s):


## Skill Output:

**Output Type(s):** [markdown, guidance]

**Output Format:** [Markdown summary, table, and page briefs]

**Output Parameters:** [1D]

**Other Properties Related to Output:** [Requires a connected Conqueror MCP server and user confirmation before saving keyword tags.]

## Skill Version(s):

1.0.0 (source: server release evidence)

## Ethical Considerations:

Users should evaluate whether this skill is appropriate for their environment, review any generated or modified files before relying on them, and apply their organization's safety, security, and compliance requirements before deployment.
