# Local acceptance (chatgpt-image-gen)

Not run in CI. Not run on the cloud agent that added this skill: that VM does not have the user's Ego login. A green `npm test` does not mean chatgpt.com was driven.

Run this on a machine where Ego Lite is installed and `https://chatgpt.com/` is already signed in inside that profile.

```bash
node skills/chatgpt-image-gen/scripts/check-login.mjs --json
node skills/chatgpt-image-gen/scripts/enrich.mjs \
  --idea "a ceramic cup on a wooden table" --domain product-shot
node skills/chatgpt-image-gen/scripts/generate.mjs \
  --idea "a ceramic cup on a wooden table" --domain product-shot \
  --out /tmp/chatgpt-image-gen.png
node skills/chatgpt-image-gen/scripts/generate.mjs \
  --idea "a ceramic cup on a wooden table" --domain product-shot \
  --out /tmp/chatgpt-image-gen.png --yes --json
```

Expect:

1. `check-login` exits `0` only when the account control is visible. On the captured Chinese free-plan page that control is the profile button named **打开个人资料菜单**. Exit `2` means stop and sign in by hand. A greeting or a composer alone is not a pass.
2. `enrich` prints an English prompt of 60–120 words and does not open a browser.
3. `generate` without `--yes` exits `3` and does not send.
4. `generate --yes` exits `0` only if `/tmp/chatgpt-image-gen.png` exists and opens as a PNG. The JSON `verified` field is true and `path` is that file.
5. A flowchart idea exits `0` with `generate: false` and does not send, even with `--yes`.

If the page says the image limit is reached, the command must exit `1` with `rate-limited` and must not write the file. Do not retry until the time shown in ChatGPT.

`node skills/chatgpt-image-gen/scripts/cleanup.mjs` only closes this skill's Ego task space. It does not delete the chat.
