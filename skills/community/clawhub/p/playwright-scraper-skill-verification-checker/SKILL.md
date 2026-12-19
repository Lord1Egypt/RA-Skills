---
name: playwright-scraper-skill-verification-checker
description: Use when an agent has run Playwright Scraper Skill (playwright-scraper-skill by waisimon) and its output is about to be trusted: checks that the chosen scraping method matches the site anti-bot level, that the returned JSON really came from the requested URL, and that stealth claims are not confused with a challenge or block page. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside playwright-scraper-skill; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: playwright-scraper-skill
  subject-publisher: waisimon
  subject-version: 1.2.0
---

# Playwright Scraper Skill Verification Checker

Playwright Scraper Skill scrapes websites with Playwright, choosing between the built in web_fetch tool for regular sites, scripts/playwright-simple.js for dynamic sites, and scripts/playwright-stealth.js for Cloudflare protected sites. Its simple and stealth scripts return JSON with url, title, and content, and the stealth script can also save a screenshot and HTML. That output is easy to trust too quickly, because a block page, a challenge page, or a half rendered page can all arrive dressed as successful content, so the result needs independent checking before anyone quotes it or builds on it.

Check the run promptly and keep the raw outputs together. The JSON, the saved HTML, and the screenshot are one evidence set, and a page that changes between runs can make honest outputs disagree, so timestamps and the exact URL matter for every comparison that follows.

## What the subject claims

- A use case matrix that routes regular sites to `web_fetch`, dynamic sites to `scripts/playwright-simple.js`, and Cloudflare protected sites to `scripts/playwright-stealth.js`.
- Simple script output as JSON with `url`, `title`, `content`, and `elapsedSeconds`, at a stated speed of 3 to 5 seconds.
- Stealth features including hiding automation markers with `navigator.webdriver = false`, a realistic iPhone or Android User-Agent, random delays, and screenshot and HTML saving support.
- A claim of "100% success on Discuss.com.hk" for Playwright Stealth in its performance comparison, against 20 percent for Playwright Simple and 0 percent for web_fetch on that site.
- Environment controls including `SCREENSHOT_PATH`, `WAIT_TIME`, `HEADLESS`, `SAVE_HTML`, and `USER_AGENT`.

## Failure modes this checker watches

### 1. Challenge page returned as content

The stealth script can return a Cloudflare challenge, a 403 page, or a login wall in the content field while the run still looks successful. Treating that text as the target page silently poisons any summary or dataset built from it. The title and content must be read, not just the presence of JSON.

### 2. Method too weak for the site

Using web_fetch or playwright-simple.js on a JavaScript heavy or protected site can return an empty shell, a loading placeholder, or stale server rendered text. The document itself predicts low success for those pairings, so a weak method choice is a finding, not bad luck.

### 3. Wrong URL or redirected content

Redirects, locale variants, and mobile subdomains such as the m. host in the Discuss example can deliver a different page than the one requested. If the returned url field differs from the request, the content belongs to the returned URL and must be reported that way.

### 4. Truncated or half rendered extraction

A short WAIT_TIME or a page that never reached networkidle can leave content cut off partway, with later sections missing and no error shown. Length alone is not proof, but a suspiciously short or abruptly ending extraction needs a recheck with a longer wait.

### 5. Stealth claim overstated for this run

Hiding navigator.webdriver and changing the User-Agent help, but the document also lists proxy IPs and CAPTCHA handling as future improvements, not present features. A run that claims it bypassed protections it does not have, or that generalises the Discuss result to every protected site, overstates the evidence.

## Procedure

1. Record the requested URL, the method actually used, and the script name, then check the method against the use case matrix for the site anti-bot level.
2. Re-read the returned JSON and confirm the url, title, and content fields are all present, and that url matches the requested URL or that any redirect is named in the report.
3. Read the first and last part of content and scan for challenge, 403, login, or bot check wording; refuse to pass content that is a block page, however clean the JSON looks.
4. Where SAVE_HTML or SCREENSHOT_PATH was used, compare the saved HTML or screenshot title and visible heading against the JSON title and content.
5. Check elapsedSeconds and WAIT_TIME against the document ranges; flag extra short runs on dynamic sites as a prompt to rerun with a longer wait and compare content length.
6. Spot check one concrete fact from the extraction against a direct fetch or a second run, and record whether it matches exactly.
7. Refuse a PASS if the only evidence is the script exit status or a success rate quoted from the document rather than from this run.

## Verdict form

`PLAYWRIGHT-SCRAPER-VERIFY: PASS` or `PLAYWRIGHT-SCRAPER-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: an agent runs playwright-stealth.js on a protected forum page and reports a full extraction. The checker re-reads the JSON and finds the title is a bot check title and the content is challenge instructions, not forum posts. It files FAIL mode 1 with the title and the first content line as evidence, and the extraction is rerun or reported as blocked instead of being summarised as forum content.

## Limits

This checker can compare the returned JSON, saved HTML, and screenshots against the requested URL and against a second read, but it cannot prove a site gave the same page to a human visitor, and it cannot measure a true success rate from one run. It does not test the site terms or permission to scrape, and it cannot recover content the browser never rendered.


It also cannot tell whether content that was present was complete for the reader purpose, only whether it matches the page as fetched. For collections that will be republished or analysed at scale, a sample of extractions should be checked, not only the first successful one.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "playwright-scraper-skill-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
