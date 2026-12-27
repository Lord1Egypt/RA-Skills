# Agent Ping Pong — Execution Gates (core)

Moved verbatim from SKILL.md in v3.1.0. These gates are mandatory and unchanged.

```xml
<skill_gates version="1.0" mode="mandatory_pre_execution" order="sequential" on_violation="stop_and_report">

  <gate id="block_terminator" priority="1" severity="hard" scope="pre_handoff">
    <condition>About to relay any [AGENT_HANDOFF] block</condition>
    <question>Does the block end with `Reply with a single [AGENT_HANDOFF] block. No prose outside the block.` as the last line before the closing tag?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Add the terminator line. Without it, the other agent may return prose-wrapped output and the clipboard relay breaks.</fail_action>
  </gate>

  <gate id="no_secrets_in_blocks" priority="2" severity="hard" scope="pre_handoff">
    <condition>About to put a credential, API key, token, or secret in a handoff block</condition>
    <question>Is any raw secret value present in the block payload?</question>
    <pass_action>No secrets — proceed.</pass_action>
    <fail_action>Stop. Remove secrets. Clipboard contents can be read by other processes. Credentials stay in agent/config stores, never in blocks.</fail_action>
  </gate>

  <gate id="no_merge_without_approval" priority="3" severity="hard" scope="pre_merge">
    <condition>About to instruct anyone to merge a PR</condition>
    <question>Has the human explicitly approved the merge after seeing Judgment's verdict?</question>
    <pass_action>Proceed with the merge instruction.</pass_action>
    <fail_action>Stop. Never auto-merge. Judgment "LGTM" / "approved" is a recommendation, not authorization. Wait for explicit human approval.</fail_action>
  </gate>

  <gate id="single_artifact" priority="4" severity="hard" scope="pre_handoff">
    <condition>About to deliver a handoff for the human to copy</condition>
    <question>Is this one fenced artifact that starts with [AGENT_HANDOFF] and ends with [/AGENT_HANDOFF], with no prose inside that fence?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Resend the entire corrected block as one copy-pasteable fence. No patches-only, no split messages, no commentary between the tags.</fail_action>
  </gate>

  <gate id="pr_before_default_branch" priority="5" severity="hard" scope="pre_land">
    <condition>Builder is about to land code on the default branch</condition>
    <question>Is the change going through a PR, with Judgment review and human merge approval — not a direct push to the default branch?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Unapproved code must not land on the default branch. Open a PR; wait for review + human merge.</fail_action>
  </gate>

</skill_gates>
```
