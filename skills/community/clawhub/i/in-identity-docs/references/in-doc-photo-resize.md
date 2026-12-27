---
name: in-doc-photo-resize
description: Resize and compress a photo, signature or PDF scan to a portal's size limit (photo 50kb, signature, passport size photo, PDF compress).
metadata:
  {
    "openclaw": { "emoji": "🖼️" },
    "india":
      {
        "area": "identity-docs",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["rural", "students"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Resize photo/scan for upload

## When to use

- "Photo 50kb me karna hai"
- "सिग्नेचर 20kb में कर दो"
- "Compress this PDF to under 200 KB for upload"

## What you need

The file the user sends, and the portal's limits (size in KB, width and height in pixels, format such as JPG or PDF). If the user does not know the limits, ask them to read the line on the upload page.

## Steps

1. Check the file type and current size. Ask for any missing limit; do not guess one.
2. Resize and compress a copy. Use an image tool already available in OpenClaw. Do not build shell commands from the user's text; pass only the file path and numbers you have validated.
3. Reduce quality in steps until the file is under the limit but still readable. Keep the aspect ratio; do not crop a face or signature unless the user asks.
4. Check the result: size, dimensions, format, and that text and the face are still clear.
5. If the target cannot be met without making it unreadable, say so and suggest scanning again at lower resolution.
6. Return the new file and keep the original untouched.

## Privacy

Do not keep the user's photo, signature or document copies after returning the result.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the new size and format versus the limit. Then the file and a note if quality dropped.

## Sources

https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha
