# States (chatgpt-image-gen)

| `code` | Exit | Sent? | Meaning |
|--------|------|-------|---------|
| `logged-in` | 0 | no | Account control visible. |
| `login-required` | 2 | no | Auth URL or a login control without an account control. |
| `login-unproven` | 2 | no | Neither signal. Do not send. |
| `ego-missing` | 2 | no | `ego-browser` is not on `PATH`. |
| (enrich) | 0 | no | Local prompt only. `generate` is false for diagrams. |
| (held) | 3 | no | Prompt printed. `--yes` was not passed. |
| `saved` | 0 | yes | `--out` matches the sniffed image bytes. `verified` is true. |
| `rate-limited` | 1 | yes | ChatGPT showed an image-limit notice. No file. |
| `generation-failed` | 1 | yes | Assistant refusal and no new image. |
| `generation-timeout` | 1 | yes | No new image before the wait ended. |
| `composer-unproven` | 1 | no | Not exactly one visible composer. |
| `composer-readback-failed` | 1 | no | The box did not contain the prompt. Enter was not pressed. |
| `submit-failed` | 1 | maybe | Enter was attempted and then errored. Do not send again until the chat is checked. |
| `image-host-unproven` | 1 | yes | The image URL was not on the allowlist. |
| `type-mismatch` | 1 | yes | Bytes do not match the `--out` extension. The file is left unchanged. |
| `output-exists` | 1 | no | `--out` exists and `--force` was not set. |
| `not-an-image` | 1 | yes | Downloaded bytes are not png, jpeg, webp, or gif. |

`submitted: true` means Enter was pressed or the key may already have gone. Do not automatically run `--yes` again.
