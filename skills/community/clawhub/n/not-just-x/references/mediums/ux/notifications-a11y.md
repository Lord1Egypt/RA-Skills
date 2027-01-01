# Notifications and accessibility text
Use when: push, email or in-app notifications, permission prompts, accessibility labels and screen-reader copy.

## Specific checks
- Notifications: who did what, with the value, and the action: "Pesanan #2281 dikirim hari ini." No vague nudge ("You have new activity", "Don't miss out!").
- Keep who, what, numbers, names, dates, order IDs and placeholders (`{name}`, `%s`, ICU plural) exact. If a notification is for a group, say the group.
- Read the constraint: character limits, button width, screen-reader context, variable positions, translation keys. Do not add words that break a layout.
- Accessibility text: plain words, one instruction per sentence. Use specific button labels; do not rely on colour, direction or "di atas" alone. A placeholder is not a label. No ALL CAPS or tiny clipped fragments for screen readers.
- Check that the message makes sense without the screen: name the thing ("the blue 2024 calendar", "the Delete button"), not "this" or "it".
- Image alt text lives in [alt-text.md](alt-text.md): for a chart, chart type, axes and main pattern; for a photo, what the reader needs for the surrounding task.
- Permission prompts: say what the product will access and why, at the moment it is needed, and what happens if the user declines — only if the draft says so.
- Indonesian register follows the product: *Anda*, *kamu* or *Kak*. Avoid translated English such as "Silakan nikmati pengalaman yang mulus".

## Avoid
- "Enable notifications to stay up to date!", "Don't miss out!", "You have new activity", "Check this out!".
- "Click the button above", "See the green icon", "Click here" for screen readers; colour-only or direction-only instructions.
- Inventing a reason for a permission ("to improve your experience") or a consequence the product does not state.

## Example
Before: "You have new activity! Tap here to see what's new."
After: "Rina commented on your invoice INV-2041: \"Please split item 3 into two lines.\" Open the invoice to reply."
