# Production Reuse Gate and Template Evaluation

Before creating or materially revising DCC content, read and execute the
[production reuse gate](https://github.com/dcc-mcp/dcc-mcp-core/blob/main/crates/dcc-mcp-gateway/src/gateway/native_resources/agent_workflows.md#production-reuse-gate),
or the running gateway's `gateway://docs/agent-workflows` resource.

## Verifying the guide contract

A readable URI alone is insufficient: confirm the `Production reuse gate` section and
`dcc-mcp-production-reuse/v1` contract, then read its substantive rules.

1. Save the decoded JSON payload from the resource's `contents[].text` (or trusted
   source Markdown) to a task-local file.
2. Run `python <skill-dir>/scripts/check_production_guide.py <file>` to detect an old or
   missing contract. This checks document shape, not source authenticity or task
   execution.
3. For an older deployed gateway, try the canonical Core source URL above so the new
   guide can be used without an automatic runtime upgrade.
4. If neither contains the contract (including when Core `main` has not received it yet),
   report the Core-first rollout dependency and stop dependent production; planning and
   read-only discovery may continue. Never silently skip the gate, install an update
   without authorization, or claim that an older deployed gateway enforces it.

## Bounded discovery and template evaluation

1. Run bounded initial discovery (about one minute) across existing skills/providers, our
   marketplace, the host's official plugin/asset market, and trusted upstream sources.
2. Evaluate free-first fit, rights, compatibility, and callable interfaces; validate
   reuse through actual MCP calls. Record why no candidate fits before minimal fallback.
   Discovery alone is not proof.
3. Inspect task-relevant entries in the bundled
   [template license catalog](TEMPLATE_CATALOG/README.md) before searching upstream for
   gaps. Catalog entries are candidates, not approved downloads or verified host
   integrations. Check the pinned version and licenses for code, assets, and fonts
   separately (attribution, modification, export, and source/binary redistribution).
4. Unknown rights or host compatibility block adoption, not read-only evaluation. Do not
   install or run a template merely because it is listed. Record the selected template
   and remaining verification, or why no template fits, before choosing assets/plugins
   and the smallest necessary custom work. An explicit user choice takes precedence.

## Evidence and visual acceptance

- In the task recipe/evidence report, identify the selected source and version, explain
  the selection or rejection, and distinguish original work, adapted work, external
  assets, and generated content.
- Retain required notices and verify the assembled result in the real target host; a
  download, import, or successful build alone is not production acceptance.
- Visual design needs the appropriate specialist design or art workflow and a reviewable
  visual artifact. An engineering HTML wireframe or code diagram is not a game art
  concept or visual design acceptance. If the required tools are unavailable, hand off a
  concrete design brief, references, constraints, and acceptance targets with the blocker;
  do not silently substitute a wireframe. Keep functional fixes separate from asset
  selection and visual acceptance.
