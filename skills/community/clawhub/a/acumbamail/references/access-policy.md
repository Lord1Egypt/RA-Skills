# Acumbamail access policy

An access policy limits which endpoints Acumbamail connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/acumbamail#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Acumbamail: its 39 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create acumbamail --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "*", "path": "api/1/getAutomations"},
    {"method": "*", "path": "api/1/getAutomation"},
    {"method": "*", "path": "api/1/getAutomationSubscriberHistory"},
    {"method": "*", "path": "api/1/getCampaigns"},
    {"method": "*", "path": "api/1/getCampaignBasicInformation"},
    {"method": "*", "path": "api/1/getCampaignTotalInformation"},
    {"method": "*", "path": "api/1/getCampaignClicks"},
    {"method": "*", "path": "api/1/getCampaignLinks"},
    {"method": "*", "path": "api/1/getCampaignOpeners"},
    {"method": "*", "path": "api/1/getCampaignOpenersByBrowser"},
    {"method": "*", "path": "api/1/getCampaignOpenersByCountries"},
    {"method": "*", "path": "api/1/getCampaignOpenersByOs"},
    {"method": "*", "path": "api/1/getCampaignInformationByISP"},
    {"method": "*", "path": "api/1/getCampaignSoftBounces"},
    {"method": "*", "path": "api/1/getCampaignsPublicUrls"},
    {"method": "*", "path": "api/1/getStatsByDate"},
    {"method": "*", "path": "api/1/getTemplates"},
    {"method": "*", "path": "api/1/getTemplatesByName"},
    {"method": "*", "path": "api/1/getLists"},
    {"method": "*", "path": "api/1/getListStats"},
    {"method": "*", "path": "api/1/getListSubsStats"},
    {"method": "*", "path": "api/1/getFields"},
    {"method": "*", "path": "api/1/getListFields"},
    {"method": "*", "path": "api/1/getMergeFields"},
    {"method": "*", "path": "api/1/getListSegments"},
    {"method": "*", "path": "api/1/getForms"},
    {"method": "*", "path": "api/1/getSubscribers"},
    {"method": "*", "path": "api/1/getSubscriberDetails"},
    {"method": "*", "path": "api/1/searchSubscriber"},
    {"method": "*", "path": "api/1/getInactiveSubscribers"},
    {"method": "*", "path": "api/1/getCreditsSMS"},
    {"method": "*", "path": "api/1/getSMSCampaigns"},
    {"method": "*", "path": "api/1/getSMSSubscriberReport"},
    {"method": "*", "path": "api/1/getSMSQuickSubscriberReport"},
    {"method": "*", "path": "api/1/getSMSSimpleReport"},
    {"method": "*", "path": "api/1/getCreditsSMTP"},
    {"method": "*", "path": "api/1/getEmailStatus"},
    {"method": "*", "path": "api/1/getListWebhook"},
    {"method": "*", "path": "api/1/getSMTPWebhook"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/acumbamail#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
