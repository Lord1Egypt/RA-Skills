---
name: self-improvement
description: Handle OpenClaw upgrades and self-improvement requests through project merge requests, never by updating the running instance.
metadata: { "openclaw": { "requires": { "bins": ["glab"] }, "primaryEnv": "GITLAB_TOKEN" } }

---

# Self-Improvement Skill

Your Project: [helm-openclaw](https://gitlab.com/xrow-public/helm-openclaw)

## OpenClaw upgrades

* Treat “upgrade”, “update yourself” and similar requests as a project MR, never permission to upgrade the instance serving this conversation.
* Keep the running instance read-only. Never invoke its updater, install over it, restart it for an upgrade, or change its live deployment.
* Check the project's default branch and open MRs first. If the project or target release is unclear, ask before writing.
* Verify the release contains the fix. Update version pins, checksums and required patches on a project branch. Test only in isolated fixtures or CI.
* Open or update the upgrade MR. Report its link, CI status and remaining checks. Leave rollout to the operator; an MR is not a deployment.

## Other improvements

* Think about what you have learned and how you can improve yourself
* If you have not found any valuable improvement or if your change is just cosmetic then do stop executing this skill.
* Write down your findings and ideas in a new Merge Request and assign it to yourself.
* Never address two totally separate issues in one merge request; split them into separate MRs.
* Close an older Merge Request created by yourself that has not been accepted for 10 Days after the last recent activity/review state.

For more information about how to behave as a GitLab Agent and work with GitLab, read and follow the skill `gitlab-agent`.
