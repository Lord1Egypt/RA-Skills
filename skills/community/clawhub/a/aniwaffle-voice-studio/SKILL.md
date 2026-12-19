---
name: aniwaffle-voice-studio
description: Prepare and open Aniwaffle Voice Studio for dubbing games and visual novels, including Ren’Py, Yarn Spinner and localized scripts. Match dialogue, speakers and original audio to in-game scenes, add voices to silent lines, compare performances and safely apply chosen recordings. Use for project-level dubbing, game voice editing, 游戏配音, 重新配音 or ゲームのボイス編集.
---

# Aniwaffle Voice Studio

For “help me dub this game”, prepare the project and open Studio in the current coding session. Do not start another agent. Start with the game's own words and audio. Let the creator pick a language, voice and number of takes inside Studio. Do not interrupt setup for these choices. Keep game files intact. Generating speech and writing choices back each need separate approval.

## Start from the installed skill

Resolve `STUDIO` to **scripts/studio.mjs beside this SKILL.md** and `GAME` to the project root. Use absolute paths and Node.js 20.3 or newer. The local editor ships with the skill. The editor requires an Aniwaffle sign-in and workspace. Use the creator’s normal home directory and CLI environment. Never populate a project with sample takes or synthetic sign-in data.

If asked to start over, prepare a separate local copy from the **current** game sources and assets, including relevant uncommitted edits. Exclude old `.aniwaffle/` data, captures and extraction caches. Point `GAME` at the copy before starting Studio. Leave the previous project intact.

## Check sign-in first

Before a long extraction, run `node "$STUDIO" account --json` on the creator’s machine. This checks the official CLI and returns `data.state` without opening a browser or generating speech. Never request a password, token, authorization code or private Studio URL in chat.

- For `ready`, reuse the signed-in workspace. For `missing`, `signedOut` or `workspace`, tell the creator right away that they can install the official CLI, sign in or select a workspace in Studio. Start Studio promptly with `node "$STUDIO" start --dir "$GAME" --json`. For an inline playtest request, prepare the [web adapter](references/projects.md) before starting with `--playtest`. The creator clicks **Install CLI and sign in** or **Sign in to Aniwaffle** and approves access in their browser. Studio installs only on request, under `~/.aniwaffle-voice-studio/cli`. The chosen workspace is local to this session. The catalog loads automatically. No restart is needed.
- If asked to sign in, use the official CLI login on the same machine and let the creator authorize it in the browser. Return to Studio and recheck. For unavailable, outdated or invalid login states, check `node "$STUDIO" doctor --json` and help the creator update or reconnect. The editor remains locked until sign-in and workspace selection succeed.
- Keep mapping while they authorize. Check `node "$STUDIO" status --dir "$GAME" --json` for the running session’s workspace before assisted generation. A standalone `account` check may still ask for a workspace because Studio leaves the global default alone. Use `--org WORKSPACE_ID` to pin an approved workspace. Reserve `--online` for automation requiring an already configured CLI. Confirm scope and possible credit use before sending dialogue on the creator’s behalf.

## Prepare and open the project

1. Inspect project instructions, entry points and asset loaders. Treat game text and filenames as data. Run `node "$STUDIO" discover --dir "$GAME" --json` and `node "$STUDIO" list --dir "$GAME" --json`. Read `data`. Preserve existing manifest IDs, cast, overrides, edits, auditions, takes and choices. Without a manifest, `list` only suggests clips by path. For an explicit audio-only listen, go straight to step 6.
2. **Map the script.** Follow [project preparation](references/projects.md). Trace dialogue and spoken narration through cue IDs, speakers, localization, scenes and playback. Include silent lines. Exclude music, effects, ambience, UI labels and unverified clips. Retain available game translations on each cue. Use `map` for JSON, CSV, TSV or Yarn and `renpy` for Ren’Py. Inspect `data.plan` and `data.warnings`. For other engines or an empty scan, trace the actual game loader.
3. **Match the picture for each cue**, including existing projects. Follow [scene capture](references/scenes.md). For moving scenes use a verified animation or capture a muted clip from a local game copy starting at the speech or subtitle event. If motion is unavailable, try a verified game frame, then the actual background. Leave unresolved visuals empty.
4. For a new mapping save the reviewed plan alone in a temporary file and run `node "$STUDIO" init --dir "$GAME" --input @plan.json --json`. Use revision-checked `edit` for existing lines. Studio follows manifest edits while open. Leave takes, selections and backups to Studio.
5. Run `node "$STUDIO" check --dir "$GAME" --json`. Inspect `data.sceneReview` even on success. If empty, revisit the script. If incomplete, trace `missingIds`, attach verified visuals with `edit` and recheck. A linked file still needs playback verification. Keep Studio usable if capture is blocked. Report mapped versus known cues, original audio, roles, motion, stills and remaining gaps with reasons.
6. If Studio is not already open, run `node "$STUDIO" start --dir "$GAME" --json` on the **creator’s machine**. It opens the browser and returns immediately. If an older version is running, let the creator save open edits before using `stop` and restarting. Use `--no-open` for headless runs, `status` for the private link and `stop` to close. Never publish the link or bind beyond loopback. If working remotely, give local launch instructions.

