# Error messages and confirmations
Use when: UI error messages, form validation, permission denials and destructive confirmations.

## Specific checks
- Read the screen state first: what just happened, what the user was trying to do, what they can do next. An error is not a success message.
- Say what happened, then what to do: "Couldn't upload report.pdf: it is larger than 25 MB. Choose a smaller file."
- If the draft does not say why it failed, do not invent a reason; say what failed and what is known.
- Keep error codes, field names, limits, units, numbers, variables (`{name}`, `%s`) and links unchanged. Fit the length of the text you replace.
- Destructive actions: name the object and what is lost, with the count: "Delete 12 photos? You cannot undo this." The confirm button repeats the verb ("Delete 12 photos"), not "Yes".
- Indonesian register follows the product: *Anda*, *kamu* or *Kak*. Prefer "Gagal menyimpan: stok tersisa 3, diminta 5." over "Terjadi kesalahan".
- Suggest a way out only if you know it works: "try again" and "split the file" are promises too.
- No empty noise: cut "Oops", "Yay", "Please", exclamation marks, emoji decoration and "Something went wrong" / "Terjadi kesalahan" when a real cause or fix is known. Keep a brand's own exclamation only if it is the product voice.

## Avoid
- "Oops! Something went wrong while uploading your file. Please try again later. Maximum file size is 25 MB."
- "Ups! Terjadi kesalahan saat mengunggah berkas. Silakan coba lagi nanti. Ukuran maksimal berkas 25 MB."
- "Invalid input", "Error 500", "Terjadi kesalahan yang tidak terduga" when the code knows the field, value or limit.

## Example
Before: "Oops! Something went wrong while uploading your file. Please try again later. Maximum file size is 25 MB."
After: "Couldn't upload the file: the limit is 25 MB. Pick a smaller file."
