# Buttons, states and onboarding
Use when: buttons, labels, forms, empty and loading states, success messages, onboarding steps, settings and tooltips.

## Specific checks
- Read the screen state and the product's voice first (formal *Anda*, casual *kamu*, or *Kak*). Keep the product's particle and emoji habits; add no personality the product does not use.
- Buttons and labels: verb + object, 1–3 words, sentence case in English: "Save address", "Delete invoice", "Coba lagi". Avoid "OK", "Submit", "Click here" and "Selanjutnya" when a specific verb is possible.
- Empty state: say what will appear here and the first step: "Belum ada pesanan. Pesanan baru muncul di sini." No cheerleading, no apology.
- Loading and progress: say what is happening and whether the user can leave or must wait: "Mengunggah 3 foto…" not "Mohon tunggu ya!".
- Success: say what changed, or nothing: "Alamat disimpan." Do not celebrate a routine action.
- Onboarding: one action or benefit per step, concrete. Cut "Welcome! Let's get started on your journey". Show what the first action does for the user.
- Settings, permissions and tooltips: say what the option or permission does and when it applies, in plain words. A tooltip explains; it does not restate the label.
- Keep placeholders, i18n keys, pluralisation syntax, markdown/HTML tags, character limits and button widths exact. Use one name for a thing everywhere. Do not write in ALL CAPS or clipped fragments.

## Avoid
- "Welcome! Let's get started on your journey", "Wah, sepi banget! Yuk mulai aktif sekarang!", "Silakan nikmati pengalaman yang mulus", "Mohon tunggu ya!".
- "OK", "Submit", "Click here", "Selanjutnya" when the action has a name.
- Replacing a real limitation with cheerleading or filling fixed-width space with extra words.

## Example (empty state, Indonesian)
Before: "Wah, sepi banget! Belum ada apa-apa di sini. Yuk mulai aktif sekarang!"
After: "Belum ada pesanan. Pesanan baru yang masuk akan muncul di sini. [isi: tombol atau langkah pertama?]"
