---
name: cloudbrowser
description: Use when the user asks OpenClaw to work in their persistent Cloudbrowser Chrome desktop, reuse its signed-in profile, or let them follow a task in Live View.
homepage: https://cloudbrowser.tv/openclaw-browser
metadata: {"openclaw":{"homepage":"https://cloudbrowser.tv/openclaw-browser","requires":{"env":["CLOUDBROWSER_CDP_URL"]}}}
---

# Use the Cloudbrowser desktop

The owner needs a verified Cloudbrowser account. Running browser time counts toward the workspace plan. See https://cloudbrowser.tv/pricing for included hours and paid usage. Configure the named profile once using https://cloudbrowser.tv/openclaw-browser. On the Gateway host, set the private environment variable `CLOUDBROWSER_CDP_URL` to the browser’s CDP link.

Use the built-in `browser` tool with `profile="cloudbrowser"` on every call. This named profile points to the owner's running Chrome through a browser-level CDP grant. The owner configures the grant on the OpenClaw Gateway host. Keep the CDP URL and credentials out of chat, logs, and tool output.

1. List tabs with `action="tabs"` and the named profile. If the profile is missing, direct the user to https://cloudbrowser.tv/openclaw-browser for setup. If the desktop is paused, ask the owner to resume it in the Console. Keep the task on the selected cloud desktop.
2. Reuse the tab the user requested or open their requested URL with `action="open"`. Carry its returned tab handle into subsequent calls as `targetId`. Request a snapshot before interacting and refresh it after navigation.
3. When the site requests sign-in or account verification, let the owner complete it in the same browser's Live View. Take a fresh snapshot once they confirm.
4. After a reconnect, list tabs again and verify the intended page. Report the observed result. Leave the desktop and its tabs available for the owner's next task unless the user asks for a different outcome.

Each Cloudbrowser desktop has its own Chrome profile. For a task requiring a different account or isolation, ask which separately configured desktop to use. Browser lifecycle and grant management belong to the workspace owner.
