# Image prompts

Use when: text-to-image prompts, image editing and inpainting prompts, product scenes, covers, thumbnails and illustration briefs.

An image prompt is a visual brief. Say what should be in the frame, how it is composed and lit, and what must stay out, using concrete nouns and verbs instead of quality adjectives.

## Specific checks
- Keep every concrete detail from the notes: product name, count, colour, material, size, setting, price or visible text. Add visual direction (framing, angle, light, background, aspect ratio) without inventing product claims, people, places, brand history or logos.
- State the subject and what it is doing first, then the setting, framing, light and palette. One main subject is easier to follow than a pile of unrelated ones.
- Name the composition: close-up, wide shot, eye-level, top-down, three-quarter view, centred or off-centre, foreground and background, and any empty space reserved for a headline or price.
- Name the light and mood in plain visual words: soft morning window light, overcast daylight, warm golden hour, hard flash. Mood words alone ("amazing vibes", "beautiful") do not tell the model what to draw.
- State the aspect ratio or frame shape the placement needs: 1:1 for a feed square, 4:5 for a portrait post, 16:9 for a cover or slide, 9:16 for a story. Do not add a ratio the notes do not need.
- Describe style in words that show a look: flat vector, ink line drawing, documentary photo, cut-paper collage, soft watercolour. Avoid name-dropping artists or brands unless the user supplied them.
- Cut empty quality stacks: "masterpiece", "best quality", "8k", "ultra-detailed", "hyperrealistic", "award-winning", "trending". They add noise, not direction. Replace them with the material, lens, light or texture that makes the image look that way.
- For edits and inpainting, separate what changes from what stays: "change the cup to blue; keep the table, hands, light and crop." Do not redraw the rest of the scene unless asked.
- Text inside an image is unreliable on many generators. Keep it to a short exact string supplied by the user, put it in quotes, or leave clean space and add the text in a layout tool. Never invent a slogan, price or label.
- If a required detail is missing, use `[fill in: what colour is the label?]` instead of guessing. Do not promise a specific model, style match or output quality.
- After the image exists, write its alt text with [alt-text.md](../ux/alt-text.md); a prompt is not alt text.

## Avoid
- "masterpiece, best quality, 8k, ultra-detailed, trending, award-winning, beautiful, amazing".
- Contradictory looks in one prompt ("minimalist maximalist", "soft hard flash", "wide close-up").
- A list of ten subjects or ten styles with no main subject or composition.
- Invented people, testimonials, awards, logos, prices or product features that the notes do not contain.
- Asking for a long paragraph of text inside the image.

## Examples

**Product photo, English**

> Before: "masterpiece, best quality, 8k, ultra-detailed product photo of Trail Bottle in black, sage and sand, stainless steel, 750 ml, dry grass, amazing vibes"
>
> After: "Three 750 ml stainless steel Trail Bottles in black, sage green and sand, standing in dry grass at golden hour. Eye-level product photo, shallow depth of field, 4:5 vertical, no people or logos."

**Product photo, Indonesian**

> Before: "foto produk sepeda anak warna merah dengan keranjang, kualitas terbaik, 8k, luar biasa"
>
> After: "Sepeda anak warna merah dengan keranjang depan, tampak tiga perempat dari samping di depan toko, cahaya pagi lembut, bingkai 4:5 vertikal, ruang kosong di kanan atas untuk judul."

**Edit, English**

> Before: "make the photo better, ultra-detailed, 8k, change everything"
>
> After: "Change the cup on the counter to deep blue; keep the table, the barista's hands, the window light and the crop exactly as they are. No new objects or text."

**Cover with text space, Indonesian**

> Before: "thumbnail keren tentang kerja malam perawat, best quality, trending"
>
> After: "Foto dokumenter ruang istirahat perawat saat malam: lampu meja hangat, satu cangkir kopi dan papan jadwal di dinding, tanpa wajah yang jelas. Bingkai 16:9 horizontal dengan ruang gelap di kiri untuk judul; teks ditambahkan di alat tata letak."

## Second pass for this medium
- Does the prompt keep every name, number, colour, material, size and setting from the notes, with no invented claims or people?
- Can you see the subject, framing, light and background from the words alone?
- Is the aspect ratio or reserved text space stated where placement needs it?
- Did the quality buzzwords ("masterpiece", "8k", "ultra-detailed") get replaced by concrete visual direction?
- For an edit, is it clear what changes and what stays?
- Is any in-image text short, exact and quoted, with no promised output?
- Is the alt text for the finished image planned with [alt-text.md](../ux/alt-text.md)?