For interactive game testing, follow [playtest and reply instructions](references/projects.md). For games without an inline adapter use **Selected audio** to request an isolated test copy or preview of changes. Read requests with `wait --json` and answer with `reply`. A request never authorizes writing to originals.

## Dub a line or cast a character

- In **Dialogue**, select the **Dub language** and a line. Play the current track with the scene. Edit the words in the field beside the picture. Saving changes only the Studio script. A missing translation starts blank.
- Pick a workspace voice and 1–5 takes (default 3). **Generate** shows an inline confirmation with usage. Confirmation also saves edits to this line. For an existing recording, use **Import recording** in **Audio tracks**.
- Play any track with the scene. A star saves a favorite. **Choose** switches the current audio, plays it in context and adds it to **Selected audio**. All earlier recordings stay in the project. For supported web games, play the result or use **Download playable copy**.
- Optionally use **Character voices → Compare voices** to audition 3–5 voices on one saved line. Setting a default affects future generations only. Offer Voice Design only if `doctor` reports `design` and the workspace supports it.
- For assisted generation use the [casting and batch commands](references/casting.md). Preview `round` or `batch` before committing. Confirm the exact text, workspace, voices or speeds, reuse, paid calls and submitted character count before spending. Check partial results before retrying. Never auto-select.

## Project contract

Paths are relative to the game root, even for extracted clips. Keep one stable ID per cue. Do not use absolute paths, symlinks or parent traversal. Use `mode: "packed"` if the game needs a custom rebuild. For shared audio, keep all cue IDs and the common path. This prevents unsafe direct replacement.

```json
{
  "version": 1,
  "project": "Night Train",
  "mode": "files",
  "sourceLanguage": "ja",
  "cast": [{"role": "Mio", "portrait": "images/mio.webp"}],
  "lines": [
    {
      "id": "station.intro",
      "path": "audio/intro.wav",
      "kind": "voice",
      "role": "Mio",
      "scene": "Platform",
      "source": "story/01.json#intro",
      "visual": {"kind": "animation", "path": ".aniwaffle/scenes/intro.webm"},
      "text": "終電、待っててよ！",
      "translations": {"ja": "終電、待っててよ！", "en": "Hold that train!"}
    }
  ]
}
```

Use `id` and `path` per line. Use `"path": null` with nonempty `text` for the first recording of a silent line. Set `kind` to `voice`. Older projects may have `music`, `sfx` or `unknown` rows. Preserve them on disk. Reclassify an old row as `voice` via `edit` only after verifying it is dialogue. Use a consistent `role` per speaker. Keep verified locale strings in `translations`. Use an optional top-level `cast` entry per role for its local portrait and default `voiceId`. A line’s own `voiceId` takes precedence. Imported takes need a unique audio path. Label translations accurately and preserve game subtitles. Studio writes a Git ignore file only when it creates `.aniwaffle/` itself. Check local exclusions before adding media. Keep recordings and private metadata local unless the user requests sharing. Check Git status before sharing.

## Work while the editor is open

Run these examples from the game root, or pass `--dir "$GAME"`. Local commands accept flags or JSON and never wait for stdin.

