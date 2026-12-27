# ConvertFlip

Convert a Word report to PDF, extract a table from a PDF, or combine photos into one PDF from Claude Code, Codex or OpenClaw. The skill uses [ConvertFlip](https://fileconvert.page) in the cloud. Your agent asks before sending documents. The first conversion needs no account, payment or API key.

## Install

Choose the [1.0.2 release](https://github.com/guoji1hao/convertflip/releases/tag/v1.0.2) for setup instructions and the ZIP, or select ConvertFlip by `@guoji1hao` in [ClawHub](https://clawhub.ai/guoji1hao/skills/convertflip). Check that your chosen version is 1.0.2. Match the [ZIP checksum](https://fileconvert.page/static/convertflip-v1.0.2.zip.sha256) or the [four installed file hashes](https://fileconvert.page/static/convertflip-v1.0.2.sha256) against the corresponding SHA-256 values before first use. Stop on any mismatch. The installer runs separately from this skill.

You need Python 3.9+, HTTPS access to `fileconvert.page` and a private OS account on the machine running the agent. The script uses the Python standard library. Keep your personal ConvertFlip package in its original workspace and use a separate workspace for this public skill. Upgrade a public copy under the same OS profile to keep access to previous tasks. Start a new agent session after installation.

## Try a report

> Use ConvertFlip to turn report.docx into a PDF. Save it beside the original.

1. Your agent checks the file and your allowance. Confirm the upload only if you are allowed to share the report with ConvertFlip.
2. The script uploads the document over HTTPS and saves a verified PDF. If a PDF with that name already exists, it chooses a numbered name.
3. Keep the batch ID to recover a result. You can ask the agent to download it again or delete the cloud files early. Download links expire within ten minutes. Your device can request fresh links while the files are retained.

For three reports, one result uses one conversion. As a guest you can choose one first. If you want to continue, ask to connect your device, sign in with Google and review the account, client and execution environment. Ask the same skill to process the remaining two reports. A new free account then has three conversions left that month.

## Private review

You decide whether to connect a device, verify an unusual request or remove cloud files early. Check the account, device or batch ID first. The review happens on `https://fileconvert.page`. A local Windows client can ask the system to open the page when you agree. Closing the page leaves the request unapproved.

On macOS, Linux, WSL, remote hosts and sandboxes, or if the page fails to appear on Windows, open your own private terminal in the installed skill directory. Use the same machine and OS profile as the assistant. Choose the command for your pending action. On Windows you can substitute `python` for `python3`.

| Pending action | Command for the person at the terminal |
| --- | --- |
| Connect a device | `python3 -I scripts/convert.py --review connect` |
| Verify a guest request | `python3 -I scripts/convert.py --review verify` |
| Review early removal | `python3 -I scripts/convert.py --review remove` |

Check the prompt, type `YES` if the request matches, then open the private link yourself in a trusted browser. Do not share terminal output with the assistant or anyone else. A sign-in request lasts ten minutes. Verification and removal requests last up to five minutes. After deciding, return to the original assistant to continue. If you cannot access a private browser or terminal for this host, do not connect the account there.

## Twelve tools

| Task | Inputs and results |
| --- | --- |
| Office to PDF | Word DOCX, Excel XLSX and PowerPoint PPTX each have their own PDF converter. |
| PDF to Office | Export DOCX, XLSX or PPTX. Each PPTX slide contains a page image. Scans may need OCR for editable text. |
| PDF to images | Export JPG or PNG pages. Multiple pages can arrive in a ZIP file. |
| PDF to Markdown | Extract text and structure. Complex page layouts may change. |
| Merge images | Combine up to 16 JPEG, PNG or WebP images into one PDF in your chosen order. |
| Convert images | Convert between JPEG, PNG and WebP. |
| OCR | Extract English and Simplified Chinese text from a PDF, JPEG or PNG. Check critical numbers against the original. |

Guests and free accounts can submit up to 20 MiB per file and 32 MiB per task. A batch accepts at most 100 input files. Each result can be up to 48 MiB. Page, pixel and processing limits also apply.

## Allowance and cost

The client is free to install. A guest has one successful conversion across all tools. A registered free account has five cloud conversions per UTC calendar month shared with the website and every connected client. One successful independent conversion uses one unit. Six photos combined into one PDF use one unit. Failed tasks, cancellations before completion and repeat downloads use none.

You can wait for the next free reset or review [PayPal membership and current prices](https://fileconvert.page/app#/billing). The monthly plan costs US$3, with a US$1 first month for eligible accounts. Annual membership costs US$28.80. Either plan includes 500 conversions each month with no rollover. The script never takes payment.

## Privacy and recovery

- The helper uses the standard HTTPS client and respects system proxy settings. Version 1.0.2 removes the Unix browser subprocess and the copy of its parent environment. It keeps host permission prompts in place. Use a trusted network and a private operating system profile.

- Keep sensitive documents offline unless their owner permits cloud processing. Before confirmation, planning checks the service allowance and reads selected files locally. It sends no document bytes, paths or names. After confirmation, the service receives the selected bytes, generic filenames, tool options and task metadata. Documents can contain embedded personal information.
- Guest originals and results expire 24 hours after upload. Free accounts default to 24 hours. Members can select one hour to seven days on the website. You can request earlier deletion. Access ends immediately on deletion or expiry, and storage cleanup runs separately. [Read the processing policy](https://fileconvert.page/en/privacy-processing).
- The client identifies its host application and installation source when known, and acknowledges verified downloads. To opt out of optional analytics, ask your agent to include `"analytics":false` in every command. A suspicious request can require a separate browser check before upload.
- A random guest credential, connection state and recent batch references stay outside the skill folder in Windows Credential Manager or private `~/.convertflip` files on Unix. Keep the OS profile private. Reinstalling the skill preserves access. Losing the original profile or resetting an ephemeral sandbox can prevent guest recovery. Signing in keeps your previous guest files separate.
- When a transfer fails, ask the agent to check the original batch, then retry the download into a writable directory. Include the guest identity if you signed in later. If a file changed before upload, confirm a new plan. Never share private download links or credentials.
- To disconnect, save all pending downloads, then [revoke the device](https://fileconvert.page/app#/integrations) using its eight-character suffix. In your own private terminal, run `python3 -I scripts/convert.py --disconnect` to clear local account access. This keeps the guest identity. Local sign-out alone leaves the remote device authorization intact.

See [the skill instructions](SKILL.md) for the JSON interface. The client is distributed under [MIT-0](LICENSE).
