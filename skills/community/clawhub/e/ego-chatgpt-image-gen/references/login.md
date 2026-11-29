# Login (chatgpt-image-gen)

`check-login` opens `https://chatgpt.com/` in the Ego profile. It does not open the Images library, and it does not type into the composer.

## What counts as logged in

The Help Center says a signed-out visitor can still be asked to log in or create a free account when a prompt is sent ([Images in ChatGPT](https://help.openai.com/en/articles/11084440-images-in-chatgpt), read 2026-11-29). A visible composer is therefore not proof of a session.

This skill treats the page as logged in only when all of these are true:

- The URL is not `auth.openai.com` and not `https://chatgpt.com/auth/...`.
- An account control is visible.
- A login or sign-up control is not also the thing on screen.

Account-control names:

Captured on the Chinese free-plan profile button in Ego space 310 on 2026-11-29. The accessible name was **打开个人资料菜单**. The visible text was **Nick免费版**.

- 打开个人资料菜单

These names are still inferred, not captured:

- Open profile menu
- Profile menu
- Account menu
- My account
- 个人资料
- 我的账户

The matcher lowercases the accessible name (`aria-label`, then `title`, then text). A name matches a list entry exactly, or as that entry plus a space and more text. **个人资料** does not match **打开个人资料菜单**, because that name starts with **打开**.

Login controls that force exit `2`: Log in, Sign up, Sign up for free, 登录, 注册.

If neither signal is present, the result is `login-unproven` and exit `2`. The script does not send the prompt.

## How to log in

1. Install Ego Lite and put `ego-browser` on `PATH` (often `~/.local/bin`).
2. Open `https://chatgpt.com/` in that Ego profile and sign in once, by hand.
3. Leave the session signed in. Do not paste cookies, tokens, or a password into the skill.
4. Re-run `check-login`. Continue only after exit `0`.

`--keep` leaves the login-check page open so a person can sign in. It still does not type a password.