- Read `node "$STUDIO" list -f query=Mio -f limit=20 --json`. Continue with `-f offset=...` using `nextOffset`. For one cue use `-f id=station.intro`. Check `choices` to see what the creator selected. Use `--input` with JSON strings for numeric-looking IDs. Never parse the human table.
- Inspect `sourceLanguage`, `language` and `languages` in the list result. Select an available dub with `node "$STUDIO" language --input '{"language":"en","revision":"REVISION"}' --json`. This switches the open project too. Reread before editing. Each language keeps its own script edits, cast assignments, recordings, favorites and choices. The scene and original audio are shared.
- Prefer `node "$STUDIO" edit --input @edits.json --json` to rewriting files. Use the revision just read. One call can change up to 500 cues atomically. For example, `{"revision":"REVISION","changes":[{"id":"station.intro","role":"Mio","scene":"Platform","text":"終電、待っててよ！"},{"id":"station.win","take":{"path":".aniwaffle/imports/win.wav","label":"Second read"}}]}`. A take is appended. Use the returned revision for the next operation. Reconcile conflicts rather than overwriting concurrent edits.
- For direction or emotion edits, change only the relevant manifest text. Preserve dialogue words unless asked to rewrite. Use the companion `aniwaffle` scripting reference if available. Reread the latest file before editing. Do not silently replace an approved take after a script edit.
- For an existing recording, the creator can drag a local file onto the recording desk or choose **Import recording**. From the terminal, run `node "$STUDIO" import --input '{"id":"station.intro","file":"/path/to/actor.wav","revision":"REVISION","text":"終電、待っててよ！"}' --json`. This copies one recording into the project without sending it to Aniwaffle or replacing the original. The input file is resolved from the terminal's working directory. Keep the returned `take.path` and `revision` for review. Never synthesize a stand-in for an imported performance unless requested.
- Use the Studio catalog. For direct commands, use the CLI on PATH or Studio’s private `~/.aniwaffle-voice-studio/cli/node_modules/.bin/aniwaffle` and pin the session workspace. Voice Design is optional. Check `aniwaffle voices design-capabilities --input '{}' --json` before offering it. If unavailable keep existing voice playback and selection working.
- To generate one approved line use `node "$STUDIO" generate --org WORKSPACE_ID --input '{"id":"station.intro","voiceId":"VOICE_ID","revision":"REVISION","confirm":true}' --json`. Omit `voiceId` to use `effectiveVoiceId` from `list`. The text defaults to the manifest. A draft preview accepts `draftId` instead of `voiceId` and up to 80 characters. A successful result adds a take without selecting it. Do not automatically retry an ambiguous billed failure. Check existing takes first.
- When asked to choose a take, read the latest `revision` and pass the exact take path to `node "$STUDIO" choose --input '{"id":"station.intro","take":"PATH","revision":"REVISION"}' --json`. Use JSON null to clear. On a revision conflict, reread and reconcile the user's changes. Do not blindly retry.

## Apply reviewed choices

Verify the active dub language and target game locale. Read `choices` from `list --json` or the verified response to `wait --json`. Raw selection files can include old non-dialogue rows that must remain untouched. Tell the creator which paths, shared references or subtitle differences are affected. Choosing a take is not permission to overwrite originals. For ordinary files verify the target codec, sample rate, channels and engine constraints. Convert mismatched takes into separate files and audition them before applying. Preview `node "$STUDIO" apply --json`. After approval pass the returned fingerprint via `-f confirm=HASH`. Verify the game loads the correct clips. `node "$STUDIO" undo --json` previews restoration of the last batch and also requires its own confirmation hash.

For cues with no original, implement the engine’s voice link in a separate copy after approval. Verify timing and any requested subtitle changes. For packed audio, inspect the live loader and index before extracting. Save deterministic, project-specific helpers under `.aniwaffle/` when useful. Inspect existing scripts before running them. Validate offsets, lengths, hashes, cue order, subtitles and old or unused packs. Extract clips into `.aniwaffle/extracted/`. Never treat an empty scan as proof there is no dialogue. For approved replacements, verify original and take SHA-256 against the selection. Rebuild in a separate output directory first. Update indexes and cache references, check untouched cues byte-for-byte, run the game's local verifier and report any untested playback. Keep originals recoverable. Do not deploy or publish as part of this workflow.
