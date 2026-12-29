# UI/UX and conversational microcopy

Buttons, labels, forms, errors, empty and loading states, onboarding, notifications, dialogs, tooltips, settings, permissions and
accessibility text. The reader is in the middle of a task. Give them what to do next, in the words they already expect.

## Read first

- **The screen state.** What just happened, what is the user trying to do, and what can they do next? An error is not a success
  message; an empty state is not an error.
- **The product's voice.** Formal *Anda*, casual *kamu*, or *Kak* / brand voice? Keep the product's particle and emoji habits; do not
  add personality the product does not use.
- **The constraint.** Character limits, button width, screen-reader context, variable positions (`{name}`, `%s`, ICU plural,
  translation keys). Keep them exactly; do not add words that break a layout.

## Never change

- Error codes, field names, API names, IDs, commands, limits, units, numbers, dates, prices, URLs and legal text.
- Placeholders, i18n keys, pluralization syntax, markdown/HTML tags and string quotes unless asked.
- What the user is allowed to do: permissions, destructive warnings, data-loss notes, required fields.
- A truthful cause or fix. If the draft does not say why it failed, do not invent a reason; say what failed and what is known.

## Microcopy rules

- **Say what happened, then what to do.** Error: "Couldn't upload report.pdf: it is larger than 25 MB. Choose a smaller file." Not
  "Oops! Something went wrong. Please try again later."
- **No empty noise.** Cut "Oops", "Yay", "Please", exclamation marks, emoji decoration and "Something went wrong" / "Terjadi
  kesalahan" when a real cause or fix is known. Keep a brand's own exclamation only if it is the product voice.
- **Buttons and labels.** Verb + object, 1–3 words, sentence case in English: "Save address", "Delete invoice", "Coba lagi". Avoid
  "OK", "Submit", "Click here", "Selanjutnya" when a specific verb is possible.
- **Empty state.** Say what will appear here and the first step: "Belum ada pesanan. Pesanan baru muncul di sini." No cheerleading,
  no apology.
- **Loading and progress.** Say what is happening and whether the user can leave or must wait: "Mengunggah 3 foto…" not "Mohon
  tunggu ya!".
- **Success.** Say what changed, or nothing: "Alamat disimpan." Do not celebrate a routine action.
- **Onboarding.** One action or benefit per step, concrete; cut "Welcome! Let's get started on your journey". Show what the first
  action does for the user.
- **Notifications.** Who did what, with the value, and the action: "Pesanan #2281 dikirim hari ini." No vague nudge.
- **Destructive actions.** Name the object and what is lost, with the count: "Delete 12 photos? You cannot undo this." The confirm
  button repeats the verb ("Delete 12 photos"), not "Yes".
- **Accessibility.** Plain words, one instruction per sentence. Use specific button labels; do not rely on colour, direction or
  "di atas" alone. A placeholder is not a label. Do not write in ALL CAPS or tiny clipped fragments for screen readers.
- **Indonesian register.** Match the product: *Anda* for formal, *kamu* for casual, *Kak* for commerce if that is the voice. Keep
  standard verbs; avoid translated English like "Silakan nikmati pengalaman yang mulus" or "Terjadi kesalahan yang tidak terduga".
  Prefer "Gagal menyimpan: stok tersisa 3, diminta 5." over "Terjadi kesalahan".

## Examples

**Error, English**

> Before: Oops! Something went wrong while uploading your file. Please try again later. Maximum file size is 25 MB.
>
> After: Couldn't upload the file: the limit is 25 MB. Pick a smaller file.

**Error, Indonesian**

> Before: Ups! Terjadi kesalahan saat mengunggah berkas. Silakan coba lagi nanti. Ukuran maksimal berkas 25 MB.
>
> After: Gagal mengunggah berkas: ukurannya melebihi batas 25 MB. Pilih berkas yang lebih kecil.

**Empty state, Indonesian**

> Before: Wah, sepi banget! Belum ada apa-apa di sini. Yuk mulai aktif sekarang!
>
> After: Belum ada pesanan. Pesanan baru yang masuk akan muncul di sini. [isi: tombol atau langkah pertama?]

## Second pass for this medium

- Are error codes, field names, variables, limits and links unchanged?
- Does every message say what happened and what the user can do next?
- Is there any "Oops", "please", exclamation mark, emoji or apology that carries no information?
- Does the length fit the button, toast or label? Would a screen reader understand it without the screen?
