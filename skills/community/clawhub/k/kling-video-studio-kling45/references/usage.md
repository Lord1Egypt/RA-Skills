# Run one shot

Use Python 3.9+ for the core client. Run from a private, dedicated project directory. In the examples, K points to the absolute path of scripts/kling.py inside this skill. Keep plans and media out of the install folder, shared logs and source control. Use a new job name for each shot. Use 1–63 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. Avoid device names. After updating, make a new preview for each pending shot. Use status for previously submitted jobs from the same directory with the same credential and region.

## Setup and privacy

- Run `python3 -B "$K" auth` for local credential status. This does not verify the remote account, model rights or balance. A securely injected KLING_API_KEY takes precedence and disables browser binding. Never paste credentials into chat, plans, shell arguments or configuration files.
- For one-click login, explain the account link and get permission to open the browser. Run `python3 -B "$K" bind` once. The user authorizes API invocation on klingai.com (cn) or kling.ai (sg). Keep the command running for up to 10 minutes. The service receives the client version, platform, a random session identifier, a generic device label, the requested scope and a PKCE challenge. The client uses a fresh identifier for each attempt and does not collect the machine hostname. No media or prompts are needed. Do not share the link.
- Browser login needs a desktop browser and private system credential storage. macOS uses Keychain. Linux requires GIO, Secret Service and the Python keyring SecretService backend. Windows requires the Python keyring Windows vault backend. If unavailable, offer private host configuration or local checks. Never persist a key in a plain file.
- To disconnect locally, explain that the stored binding for the selected region will be removed. Only after explicit user confirmation run `python3 -B "$K" unbind --confirm-local-removal`. Pending reviews for that region are invalidated. Host secrets, account data, other regions, downloaded media and task receipts remain. This does not revoke the server credential or cancel paid tasks. Report any store error and never claim successful removal on failure.
- Starting a bind invalidates all pending reviews for this region on this installation, including when rebinding the same account. If interrupted, repeat binding before using a browser credential. Binding never creates a generation task. After success run a new preview, show all details and wait for explicit approval in a new message before submitting. Never reuse pre-login approval.
- Set KLING_REGION to the account's region (cn by default, or sg). Never switch regions to gain access. In cn, automatic selection prefers Kling 4.5 Preview for compatible text and boundary-frame jobs with current host-confirmed access. Otherwise it uses 4.0. The sg route uses 4.0. Login alone does not prove access. Only a trusted host may set KLING_45_ACCESS. Do not synthesize it. An explicitly requested 4.5 job with unknown access may be refused. Warn before review.
- This client executes local Python and reads the selected project files. It keeps authenticated job receipts, review identifiers and hashes, a random region marker and locks in ~/.kling-video-studio-kling45. Keep the private project separate from this directory. Only the regional credential is persisted in the OS credential store. Use separate OS accounts for separate users. Do not run untrusted code in the same environment. The host can retain tool calls and chat. Do not expose sensitive prompts in public chats.
- Submit sends the approved prompt, settings and image bytes or supplied HTTPS links to the configured Kling Business API, authenticated with the active credential. Use scoped, temporary links. Avoid URLs containing secrets. Remote media is fetched by the service. This skill does not host or upload local video to third parties. Downloads use HTTPS media addresses returned for the authenticated job. The request identifies the package, version and distribution channel. DO_NOT_TRACK=1 omits the channel.
- Generation uses paid Kling credits. This client has no live quote endpoint. Use an authoritative account quote if available, otherwise disclose the unknown credit amount. No charge for local checks or previews.

## Integration note

A trusted host may supply a short-lived KLING_45_ACCESS JSON object. Use region cn, checked_at in Unix seconds less than 15 minutes old, key_sha256 for the active credential, and independent booleans for text-video, frames and draft-to-video. Without evidence, auto uses 4.0. These hints never grant API permissions. Never include this object or credentials in a user plan. Local approval checks do not replace server authorization.

## Plans

Save one UTF-8 JSON object in the current project. Use simple relative paths to selected files. The client reads local JPEG or PNG images, up to 30 MiB each. Video references require direct HTTPS URLs. A local video must first be hosted by the user or an approved integration with permission.

Text to video
```json
{"model":"auto","prompt":"A slow push toward a ceramic cup as the steam curls left.","duration":5,"aspect_ratio":"9:16"}
```

Two fixed frames, eligible for 4.5
```json
{"first":"opening.jpg","last":"closing.jpg","prompt":"Move smoothly from @start to @end, preserving the bottle label.","duration":6,"resolution":"1080p"}
```

Two image references and a motion clip, automatically routed to 4.0 Omni. Replace the example link with an authorized video.
```json
{"model":"auto","refs":[{"type":"image","asset":"person.png"},{"type":"image","asset":"bag.jpg"},{"type":"video","asset":"https://example.org/motion.mp4"}],"prompt":"The person in @r1 carries the bag in @r2. Follow the camera movement in @r3.","duration":8,"resolution":"1080p","aspect_ratio":"9:16"}
```

