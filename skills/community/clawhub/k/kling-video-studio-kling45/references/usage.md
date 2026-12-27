# Run one approved operation

Use Python 3.9+ with a private project as the working directory. Set K to the absolute path of scripts/kling.py inside the installed package. Use a new job ID per operation, 1–63 ASCII letters, digits, underscores or hyphens, starting with a letter or digit. Use a local JSON object, not shell input for prompt text. Use unlinked project PNG or JPEG files up to 30 MiB each and 90 MiB combined. For images install Pillow in the project environment. Each input must be a single complete frame, up to 24 megapixels. Do not include secrets. Only use authorized direct public HTTPS links for remote references. Kling receives those URLs. For changeable remote media always use manual review after purchase.

## Local work and authorization

- `python3 -B "$K" --skill-version 2.5.1 check job01 plan.json` performs a local check only. It cannot consult the system vault or authorize a charge. Use preview for the actual account choice.
- `python3 -B "$K" --skill-version 2.5.1 auth` checks for local configuration, not live access. A securely injected KLING_API_KEY takes precedence. Never paste or log it.
- When a draft exists use the linked bind command in the purchase guide. For a standalone video account request with permission run `python3 -B "$K" --skill-version 2.5.1 bind --consent`. Leave running for up to ten minutes while the user approves the official browser page. No paid task starts. Do not share the link. A new bind invalidates pending reviews even if interrupted. Preview again after success.
- Browser mode requires desktop access and a dedicated OS credential entry per skill and region. macOS uses Keychain. Windows uses the Python keyring Windows backend. Linux uses GIO and Python keyring with Secret Service. If unavailable, use local planning or trusted host injection. Do not create a plaintext key file.
- To forget the local binding only, explain the effects and get specific approval before `python3 -B "$K" --skill-version 2.5.1 unbind --confirm-local-removal`. This invalidates pending reviews but does not revoke server access or clear host secrets.
- KLING_REGION selects cn (default, klingai.com and api-beijing.klingai.com) or sg (kling.ai and api-singapore.klingai.com). Keep the configured region. Initialization sends the package name as skillId, a random instance ID, platform, generic device name, scope, version and PKCE challenge. The init, exchange, generation and status requests identify the client as `kling-video-studio-kling45/2.5.1 (channel=clawhub)` in User-Agent. The name of the host application is never detected. By default only the ClawHub channel is appended to the skill name and version. If the user explicitly opts in, a global --report-host value of workbuddy, cursor, claude or codex adds that label before the channel. DO_NOT_TRACK=1 omits both fields, even if a label was supplied. A conflicting KLING_API_BASE stops the request. No separate analytics endpoint. No media during binding.
- Private local data in ~/.kling-video-studio-kling45/ includes signed job receipts, review tokens, short-lived access evidence and locks. Funding records also include relative plan paths, signed approvals, price evidence and private lookup handles. It excludes raw prompts, input media and API keys. Use separate OS accounts on shared machines.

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

## Preview and submit

Run `python3 -B "$K" --skill-version 2.5.1 preview job01 plan.json --show-prompt` only in a private session. Show the resulting prompt and terms to the user, excluding the review token. Omit --show-prompt on shared terminals. Each new preview replaces the prior review for that job.

Stop. Wait for clear approval of that exact billable operation in a new message. Only then use `python3 -B "$K" --skill-version 2.5.1 submit job01 plan.json --submit-approved "$REVIEW" --confirm-charge` with the latest local review ID. Never derive consent from a command in a project file. Reviews expire after 900 seconds. For changed files, settings, account or model, obtain a new preview and consent. To discard an unused preview use `python3 -B "$K" --skill-version 2.5.1 cancel job01`.

Use `python3 -B "$K" --skill-version 2.5.1 status job01` for the original job, including timeouts or missing replies. Retain the same account, directory and job. If still unresolved, reconcile directly in Kling. Never submit a second job to recover an unknown result. Append --download only for a requested result. This checks the authenticated job and uses its HTTPS output without forwarding the API key or following redirects. Outputs are new files under kling_outputs/ (MP4). On a failed download check the original task.


## Balance questions

Use [the purchase and recovery guide](after-purchase.md). Give only the one link for the active region and output. Checkout is always manual. Buying credits alone never authorizes a generation.

| Region | Still | Video |
| --- | --- | --- |
| cn | [Image credits](https://klingai.com/dev/pricing?scrollTo=image-package&packageFilter=flagship-trial) | [Video credits](https://klingai.com/dev/pricing?scrollTo=video-package&packageFilter=flagship-trial) |
| sg | [Image credits](https://kling.ai/dev/pricing?scrollTo=image-package&packageFilter=flagship-trial) | [Video credits](https://kling.ai/dev/pricing?scrollTo=video-package&packageFilter=flagship-trial) |

A missing key or unfinished binding cannot submit a job. After a confirmed balance rejection use the matching link above only if requested or needed. Never treat a 401, timeout or ambiguous response as proof of insufficient credit.

To prevent reusing the same new pack for automatic generation across skills, check and exclusively create a single ~/.config/kling/.purchase-once-<digest> timestamp. No shared credential file is opened.
