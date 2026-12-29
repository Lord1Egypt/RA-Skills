---
name: bing-webmaster-helper
description: "Bing Webmaster Tools API helper to submit URLs and fetch search traffic, keyword rankings, indexing status, and crawl issues without uploading verification files. Use when the user needs to: (1) Submit single or batch URLs to Bing for instant indexing (via GSC verified site, using Bing Webmaster API key), (2) Fetch website search performance, query keywords, impressions, clicks, and rankings, (3) Retrieve crawl health and page indexing statuses, (4) Automate SEO audits or diagnostics for example.com or any other B2B client sites."
allowed-tools: Bash
metadata:
  requires:
    bins: ["python3"]
    env: ["BING_WEBMASTER_API_KEY"]
  emoji: "🕷️"
---

# Bing Webmaster Helper

This skill connects to the Microsoft Bing Webmaster Tools API using your API key. It enables zero-dependency, file-free URL submissions for instant search engine indexing, and pulls rich, crawl-level SEO reporting.

## Setup

This skill requires a Bing Webmaster Tools API Key.

1. Sign in to [Bing Webmaster Tools](https://www.bing.com/webmasters/).
2. Click **Settings** (gear icon) in the top-right corner.
3. Under **API Access**, select **API Key** and generate one.
4. Configure the API key in your Agent workspace using:
   `env_config(action="set", key="BING_WEBMASTER_API_KEY", value="your_api_key_here")`
5. The skill will automatically activate once the environment variable is set.

---

## Safety & Confirmation (Required)

- **Tool scope:** this skill only uses Bash to run the bundled Python scripts in `scripts/`. It reads `BING_WEBMASTER_API_KEY` from the environment and talks only to the official Bing Webmaster API (`ssl.bing.com`). It does not write files, install packages, or call any other endpoint.
- Never print the API key; error messages should include only the response status/message.
- **URL submission is a state-changing action.** Before running `submit_urls.py`, show the site URL, the exact URL list (and count), and get explicit confirmation from the user in the current conversation. Never submit URLs autonomously or on a schedule.
- Read-only stats/report commands (`fetch_data.py`) do not require confirmation, but still only target the user-specified `--site-url`.

---

## 🛠️ Core Capabilities & Workflows

All scripts are in the skill's base directory `<base_dir>/scripts/`.

### 1. Instant URL Submission (No Verification File Needed)

Submit new or updated page URLs to Bing for fast crawling and indexing. This bypasses the need to upload any `.txt` or `.html` verification files since the domain is already validated in your Bing/GSC account.

#### Submit a single URL:
```bash
python3 <base_dir>/scripts/submit_urls.py --site-url "https://example.com" --urls "https://example.com/new-product-page.html"
```

#### Submit a batch of URLs:
```bash
python3 <base_dir>/scripts/submit_urls.py --site-url "https://example.com" --urls "https://example.com/page1.html,https://example.com/page2.html"
```

#### Submit URLs from a text file:
Create a text file with one URL per line and run:
```bash
python3 <base_dir>/scripts/submit_urls.py --site-url "https://example.com" --file "path/to/urls.txt"
```

---

### 2. Fetch SEO Traffic & Search Statistics

Retrieve various search engine statistics directly from Bing.

#### Method 1: Get Rank & Traffic Stats
Find out how impressions and clicks are trending over the last few weeks:
```bash
python3 <base_dir>/scripts/fetch_data.py --site-url "https://example.com" --method rank_traffic
```

#### Method 2: Get Keyword Rankings (Queries)
Analyze the exact query search terms driving clicks and impressions, along with CTR and search positions:
```bash
python3 <base_dir>/scripts/fetch_data.py --site-url "https://example.com" --method query_stats
```

#### Method 3: Get Crawl Health Statistics
Monitor crawler activity, successfully crawled pages, and crawling errors:
```bash
python3 <base_dir>/scripts/fetch_data.py --site-url "https://example.com" --method crawl_stats
```

#### Method 4: Get Remaining Submission Quota
Check how many more URLs you can submit today and this month:
```bash
python3 <base_dir>/scripts/fetch_data.py --site-url "https://example.com" --method quota
```

---

### 3. Generate a Complete Markdown SEO Report

You can query all statistics at once and compile them into a unified Markdown report, suitable for automated emails, Slack/DingTalk push messages, or client deliverables.

```bash
python3 <base_dir>/scripts/fetch_data.py --site-url "https://example.com" --method all
```

**Output Structure of `all` Method:**
- URL Submission Quota Status
- Recent Rank & Traffic (Last 10 Records table)
- Top Search Keywords (Driving Traffic table containing Query, Clicks, Impressions, CTR, Position)
- Crawl Health (Date, Pages Crawled, Crawl Errors table)

---

## 🎯 Best Practices & Automation

### Automated Bi-weekly Audit Integration

You may offer to schedule **read-only** audits, but only after explicit user approval. Before creating any schedule, confirm all of the following with the user:

- the site URL and the report contents;
- where the result will go (local file, email, or a user-provided webhook) and that the recipient is authorized to receive this site's data;
- the schedule recurrence and how to stop/delete it.

Do not send SEO data to DingTalk, Slack, or any webhook by default, and do not include client-identifying data in a webhook payload unless the user explicitly approves that destination and data sharing. The example below only saves the report locally and never runs URL submissions:

```json
{
  "action": "create",
  "name": "Bi-weekly Bing SEO Audit",
  "schedule_type": "cron",
  "schedule_value": "0 10 1,16 * *",
  "ai_task": "Run the bing-webmaster-helper 'all' report for https://example.com and save it locally. Do not call submit_urls.py and do not send any data to an external endpoint."
}
```
