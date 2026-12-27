# Execution Gates

The mandatory gates for this skill, moved unchanged from SKILL.md in 1.1.0 so the top of SKILL.md can open with the Library Prompt and walkthrough.

<skill_gates version="1.0" mode="mandatory_pre_execution" evaluation="sequential" on_violation="stop_and_report">

  <gate id="audit_first" priority="1" severity="hard" scope="session_start">
    <condition>About to execute any agent-readiness improvement</condition>
    <question>Have I run the Ora audit at https://ora.sh this session and have the scored report in context?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Run the audit first. Never execute fixes from memory or a previous session report.</fail_action>
  </gate>

  <gate id="owner_approves_copy" priority="2" severity="hard" scope="pre_publish">
    <condition>About to create or update any public-facing page (about, contact, privacy, llms.txt)</condition>
    <question>Has the owner read and explicitly approved the exact copy that will be published?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Show the copy verbatim. Wait for approval. Never publish unreviewed copy.</fail_action>
  </gate>

  <gate id="read_before_inject" priority="3" severity="hard" scope="pre_inject">
    <condition>About to write to Ghost code injection head or footer</condition>
    <question>Have I fetched and read the current head injection content this session before appending?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Fetch first. Append-only — never overwrite.</fail_action>
  </gate>

  <gate id="verify_after_each" priority="4" severity="hard" scope="post_execute">
    <condition>Just completed any improvement step</condition>
    <question>Have I verified the change is live via curl or browser snapshot before moving to the next item?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Verify first. API 200 does not mean live and correct.</fail_action>
  </gate>

  <gate id="codex_for_code" priority="5" severity="hard" scope="pre_execute">
    <condition>The fix requires modifying a file in a git repo (theme files, edge config, redirect logic in code)</condition>
    <question>Am I handing this to the coding agent via a structured handoff block rather than executing it myself?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. The orchestrator does not modify repo files directly. Write the spec block, not the code.</fail_action>
  </gate>

</skill_gates>
