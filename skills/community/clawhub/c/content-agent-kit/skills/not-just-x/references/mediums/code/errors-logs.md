# Errors, logs and test names
Use when: error messages, log lines, CLI failures, test names and validation strings in code.

## Specific checks
- Say what failed, with the value, and what to do next if the code knows it: `Cannot read app.toml: line 4 has no "=".`
- Indonesian: `Gagal menyimpan pesanan: stok tersisa 3, diminta 5.` Do not write *Terjadi kesalahan* when the code knows which one.
- No "Oops", no apology, no invented cause. If the cause is unknown, say what failed and what is known.
- A log line is one event with its values. Keep one line, one event, no narrative.
- Search before you reword: log and error text that a test, an alert or a caller matches stays exact. Keep error codes, field names, limits, units and paths unchanged.
- A test name says the behaviour and the condition: "rejects an expired token", not "test token 1" or "works". Keep the runner's naming style; do not rename tests or fixture strings unless asked.
- Suggest a way out only if you know it works: "try again" and "split the file" are promises too.
- Tell the user what is missing if the code or the draft does not give the value or the next step; do not fill it with a guess.

## Avoid
- "Oops! Something went wrong. Please try again later.", "Ups! Terjadi kesalahan saat mengunggah berkas. Silakan coba lagi nanti."
- "An error occurred", "Invalid input", "Unknown error" when the code knows the field, the value or the limit.
- "An unexpected error occurred" or blaming the user ("You entered invalid data") when the message can name the field and the fix.

## Example
Before: "Error: invalid input"
After: "Cannot save invoice INV-2041: the due date (31 Feb 2026) is invalid. Enter a date between 1 and 28 February 2026."
