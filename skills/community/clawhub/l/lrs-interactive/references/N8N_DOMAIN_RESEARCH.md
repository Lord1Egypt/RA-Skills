# Qualify a company list with public domain evidence

Use the [importable n8n workflow](n8n-domain-research.json) to add DNS, registration and homepage signals to a company list. It delivers source statuses with each result so that a partial report can go to human review. The workflow starts manually, caps its sample at one $0.009 report, and has automatic retries disabled.

1. Import the JSON into n8n. In the HTTP Request node, create an HTTP Header Auth credential with name `Authorization` and value `Bearer YOUR_APIFY_TOKEN`. Store the token in n8n credentials. Keep it out of expressions, inputs and exports.
2. Open **Public domains and report limit** and set the sample domains and maximum number of reports. Use public domain names only. The cap is sent to Apify before the run starts. Use execution history in Apify to resolve a timeout before trying again.
3. Review `sources.dns.status`, `sources.rdap.status` and `sources.website.status`. The homepage profile and technology hints come from the site and should be reviewed before updating a CRM. The Actor does not supply email addresses or verify contacts.
4. After checking a sample, connect a spreadsheet or CRM upstream, collect at most ten domains per invocation, and join returned results by normalized domain. Add a Schedule Trigger only after the workflow owner authorizes the frequency and budget.

To see the workflow's public inputs and output view before connecting n8n, open the [supplier-domain example task](https://apify.com/lrsinteractive/lrs-domain-research/examples/supplier-domain-due-diligence). The example uses public domains and caps a run at two completed reports.

Measure one seven-day placement for domain enrichment. Record Store discovery, workflow imports when observable, external runs, successful reports, and repeat paid usage separately. Exclude operator tests, free runs and unverifiable activity from confirmed customer totals. [Apify Actor](https://apify.com/lrsinteractive/lrs-domain-research)
