# Block model

This workflow translates only text deliberately supplied in the conversation. It preserves the source order and relationships without claiming to reconstruct a document that has not been provided in readable text.

## Stable anchors

- Use the supplied page/block identifier if one exists, such as P2-B4. Only include a page number if it is supported by the provided text or page labels.
- When the source does not have a page or block identifier, assign consecutive B1, B2, B3 labels in visible source reading order.
- One source block maps to one bilingual output block. Preserve the anchor from the original through the translation and review notes.

## Text block forms

| Source form | Translation form |
| --- | --- |
| Heading | Paired original and translated heading text |
| Paragraph | Paired original and translated paragraphs |
| List | Paired lists preserving order and numbering |
| Key-value fields | Markdown table preserving field/value relationships |
| Table | Markdown table retaining row and column relationships |
| Signature or date field | Paired text preserving signer/date relationship |
| Running text or caption supplied as text | Paired text at its existing source position |

Do not merge adjacent source blocks, split a paragraph for stylistic rewriting, or move information across anchors. If the supplied text does not reveal the original layout, explicitly identify the limitation and preserve the visible relationships rather than inventing page structure or merged cells.
