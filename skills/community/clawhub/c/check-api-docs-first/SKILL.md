---
name: check-api-docs-first
description: Check up-to-date official documentation and project-pinned versions before writing code that integrates third-party APIs, SDKs, or frameworks, avoiding outdated training memory and hallucinated methods. Trigger when integrating a new library or API, modifying API-dependent code, upgrading or debugging deprecated calls, or whenever uncertain about parameters, syntax, or constraints.
license: MIT
metadata:
  author: cow chan
  repository: https://github.com/cowcfj/workhorse-ai-skills
---

# 📖 Check API Docs First

## Why This Skill Exists

Training data quickly goes stale for fast-moving external APIs and frameworks (e.g., Notion API, Chrome Extension MV3, Next.js, React, Stripe, Cloudflare Workers). Writing integration code from memory often introduces deprecated syntax, wrong parameter names, or nonexistent methods.

Before writing or editing API-dependent code, **verify the exact version pinned in the project, then consult the official documentation or local type definitions for that version**.

**Output language:** Always respond in the user's language, including explanations, caveats, and version citations.

## Trigger & Skip Boundaries

### When to Use
1. **New integration**: Using a third-party library, SDK, REST/GraphQL API, or CLI in the project for the first time.
2. **Modification or extension**: Changing existing external API calls, adopting new endpoints, or adding new parameters.
3. **Upgrade or debugging**: Resolving deprecation warnings, type errors, parameter mismatches, or major version upgrades.
4. **Any uncertainty**: Whenever you are not 100% certain about parameter names, return shapes, constraints, or current best practices.

### When NOT to Use (Skip Conditions)
Skip external documentation lookups in these cases to avoid unnecessary overhead:
- The user has already pasted the complete official documentation or API specification in the conversation.
- You are doing a local refactor around **existing, working** calls without changing the API, parameters, or version.
- The code only uses core language syntax or internal project utilities.

---

## Standard Operating Procedure (SOP)

### Step 1: Verify the Project-Pinned Version (Version Pinning)

Before reading docs, check which version the project actually uses so you do not introduce breaking changes from a newer release:
- Inspect project manifests and lockfiles (e.g., `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `composer.json`).
- If the package is installed locally (e.g., `node_modules/`, `site-packages/`), inspect its type definitions (`.d.ts`) or source signatures directly as ground truth.
- Only consult the latest stable docs when adding a new dependency or calling an unversioned remote REST API.

### Step 2: Follow the Docs Lookup Ladder

Pick the highest available source in your current environment. **Never block the task just because a specific MCP server is missing:**

1. **Platform-specific official docs tool / MCP** (if configured, e.g., an official vendor docs MCP).
2. **General documentation MCP (e.g., Context7)**:
   - First call the library resolution tool (such as `resolve-library-id`) to get the exact library ID. **Never guess a library ID.**
   - Then call the docs query tool (such as `query-docs`, using the actual tool name and schema available in your environment) with the exact ID, a focused single-topic query, and the `version` confirmed in Step 1 (if supported).
   - Keep queries focused on a specific concept (e.g., `"creating a block"`, `"service worker message passing"`) rather than vague terms like `"all"` or `"API"`.
3. **Web Search / Official Docs Fetch**:
   - If no docs MCP is configured, or if the MCP lacks niche or private packages, use web search or page fetch to read official docs (prefer official websites, `llms.txt`, and official GitHub READMEs / release notes).
4. **Stop When No Authoritative Source Is Available**:
   - If there is no network access, no docs tool, and no local types to inspect, stop and explain the limitation to the user, asking them to provide a doc link or paste the specification.

> [!TIP]
> **Query cap**: Try at most 2–3 distinct keyword variations for a single concept. If nothing matches, stop retrying and report to the user that the relevant documentation could not be found.

### Step 3: (Optional) Check Real-World Code Examples

If the official docs leave practical wiring unclear, use a code search tool (such as `exa-code` or an equivalent search tool) to inspect real usage examples.

> [!IMPORTANT]
> **Source authority**: GitHub and Stack Overflow examples frequently target older versions; treat them as structural reference only. Whenever an example conflicts with official docs or local type definitions, **Step 1–2 (official docs and installed version) always win**.

### Step 4: Implement From Verified Docs & Prevent Hallucinations

1. Implement strictly according to the verified docs and version constraints, overriding outdated habits from training memory.
2. **Hallucination Prevention**: If a method, parameter, or option does not exist in the official docs or local types, **never invent it**. Explicitly report to the user that `<method/option>` was not found in `<library>@<version>` official docs, and ask them to verify whether it is misspelled, deprecated, or from another version.
3. **Traceability**: Briefly note the library and version used in your response or change summary (e.g., "Based on `zod@3.23` official docs").

### Step 5: (Optional) Record Gotchas & Version Differences

If you uncover undocumented gotchas or version quirks during lookup and implementation:
- If a knowledge/memory MCP (e.g., Knowledge Graph) is configured in your environment, save the key takeaway there.
- Otherwise, include a brief note in your response to the user. **Never attempt to call an unconfigured MCP tool.**

---

## Hard Rules & Environment Boundaries

- **Never guess third-party APIs**: Do not write unverified method signatures or endpoint parameters from memory.
- **Never install MCP servers mid-task**: If Context7 or another docs MCP is not configured, use the Step 2 fallback path to complete the task. You may add a single non-blocking reminder at the end of your reply (pointing to `INSTALL.md` in the same skill directory), but never modify the user's global Agent configuration on your own.

---

> Part of [Workhorse AI Skills](https://github.com/cowcfj/workhorse-ai-skills) by cow chan.
