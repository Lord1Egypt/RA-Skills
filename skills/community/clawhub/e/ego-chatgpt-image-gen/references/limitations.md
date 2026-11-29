# Limitations (chatgpt-image-gen)

Read on 2026-11-29 from public OpenAI pages. Image generation was not exercised against a live chatgpt.com session. The same day, a signed-in Chinese free-plan page in Ego space 310 was captured. `check-login` missed the profile button named **打开个人资料菜单**. Selectors below that are not quoted from those pages or from that capture are marked inferred. Do not treat a unit test as a live pass.

## Sources

- [Images in ChatGPT](https://help.openai.com/en/articles/11084440-images-in-chatgpt) (Help Center; the fetched copy describes ChatGPT Images 2.6)
- [ChatGPT Free Tier FAQ](https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq)
- [ChatGPT pricing](https://chatgpt.com/pricing/)
- [ChatGPT release notes](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) (DALL·E GPT retirement; Images 2.0 / 2.5 notes)

## What the free website actually offers

- Image creation is on every ChatGPT plan, including Free, in supported countries. Enterprise and Edu workspaces can still have it turned off by an admin.
- The image product named in the Images article is **ChatGPT Images 2.6**. The official DALL·E GPT is retired. This skill does not select DALL·E and does not call the API.
- Free image creation is described as **limited**. OpenAI does not publish a count. The March 2025 remark of three free generations a day was a temporary cap for an older model. It is not a current published limit, and this skill does not assume a number.
- Text chat and image creation have separate limits. When the image limit is hit, ChatGPT shows a notice and, when it has one, the time to try again. Upgrading to Plus, Pro, or Business resets that usage. This skill stops. It does not retry and it does not try to get around the limit.
- **Images with thinking** is listed for Plus, Pro, and Business, not for Free. This skill does not click Thinking, a model picker, or a reasoning control.
- On 2026-11-29 the Free Tier FAQ named GPT-5.6 Luna as the free chat model, while the pricing page's free plan said unlimited text chats with GPT-6. Those pages disagree. This skill does not choose a chat model. The image request is a normal prompt on `https://chatgpt.com/`.
- A complicated image may take a few minutes. The default wait is 180 seconds. A timeout is a failure.
- You can ask for an image in a chat, or open Images. This skill uses the chat composer only. It does not open Images, Templates, or Sketch, and it does not click the aspect-ratio menu. Put the shape in the prompt with `--aspect`, which must look like `16:9`.
- If you are signed out when you send, ChatGPT may ask you to log in. Exit `2` happens before send when login is missing or unproven.
- The Help Center says the image toolbar has **Save** to download the file to the device. The browser download directory is not an observable result here, so this skill does not click Save. It fetches the new image URL from the page and writes `--out`.
- Allowed fetch hosts are `blob:`, a `data:image/(png|jpeg|webp|gif)` URL, and https hosts under `oaiusercontent.com`, `openai.com`, or `chatgpt.com`. Any other host fails closed with `image-host-unproven`. That list is a guard, not a claim that ChatGPT will never use another host.
- The composer is accepted only when exactly one visible text box is present. The Chinese profile control **打开个人资料菜单** was captured in Ego on 2026-11-29. The other account-control names are still inferred (see `login.md`). `data-message-author-role="assistant"` is a long-standing public attribute and was not recaptured. If it is missing, a refusal may surface only as `generation-timeout`.
- Enter to send is inferred from a normal chat composer. It was not captured on 2026-11-29.
- In-image text is still a weak point for the enrichment rules: the prompt forbids long sentences except short UI labels. That is inherited from `codex-imagegen`, not a new guarantee about Images 2.6.
- GIFs are mentioned in secondary write-ups as rolling out. This skill will save a GIF if the bytes are a GIF and `--out` ends in `.gif`. It does not promise that every account can create one.
- This VM has no user Ego session. There is no live ChatGPT end-to-end result in this change.
