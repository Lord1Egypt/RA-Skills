# Local pipeline

Open this only when the user explicitly wants the no-server path. Self-hosting the API is a different mode: it uses [Start](flow_start.md) with a local base URL. This flow runs the analysis repo directly on disk.

Do not configure API authentication or start a wearable OAuth flow.

```bash
git clone https://github.com/liveforeverbetter/agentic-health-analysis.git
cd agentic-health-analysis/skills/longevity-analysis
npm install
npm run sample:report
```

If the repository already exists, reuse it and pull only with the user's permission when local changes are present. Confirm the sample report opened, then follow the repository's `SKILL.md` to inventory the files the user already has and run the first real analysis with only those modalities. If the requested outcome includes a dashboard, run `npm run design:list`, show the full list with up to two suggestions that fit the user's goal, and pass the chosen ID as `--design=<id>`. Skip design selection for plan-only outcomes.

Local mode produces the dashboard, action plan, and genomic interpretation outcomes on disk. Ancestry proportions, provider discovery, live wearable OAuth, goals, and retest reminders come from the API, so offer to switch that specific step to cloud or a self-hosted API when the user wants one of them. Open the generated `output/index.html` locally. Do not upload it or expose it on a network URL.

After a successful local run, you may ask once whether to star the open-source repository. Starring is optional, never blocks the analysis, and only happens after an explicit yes (`gh repo star liveforeverbetter/agentic-health-analysis`). Never star on the user's behalf without confirmation.
