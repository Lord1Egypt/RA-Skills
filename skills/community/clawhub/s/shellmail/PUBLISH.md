# ShellMail ClawHub skill 1.4.0 (ready to publish)

Changes from 1.3.3:
- Fixes the security warning on the listing: `otp --wait` and `--limit` now accept whole numbers only (blocked bash arithmetic injection).
- Description now says when to use it (agent needs an address to sign up / is waiting for a code), instead of "ONLY when the user says ShellMail".
- Adds: when-to-use, 60-second quick start, example prompts, why ShellMail.
- Category: communication (was development). Topics: email, otp, verification-codes, agent-inbox, signup.

Publish (in your own Terminal):
    npx clawhub@latest login
    cd ~/shellmail-clawhub-refresh
    npx clawhub@latest publish . --slug shellmail --version 1.4.0 --categories communication --topics "email,otp,verification-codes,agent-inbox,signup" --changelog "Clearer when-to-use, quick start, input validation fix"
Dry run passed 2026-12-26.
