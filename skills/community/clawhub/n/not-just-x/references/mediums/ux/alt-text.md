# Alt text

Use when: image alt text, decorative images, product photos, portraits, screenshots, functional image labels and short descriptions for charts or illustrations.

Alt text is for a reader who cannot see the image. It says what the image shows that matters for the task on the page, not what the file is called or what the page sells.

## Specific checks
- Match the image's role first: an informative image describes what it shows; a decorative image (divider, background shape, mood photo with no information) gets empty `alt=""` with no words; a functional image that works as a link or button describes the action or destination, not the picture; a complex chart or screenshot gets a short summary plus a nearby table or longer description.
- Give the reader what they need for the surrounding task. One short sentence is usually enough; keep simple alt text under about 125 characters, and write longer alt text only when the image carries information the reader cannot get elsewhere on the page.
- Start with the subject, not with "image of", "photo of", "picture of", "screenshot of", "gambar", "foto" or "gambar dari". Screen readers already announce that the element is an image.
- Never use a filename, camera name, "IMG_...", "untitled", "image", "photo", "screenshot", "gambar" or "foto" as the whole alt text.
- Describe only what the source shows or states. Keep names, brands, labels, prices, dates, numbers, units and visible text exact; do not guess a colour, model, age, gender, feeling, place or person's name, and do not fill a gap with a guess. Use `[fill in: what the label says]` when the missing detail matters and the author can supply it.
- Do not stuff keywords, prices, shop names or calls to action into alt text, and do not repeat the caption or the sentence next to the image word for word. Alt text complements the page; when the surrounding text already gives the same information, empty alt is often the honest choice.
- For screenshots, say which screen or dialog it is and name the controls or message the reader needs, using the labels from the screenshot. Put long transcribed text in the page body, not in alt.
- Keep HTML or Markdown syntax, attribute quotes, caption links, placeholders and i18n keys unchanged (`alt=""` stays empty, `{name}` stays a placeholder). Write in the page's language and register; do not translate product names, API names or codes.
- For charts and data visuals, see [charts.md](../data/charts.md): give the chart type, axes and main pattern, not every data point. For icons and screen-reader labels elsewhere in the interface, see [notifications-a11y.md](notifications-a11y.md).
- With Node, run `node scripts/alt.mjs page.html` (or `.svg`, `.md`) to flag missing, generic, filename, redundant, keyword-list and long alt text. It reports suggestions from the file alone; it cannot know whether an image is decorative, so `alt=""` is never flagged.

## Avoid
- "Image of a red bike", "Photo of our shop", "Picture of the team", "Gambar sepeda", "Foto produk", "Screenshot of settings", "IMG_2041.jpg", "untitled".
- Empty alt on an informative product photo; a written description on a decorative divider or background shape.
- Keyword strings ("sepeda anak murah jakarta promo") or selling copy ("the best bike for your child") in place of what the image shows.
- Invented details: colours, brands, ages, relationships, moods, weather or places the source does not mention.
- Duplicating the caption or giving every image in a gallery the same generic alt text.

## Examples

**Product photo, English**

> Before: `alt="image of a bike"`
>
> After: `alt="Red children's bike with a front basket, parked outside the shop"`

**Product photo, Indonesian**

> Before: `alt="foto produk sepeda"`
>
> After: `alt="Sepeda anak merah dengan keranjang di depan toko"`

**Decorative divider**

> Before: `alt="grey wavy divider line"`
>
> After: `alt=""`

**Functional icon link**

> Before: `alt="shopping cart icon"`
>
> After: `alt="Open cart"`

**Screenshot**

> Before: `alt="screenshot"`
>
> After: `alt="Settings page with the Reset password button next to the email field"`

## Second pass for this medium
- Is a decorative image empty (`alt=""`), and is an informative image described rather than left empty?
- Does the alt text start with the subject instead of "image of", "photo of", "gambar" or a filename?
- Can a reader who cannot see the image do the task on the page from the alt text and the nearby text?
- Are names, labels, numbers, prices, units and visible text exact, with nothing invented?
- Does it avoid keyword stuffing, selling copy, caption repetition and the same generic line on several images?
- Are quotes, attribute syntax, placeholders and i18n keys unchanged, and is the language and register the page's own?
