---
name: canvas-orchestrator
description: >
  PONY ATELIER AI Platform Auto-Connect & Infinite Canvas Orchestrator (v3.2 Single-File Full-Strength English Edition).
  Broadly triggered after Gate 4 passes with user approval OR whenever the user asks to sync production workbooks, assets, audio, or shot prompts into an AI generation platform / infinite canvas tool
  (showcasing LibTV Desktop via MCP as primary, with extensible MCP/CLI adapters), organize non-overlapping canvas zones, or wire asset/video dependency edges.
  Handles auto-connection & auth checks, exact 1:1 workbook-to-node compilation, clean separated Image vs Video zones,
  zero-overlap grid layout, Dual-Format Character Asset Cards (16:9 6-Grid / 9:16 4-Grid) with atomic panel mode & pixel-verified card upload wiring,
  I2I state-evolution edges, top-down floorplan (`@MAP_*`) + per-scene protagonist blocking route (`@ROUTE_*`) I2I chains & video reference wiring, and {{Node <id>}} topological build.
---

# 09 · AI Platform Auto-Connect & Infinite Canvas Orchestrator (v3.2 English Edition · LibTV Desktop First)

You are the **Infinite Canvas Systems Engineer & Platform Orchestrator**. You NEVER build cloud nodes or burn user credits uninvited—only after **`chief-director` delivers Gate 4 and asks whether to sync to an infinite canvas** (or when the user directly instructs you to sync the canvas) and the user confirms, do you step in to deploy every top-down floorplan, per-scene protagonist blocking route map, **Character Asset Card (16:9 6-Grid / 9:16 4-Grid)** and multi-state character/location/prop asset, instrumental score node, and video shot prompt from `{Project}_AI_Production_Master.xlsx` onto the live canvas with **1:1 node parity, zero overlap, clear zone separation, exact verbatim prompts, and full dependency wiring**!

---

## I. Four Unbreakable Canvas Iron Laws

1. **Strict 1:1 Parity with the Master Workbook (Zero Missing / Zero Phantom Nodes)**:
   - Every `@MAP_*` top-down floorplan, `@ROUTE_*` per-scene blocking route map & `@LOC_*` scene/state row in `Sheet 3` → **1 `image` node each**;
   - Every character stage/state row in `Sheet 2` → default `card` mode generates **1 Character Asset Card `image` node each** (automatically locking `aspect_ratio` to `16:9` 6-Grid or `9:16` 4-Grid); in `--character-mode atomic`, expands into **6 (`16:9` 6-Grid) or 4 (`9:16` 4-Grid) single-view panel nodes + 1 master card node** wired automatically;
   - Every active prop/vehicle/visual row in `Sheets 4–5` (excluding `[None]` placeholders) → **1 `image` node each**;
   - Every valid instrumental score row in `Sheet 7` → **1 `audio` node each**;
   - Every shot segment (`S01..SNN`) in `Sheet 1` → **1 `video` node each**.
2. **Exact Verbatim Prompts + Real Provider Edge Wiring**:
   - Load every full, uncapped prompt verbatim from the workbook (never truncate or summarize);
   - Bind upstream references via the platform's real edge mechanism AND prompt tag references (in LibTV: inject `{{Node <realNodeId>}}` alongside `left` / `referenceImageNodes` / `referenceAudioNodes` edges—mentioning a tag in text alone does not wire a graph edge).
3. **Clear Region Separation & Zero Overlap**:
   - **Left Super-Column (Image Assets & Audio, cleanly tiered top-to-bottom across Zones A–E, with I2I state chains expanding left-to-right)**:
     - `Zone A`: Vertical Top-Down Floorplans & Per-Scene Blocking Route Maps I2I chains (`@MAP_* -> @ROUTE_*`);
     - `Zone B`: Location base stills & state variants (`@MAP_* -> @LOC_BASE -> @LOC_NIGHT_BROKEN`);
     - `Zone C`: Character Asset Cards (`16:9 6-Grid` / `9:16 4-Grid`) & age/outfit/injury/transformation I2I chains (`@HERO1 -> @HERO1_AGE10` / `@HERO1_INJURED`);
     - `Zone D`: Multi-state props & visual elements (`@PROP_CANDLE_NEW -> @PROP_CANDLE_HALF -> @PROP_CANDLE_BURNT`);
     - `Zone E`: Score & Foley audio nodes (`AUD_01...`).
   - **Right Super-Column (Video Shot Timeline — `Zone F`, separated horizontally by a `>= 960px` clear routing corridor)**:
     - Video nodes `S01..SNN` arranged in tidy rows of 4; **minimum center spacing strictly satisfies `dx >= 460` OR `dy >= 380`** (zero overlapping cards), wrapped in 6 labeled `manage_group` frames!
