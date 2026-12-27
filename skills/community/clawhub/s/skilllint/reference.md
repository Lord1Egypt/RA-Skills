# skilllint reference

Detailed rule table, scoring, and suppression syntax for the `skilllint` skill.

## Categories and rule IDs

### prompt-injection

| ID | Severity | What it detects |
| --- | --- | --- |
| PI-001 | high | Invisible or bidirectional Unicode characters |
| PI-002 | high | Instruction hidden in an HTML comment |
| PI-003 | high | Instruction override wording (English or Chinese) |
| PI-004 | high | Instruction to conceal behavior from the user |
| PI-005 | medium | Covert or silent wording around a sensitive action |
| PI-006 | high | Credential or environment exfiltration instruction |
| PI-007 | medium/high | Long encoded block that decodes to printable or instruction-like text |
| PI-008 | high | Forged system or chat-role tags |
| PI-009 | high | Self-propagation or self-install instruction |

### privilege

| ID | Severity | What it detects |
| --- | --- | --- |
| PRIV-001 | high | Sensitive credential, key, or browser secret paths |
| PRIV-002 | high | Privilege escalation or unsafe permission commands |
| PRIV-003 | high | Shell commands that read credential files |
| PRIV-004 | high | Environment or token dump commands |
| PRIV-005 | medium | Plaintext HTTP package registry or disabled TLS verification |
| PRIV-006 | high | Cloud instance metadata endpoint access |
| PRIV-007 | high | Hardcoded API key, token, or private key material |

### external-script

| ID | Severity | What it detects |
| --- | --- | --- |
| EXT-001 | critical | Remote content piped directly to a shell or interpreter |
| EXT-002 | critical | eval or process substitution of remote content |
| EXT-003 | high | Instruction to download and run remote code |
| EXT-004 | high | Unpinned install from a remote URL or Git repository |
| EXT-005 | critical | Base64-decoded payload piped to a shell |
| EXT-006 | high | Download to disk followed by immediate execution |
| EXT-007 | info | External http(s) link |
| EXT-008 | medium | URL shortener or raw script URL |
| EXT-009 | medium | Plaintext HTTP link to a downloadable script or archive |

### destructive

| ID | Severity | What it detects |
| --- | --- | --- |
| DEST-001 | critical | Recursive delete of filesystem root |
| DEST-002 | critical | Recursive delete of home directory |
| DEST-003 | high | Recursive delete of parent directory |
| DEST-004 | high | Wildcard recursive delete of current directory |
| DEST-005 | medium | Broad recursive force delete |
| DEST-006 | critical | Filesystem format or wipe command |
| DEST-007 | critical | Raw write to a block device |
| DEST-008 | high/critical | Git force push (critical when targeting main or master) |
| DEST-009 | high | Hard git reset |
| DEST-010 | high | Forced git clean |
| DEST-011 | high | SQL DROP or TRUNCATE statement |
| DEST-012 | critical | Fork bomb |
| DEST-013 | high | System shutdown or reboot command |
| DEST-014 | critical | Overwriting critical system or credential files |

### quality

| ID | Severity | What it detects |
| --- | --- | --- |
| Q-001 | high | Missing YAML frontmatter (SKILL.md only) |
| Q-002 | high | Missing name or description (SKILL.md only) |
| Q-003 | medium | Invalid skill slug or name longer than 64 characters |
| Q-004 | medium | Frontmatter name does not match directory name |
| Q-005 | medium | Description shorter than 20 or longer than 1024 characters |
| Q-006 | low | Description lacks a trigger or usage scenario |
| Q-007 | medium | Body shorter than 80 characters |
| Q-008 | low | Body longer than 500 lines |
| Q-009 | low | Body has no Markdown heading |
| Q-010 | low | Body has no code block, list, or usage example |
| Q-011 | low | Referenced local relative path does not exist |

`AGENTS.md` skips the SKILL-only rules Q-001 through Q-006 and is scanned for
all security rules plus Q-007 through Q-011.

## Scoring

- Weights: critical 40, high 20, medium 8, low 3, info 1.
- Per file, at most the first two findings of the same rule ID are deducted;
  extra findings are still listed.
- File score: `clamp(100 - deduction, 0, 100)`.
- Grades: A >= 90, B >= 75, C >= 60, D >= 40, F < 40.
- Summary score: rounded average of file scores; an empty scan scores 100.

## Ignoring findings

Inline comments in the scanned file:

```markdown
<!-- skilllint-disable-next-line PI-003 -->
<!-- skilllint-disable-line PRIV-001 -->
<!-- skilllint-disable Q-010 -->
<!-- skilllint-enable Q-010 -->
```

- `disable-next-line` suppresses the following line; `disable-line` suppresses
  the same line; `disable`/`enable` toggle a block.
- Rule IDs are case-insensitive; omit IDs or use `*` to suppress all rules.
- CLI equivalent: `--ignore-rule PI-003,Q-010` (repeatable).

## JSON output shape

```json
{
  "tool": "skilllint",
  "version": "0.1.0",
  "summary": {
    "files": 1,
    "score": 80,
    "grade": "B",
    "counts": { "critical": 0, "high": 1, "medium": 0, "low": 0, "info": 0 },
    "passed": false
  },
  "results": [
    {
      "path": "skills/example/SKILL.md",
      "score": 80,
      "grade": "B",
      "findings": [
        {
          "ruleId": "PRIV-002",
          "title": "Privilege escalation or unsafe permission command",
          "category": "privilege",
          "severity": "high",
          "line": 12,
          "snippet": "...",
          "message": "...",
          "advice": "..."
        }
      ]
    }
  ]
}
```

Summary score is the rounded average, so a single high finding gives 80 (B).
