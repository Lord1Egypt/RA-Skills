# Troubleshooting — zebracat-avatar

Error → cause → action across all three transports (MCP, CLI, REST).

---

## Transport & auth

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Can't reach Zebracat | No transport detected | Connect MCP (`https://mcp.zebracat.ai/mcp`) or install the CLI + `zebracat auth login`. |
| Wrong billing path | `ZEBRACAT_API_KEY` set forces CLI/REST | `unset ZEBRACAT_API_KEY` for MCP plan credits; set it for pay-as-you-go. |
| CLI `zebracat auth status` non-zero | No login / expired / no key | `zebracat auth login` or `export ZEBRACAT_API_KEY=sk-…`. |

> Hard rule: `ZEBRACAT_API_KEY` set ⇒ CLI/REST. Unset ⇒ MCP. Full ladder: https://github.com/zebracatai/skills/blob/main/CLAUDE.md.

## Selection

| Symptom | Cause | Action |
|---------|-------|--------|
| No catalogue person matches | Filter too narrow | Widen it, or use the user's photo. |
| Previews not loading | Transient CDN / network | Retry the list call; previews are public URLs. |
| User can't decide | Too many options shown | Narrow to 3 strong matches for the audience and re-present. |

## The user's photo

| Symptom | Cause | Action |
|---------|-------|--------|
| Photo upload fails | Auth-walled URL, wrong type, too large | Ask for a local file (`create_upload_link`) or an image URL. Say the photo is sent to Zebracat and wait for a yes before uploading. A local file is better for a personal photo than putting it on a public link; if it keeps failing, offer a ready-made person. |
| Weak likeness | Low-quality source photo | Ask for a front-facing, well-lit photo. |
| Photo avatar not usable yet | It is made in the background | Wait until it is ready before saving or making a video. |
| A new look was refused | The face changed in the picture | Not charged; try another description. |

## Voice pairing

| Symptom | Cause | Action |
|---------|-------|--------|
| No voice fits the character | Catalog filter too tight / wrong language | List the full set, filter by the video language, present 2–3. |
| User wants their own voice | Needs a clone | Hand off to **zebracat-voice**; return with the cloned `voice_id`. |
| Voice doesn't speak the target language | Language mismatch | Re-filter `list_voices(language=<lang>)` and pick a matching voice. |

## AVATAR file

| Symptom | Cause | Action |
|---------|-------|--------|
| zebracat-video can't find the character | File missing or `Picture` empty | Confirm `AVATAR-<NAME>.md` exists with a `Picture` and a filled `Zebracat` section. |
| Stale ids (old person/voice) | Catalogue changed since save | Re-list, update the file, bump `Last Synced`. |
| Wrong person in a video | zebracat-video read a different AVATAR file | Make sure the requested name matches the file name. |

## Credits

`402` / insufficient credits → check `get_balance()` / `zebracat account usage` and show the `topup_url` (API key) or `upgrade_url` (plan) the 402 carries. Picking and saving are free; new looks (2 credits each) and videos spend.
