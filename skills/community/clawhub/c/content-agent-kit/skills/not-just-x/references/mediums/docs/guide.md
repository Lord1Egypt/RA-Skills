# How-to guides and tutorials
Use when: task-focused how-to guides, tutorials, help center articles, knowledge base entries and user guides. For a project README or quickstart, use `readme-api.md`; for incident steps, use `runbook-adr.md`.

## Specific checks
- Start with the task and the result: what the reader will be able to do, and what they need before starting (account, role, browser, version, file). Put prerequisites before the step they affect.
- Number the steps in the order the reader performs them. One action per step, starting with a bare verb. Keep menu labels, button names, paths, commands, versions, permissions and limits exact.
- Say why only where the reader would otherwise skip a step or choose wrongly. Cut the history of the feature and the "in today's digital age" opening.
- Show what success looks like: the message on screen, the file that appears, the page that opens. Add a verification step when the notes give one.
- Put likely errors and their fixes next to the step that causes them, or in a short troubleshooting section at the end. Use only errors the notes or tested output contain.
- Keep a tutorial's one worked example complete from start to finish. A how-to guide stays on one task and links to another guide for a different task instead of teaching the whole product.
- Keep links, screenshots or their captions, warnings, legal notices and required AI notes exact. Do not invent UI text, time limits, permissions or expected output; leave `[isi: ...]` and ask when a step is missing.
- Match the product's register: standard *Anda* or the product's *kamu*, one term per action. Do not switch from "klik" to "tekan" to "pilih" for the same click.

## Avoid
- "Panduan Lengkap ...", "Di era digital ini", "In today's fast-paced world", "This comprehensive guide will walk you through".
- "Simply", "just", "easily", "effortless", "cukup mudah", "tinggal klik" for a step that can fail or needs permission.
- A page that lists every feature before the first step, or a troubleshooting section that says "hubungi dukungan" for an error the notes already explain.
- Steps that skip a state change ("klik Simpan" without saying what happens next) or commands the reader cannot copy.

## Fixes
- Front-loaded filler: delete everything before the first real action, then add one sentence naming the task and prerequisites.
- Missing or vague step: turn "atur pengaturannya" into the exact field, value and menu from the notes; if the notes do not say, mark `[isi: menu dan nilai persisnya?]`.

## Example (Indonesian help center guide)
Before: "Panduan Lengkap Reset Password Akun Anda! Di era digital ini, lupa password merupakan hal yang wajar. Jangan khawatir, Anda hanya perlu mengikuti langkah-langkah sederhana berikut ini untuk mengembalikan akses akun Anda dengan mudah dan cepat. Buka halaman login di app.acme.id, lalu klik tulisan \"Lupa kata sandi\". Masukkan email kantor Anda, lalu buka tautan yang dikirim dalam 10 menit. Tautan berlaku 24 jam. Jika masih gagal, hubungi IT di ext. 214."
After: "Kalau tidak bisa masuk karena lupa kata sandi:\n\n1. Buka app.acme.id lalu pilih \"Lupa kata sandi\".\n2. Masukkan email kantor Anda. Tautan reset dikirim dalam 10 menit dan berlaku 24 jam.\n3. Buka tautan itu dan ikuti langkah di halaman tersebut, lalu coba masuk lagi.\n\nKalau tautan tidak datang atau masih gagal, hubungi IT di ext. 214."

The time limits and extension stay exact; the praise and reassurance go.
