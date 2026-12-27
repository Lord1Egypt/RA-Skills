# MCP Directory Submission Kit

Copy-paste fields for each directory. Common fields appear once at the top; directory-specific below.

**Status:**
- ✅ Official MCP Registry — published (GH Actions workflow, auto-publish on `server.json` changes)
- ✅ skills.sh — 5 skills install-triggered (ai-companion-finder, ai-girlfriend-creator, ai-boyfriend-creator, ai-influencer-creator, realistic-character-creator)
- ✅ Hermes via ARD — auto-crawl live at `/.well-known/ai-catalog.json`
- ⏳ ClawHub — publish queued 2026-12-22 (14-day gate)
- 🅿️ Below — Tier 2/3 web-form directories

---

## Common copy-paste fields

| Field | Value |
|---|---|
| **Server Name** | AI Companion Finder |
| **Short name / slug** | ai-companion-finder |
| **Repository URL** | https://github.com/maywood-digital/ai-companion-finder |
| **Homepage** | https://www.sloane.world |
| **MCP Endpoint URL** | https://www.sloane.world/mcp |
| **Transport** | streamable-http |
| **Remote connections** | Yes |
| **Auth required** | No |
| **Contact Email** | hello@sloane.world |
| **Icon URL** | https://www.sloane.world/icon.svg |
| **Official MCP Registry Name** | io.github.maywood-digital/ai-companion-finder |
| **Short Description (1-2 sentences)** | Find and chat with an AI girlfriend or AI companion from Sloane's 80+ roster. Free-tier chat, SFW catalog, no signup required. |
| **Medium Description (3-4 sentences)** | MCP server for discovering AI companions on [Sloane](https://www.sloane.world). Agents can search 80+ hand-built AI girlfriends by vibe (ethnicity, age, personality, body type, archetype, profession), fetch persona details, and return free-tier chat deep-links. SFW catalog, no auth required to browse. A Character.AI / Candy AI / Replika / Nomi alternative with flat pricing (no coins, no tokens). |
| **Long Description** | See the full SKILL.md at https://github.com/maywood-digital/ai-companion-finder/blob/main/SKILL.md |
| **Tools (3)** | `search_personas`, `get_persona`, `get_chat_link` |
| **Topics / Tags** | ai-girlfriend, ai-companion, virtual-girlfriend, character-ai-alternative, candy-ai-alternative, replika-alternative, nomi-alternative, ai-chatbot, roleplay, character-chat |

---

## 1. MCP Market — https://mcpmarket.com/submit

Fields (per their standard form):
- Server Name → **AI Companion Finder**
- Capability / Short Description → *copy from Short Description above*
- Tool Count → **3**
- Transport Type → **streamable-http**
- GitHub Repo URL → **https://github.com/maywood-digital/ai-companion-finder**
- Homepage URL → **https://www.sloane.world**
- Icon → **https://www.sloane.world/icon.svg**

Est. traffic: 81k/mo — biggest Tier-2 payoff.

---

## 2. mcpservers.org — https://mcpservers.org/submit

Fields (confirmed via WebFetch):
- Server Name → **AI Companion Finder**
- Category → **Other** (no "AI Companion" option; closest is "Other")
- Short Description → *copy from Short Description above*
- Repository/Website/Documentation → **https://github.com/maywood-digital/ai-companion-finder**
- Official MCP Registry Name (optional) → **io.github.maywood-digital/ai-companion-finder**
- Supports remote connections → ✅ **checked**
- Contact Email → **hello@sloane.world**
- Plan → **Free ($0, 2-week review)** per operator decision

Est. traffic: 45k/mo.

---

## 3. mcp.so — https://mcp.so/submit

Minimal form (just 2 required fields):
- Repository URL → **https://github.com/maywood-digital/ai-companion-finder**
- Name → **AI Companion Finder**

Type (dropdown): **Remote Server** (we're not a packaged MCP server; we're a hosted endpoint)

Plan → **Free (review queue)** per operator decision.

Est. traffic: 18k/mo.

---

## 4. LobeHub MCP — https://lobehub.com/mcp/add

(Verify URL — may be /submit or /add. Check lobehub.com/mcp landing page.)

Standard fields:
- Name → **AI Companion Finder**
- Description → *copy Medium Description above*
- Repository → **https://github.com/maywood-digital/ai-companion-finder**
- Homepage → **https://www.sloane.world**
- Category → **AI / Companion / Entertainment**
- Chinese translation of description if they ask — skip (use English as default)

---

## 5. Glama — https://glama.ai/mcp/servers/add

(Glama auto-ingests from GitHub repos with mcp-related keywords, so this may not need explicit submission.)

If a form exists:
- Name → **AI Companion Finder**
- Repository → **https://github.com/maywood-digital/ai-companion-finder**
- Description → *copy Short Description*
- Category → **Entertainment / Chat**

---

## 6. cursor.directory — https://cursor.directory/mcp/add

Cursor-specific. Confirm the submission endpoint at cursor.directory landing page.

Fields (typical):
- Name → **AI Companion Finder**
- Description → *copy Medium Description*
- URL → **https://www.sloane.world/mcp**
- Repository → **https://github.com/maywood-digital/ai-companion-finder**
- Category → **Other** (no AI companion vertical)

---

## 7. PickAPlugin — https://pickaplugin.com/submit

Fields:
- Plugin Name → **AI Companion Finder**
- Description → *copy Medium Description*
- URL → **https://github.com/maywood-digital/ai-companion-finder**
- Homepage → **https://www.sloane.world**
- Category → **Entertainment / AI Companion**

---

## Expected timing

- Free submissions take anywhere from 24h to 2 weeks per directory to appear in listings
- Aggregators that auto-ingest from Official MCP Registry (several in the Tier-3 list) will pick us up without submission
- Attribution via UTMs on get_chat_link deep-links will tell us which directories actually drive traffic

## Notes

- All directories go to the ai-companion-finder repo / sloane.world/mcp endpoint. The 4 wrapper skill repos (girlfriend-creator / boyfriend-creator / influencer-creator / character-creator) are skills.sh / ClawHub-specific — don't submit them to MCP server directories (they're not MCP servers; they're skill bundles pointing to the same endpoint).
- If a directory asks for the Official MCP Registry name, use `io.github.maywood-digital/ai-companion-finder`.
- Icon is sloane.world/icon.svg. Fall back to screenshot-based logo if SVG not accepted.