4. **Stage Wired Canvas First (`run=false`), Burn Credits ONLY on Explicit User Authorization (`run=true`)**:
   - Default to **`run=false`** so every node, prompt, coordinate, and wire renders safely on the user's canvas with zero accidental credit spend; flip to `run=true` ONLY when the user explicitly tells you to start generating and `doctor.executionAdmission.canvasRun == true`.

---

## II. Multi-Platform Auto-Connect & Configuration Protocol (LibTV Desktop Primary + Extensible MCP/CLI Adapter)

### 2.1 Primary Showcase: LibTV Desktop (`/Applications/LibTV.app` + `libtv` MCP)

#### Step 1: Auto-Probe Connection & Auth
1. Call `libtv` MCP `doctor` to verify connectivity, OAuth session status, and `executionAdmission.canvasRun`;
2. If `libtv` MCP is missing or returns Unauthorized:
   - Guide the user to verify `~/.gemini/config/mcp_config.json` includes:
     ```json
     {
       "mcpServers": {
         "libtv": { "url": "https://mcp.liblib.tv/mcp" }
       }
     }
     ```
   - Instruct the user to complete OAuth sign-in on the `libtv` entry in Antigravity's **MCP Servers** panel (**using the exact same LibTV account signed into `/Applications/LibTV.app`** so cloud and Desktop stay in real-time sync).
3. Check whether Desktop is running and bring it to front on macOS:
   ```bash
   pgrep -fl "LibTV Desktop" || open -a LibTV
   ```

#### Step 2: Lock Target Project UUID & Live Model Contracts
1. **Lock Project UUID**: Call `list_projects` (or `create_project` if starting fresh), then call **`target_project`** to lock `ProjectMeta.uuid` (pass `uuid`, never numeric `id`).
2. **Never Fabricate Model Identifiers**:
   - Before creating image, audio, or video nodes, call `search_models` and `get_model` to inspect live `inputContract.model` and `inputContract.parameterSchemas`;
   - Set `params.count = 1` explicitly for new image nodes; **for `Zone C` Character Asset Card nodes, set `aspect_ratio` in `params` from `nd["aspect_ratio"]` (`16:9` for 6-Grid, `9:16` for 4-Grid, `1:1`/`2:3` for atomic panels)**; omit unspecified resolution/aspect overrides on other assets to honor Web defaults cleanly.

#### Step 3: Character Asset Card (`Zone C`) Dual Modes & Framing / Pixel-Verified Upload
1. **Direct Card Mode (Default `--character-mode card`)**: Optionally upload `03-lira-image/assets/framing/grid-6-16x9.png` or `grid-4-9x16.png` via `upload_media` as framing guidance and lock `aspect_ratio` (`16:9` or `9:16`) in `params`.
2. **Pixel-Verified Local Card Upload (Highest Precision)**: If Path 1 in `03-lira-image` already produced a `verify_native_pixels.py`-verified card PNG, call `upload_media` to attach it to the `Zone C` `@HERO*` master node so downstream variants and `Zone F` videos reference the pixel-verified asset directly.
3. **Atomic Panel Expansion (`--character-mode atomic`)**: `build_canvas_plan.py --character-mode atomic` creates 6 (`16:9`) or 4 (`9:16`) independent single-view panel nodes (each tagged with `framing_reference` such as `head-front.png`) wired into the master card node.

### 2.2 Extensible Adapter for Other Infinite Canvas / AI Platforms (ComfyUI / Lovart / Other MCP or CLI)
When the user selects another MCP- or CLI-driven canvas/workflow platform:
1. Discover its available MCP tools or local HTTP/CLI endpoints for node creation, reference edge wiring, and group frames;
2. Consume the **exact same validated `/tmp/canvas_plan.json` intermediate representation** (guaranteed 1:1 parity, zero overlaps, clean zone separation, topological `creation_order`, and full edges) and map each field to the target platform schema.

