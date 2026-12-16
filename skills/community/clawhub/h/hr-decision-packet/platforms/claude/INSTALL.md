# Use with Claude

Claude supports custom skills uploaded as ZIP files.

1. For this source package, download [hr-decision-packet-claude.zip](https://github.com/mwclaw/openclaw-hr-workflows/releases/download/hr-decision-packet-v1.2.0/hr-decision-packet-claude.zip) from [release hr-decision-packet-v1.2.0](https://github.com/mwclaw/openclaw-hr-workflows/releases/tag/hr-decision-packet-v1.2.0). Confirm that the archive's `SKILL.md` frontmatter says `version: "1.2.0"`. Older assets remain historical; a release tag alone does not establish the version inside its ZIP.
2. In Claude, open **Customize → Skills**.
3. Select **+ → Create skill → Upload a skill**.
4. Upload the ZIP and enable **HR Decision Packet**.
5. Start with a synthetic or de-identified scenario.

The version-matched ZIP contains the canonical skill, MIT-0 `LICENSE`, template, written review cases, and synthetic examples. Compare its `SKILL.md` version with the ClawHub version when using both surfaces. It contains no code, dependencies, connectors, credentials, network calls, or real employee or employer data.

Uploaded skills are not visible to colleagues until shared; organization policy controls sharing and publication. The [Claude skills guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude), checked 2026-11-15, documents account prerequisites and the upload and sharing controls. This package's contents do not change those platform requirements.