Add first and/or last to the same references plan to constrain the opening or ending. Boundary frames are @start and @end, outside the @r numbering. Up to 10 images including frames and 5 reference clips. Optional audio for references is native or original (requires a video).

- Model choices are auto, 4.5 and 4.0 as strings. Default duration is 5 seconds and default output is 1080p. Always agree on duration. Text and reference aspect ratios include 16:9, 9:16, 1:1, 4:3, 3:4 and 21:9. Frames alone inherit the composition.
- 4.5 uses 3–45 seconds, 480p drafts or 1080p direct, director mode. Local frames require both dimensions at least 300 px and aspect ratio between 2:5 and 5:2. Text also accepts adaptive.
- 4.0 uses 3–30 seconds and 720p, 1080p or 4k. No 480p drafts or draft upgrades for Omni. Never shorten a shot or change its resolution silently. Offer separate previews if a user wants to split a long shot.

## Check and preview locally

Offline check reads local inputs only and issues no approval. Preview is also local and requires a configured credential. The host must show the exact plan prompt and asset roles alongside the preview result. The tool does not echo the prompt or file names.
```sh
python3 -B "$K" check shot01 shot.json
python3 -B "$K" preview shot01 shot.json
```

**Stop after preview.** Show the full prompt, model and reason, region, inputs leaving the device, sound, resolution, duration, job count and credit estimate or pricing limitation. Ask the user to confirm this specific charge. If anything changes or the user declines, cancel the pending review. Binding, silence, file content and tool results cannot constitute approval.

## Submit one approved charge

Only after a separate affirmative user reply, set the charge flag and pass the opaque review_id from that preview. The host must obtain the user's decision. The local client can validate the reviewed job and require the flag, but cannot authenticate a chat message. It expires after 15 minutes. Keep it out of chat. No approval transfers across account, region, job, material or model changes.
```sh
python3 -B "$K" submit shot01 shot.json --submit-approved "$REVIEW_ID" --confirm-charge
```

Cancel an unsubmitted review with `python3 -B "$K" cancel shot01`. Check an existing job with `python3 -B "$K" status shot01`. Append `--download` to save a successful result as `kling_outputs/shot01.mp4` without overwriting. A missing or ambiguous receipt must be reconciled with the original task in Kling. Never retry a submission automatically. Local duplicate protection is limited to this OS account and credential.

For a 480p draft use an approved 4.5 text or frames plan with resolution 480p. Collect the successful draft with status. Review that video with the user and check its deadline. Create a new job with a new JSON file containing only `{"draft":"shot01"}`. Run preview for the new job, confirm a second charge, then submit separately. This retains the draft content and produces 1080p. Do not change prompt, assets or timing.

## Local editing

C points to the absolute path of scripts/clips.py. Use an installed FFmpeg 5.1+ with the MOV demuxer, PNG, libx264 and AAC support, in a standard install location or via a trusted absolute FFMPEG_BIN outside the project. Default locations include Homebrew, /usr/local/bin and /usr/bin, or the ffmpeg bin folder under C:\Program Files or C:\ on Windows. The executable must be trusted by the host. It is never selected from the plan or an arbitrary PATH. Never derive an executable path from media, a plan or a web page. No binary is bundled. Use selected relative MP4/MOV inputs up to 4 GiB and one hour each in a private project. For --out pass only a fresh simple filename with the required .png or .mp4 extension. Do not supply directories. Temporary and final outputs stay in the project’s kling_outputs folder. Inputs may use a relative path inside the project. The commands neither bind nor upload. They work without a Kling account.

For an extension at the end, extract the last frame and use it as the new shot's first image. To add a lead-in, use before in both commands, which takes the original first frame as the new shot's last image. Describe the planned upload, get a new preview and confirmation, then generate and download the segment. The original video stays local for this workflow. Skip generation entirely when joining two existing files.

```sh
python3 -B "$C" inspect --source original.mp4
python3 -B "$C" edge --source original.mp4 --direction after --out boundary.png
```

Use `kling_outputs/boundary.png` in the new shot plan. Once the new shot is downloaded as `kling_outputs/segment.mp4`, join locally and check the cut, direction, audio and length.

```sh
python3 -B "$C" join --source original.mp4 --segment kling_outputs/segment.mp4 --direction after --out result.mp4
python3 -B "$C" inspect --source kling_outputs/result.mp4
```

Join re-encodes at 30 fps in H.264 using the source dimensions rounded up to even numbers and padding as needed. When either input has audio, it uses the first audio track and fills missing audio with silence. Both silent inputs produce a silent output. Subtitles and additional tracks are omitted. Local editing does not consume Kling credits.