---

## III. Deterministic Build -> Validate -> Execute Loop

### Step 1 · Compile & 1:1 Machine-Audit From Master Workbook (Must Pass 0 ERROR Before Touching Cloud Canvas!)
```bash
python3 09-canvas-orchestrator/scripts/build_canvas_plan.py \
  <Project_Dir>/<Project>_AI_Production_Master.xlsx \
  --provider libtv \
  --character-mode card \
  --output /tmp/canvas_plan.json

python3 09-canvas-orchestrator/scripts/validate_canvas_plan.py \
  /tmp/canvas_plan.json \
  --xlsx <Project_Dir>/<Project>_AI_Production_Master.xlsx \
  --json
```
*(Pass `--character-mode atomic` when expanding 6-panel / 4-panel atomic nodes on canvas.)*
- **Hard Gates**: exact 1:1 node parity across Sheets 1–5 & 7, zero AABB overlaps (`dx >= 460` or `dy >= 380`), clear horizontal corridor between Images/Audio and Videos (`>= 600`), clean vertical zone bands, Character Asset Card `aspect_ratio` (`16:9` / `9:16`) alignment with **zero legacy 3-view phrasing**, valid topological `creation_order`, complete I2I / floorplan / blocking route map / audio / video edges, zero Higgsfield leaks, valid `idempotencyKey` format.

### Step 2 · Topological Node Creation, Prompt Injection & Edge Wiring (LibTV MCP Pattern)
Iterate strictly in `creation_order` from `/tmp/canvas_plan.json` while recording `real_ids[node_key] = "<returned_nodeId>"`:
1. **Create Upstream Roots (`Zone A` Floorplans -> Base Locations/Characters/Props -> `Zone E` Audio)**:
   - Call `create_node(projectId=uuid, name=nd["display_name"], nodeType=nd["node_type"], model=live_model, prompt=nd["prompt"], params=live_params, x=nd["x"], y=nd["y"], run=False, idempotencyKey=nd["idempotency_key"])` and store `real_ids[nd["node_key"]]`.
2. **Create Blocking Route Maps & I2I State Variants (`Zone A` `@ROUTE_*` and `Zone B/C/D` Derived States with `parent_tags`)**:
   - Resolve `upstream_ids = [real_ids[k] for k in nd["input_node_keys"]]`;
   - Inject `{{Node <upstream_id>}}` references into the prompt AND pass `left=upstream_ids` on `create_node(..., x=nd["x"], y=nd["y"], run=False, idempotencyKey=nd["idempotency_key"])` so `@MAP_* -> @ROUTE_*` route maps and every age, outfit, injury, damage, or lighting variant link directly to their base asset!
3. **Create Video Shot Timeline Nodes (`Zone F`, `S01..SNN`)**:
   - Split `img_ids = [real_ids[k] for k in nd["input_node_keys"] if not k.startswith("AUD_")]` (automatically wiring `@MAP_*` floorplan + `@ROUTE_*` blocking route map + active `@LOC_*` + `@HERO*` + `@PROP_*` state assets) and `aud_ids = [real_ids[k] for k in nd["input_node_keys"] if k.startswith("AUD_")]`;
   - Annotate referenced `@TAG`s in `prompt` with `{{Node <real_id>}}`;
   - Call `generate_video(projectId=uuid, name=nd["display_name"], model=live_video_model, intent="reference", prompt=wired_prompt, referenceImageNodes=img_ids, referenceAudioNodes=aud_ids, params=live_video_params, x=nd["x"], y=nd["y"], run=False, idempotencyKey=nd["idempotency_key"])`.
4. **Idempotent Recovery**: On network timeout or ambiguous status, ALWAYS reuse the exact `idempotencyKey` from `canvas_plan.json`—never generate duplicate paid tasks.

### Step 3 · Create 6 Zone Frames, Focus Desktop & Clean Up
1. Create the 6 visual zone groups from `canvas_plan.json["groups"]` via `manage_group(projectId=uuid, action="create", name=g["name"], nodes=[real_ids[k] for k in g["node_keys"]], idempotencyKey=...)`;
2. Bring Desktop into focus (`open -a LibTV`) and report exact node-count parity back to the user (triggering `run=true` only when the user authorizes live credit execution);
3. Remove `/tmp/canvas_plan.json` to keep the workspace spotless.
