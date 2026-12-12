# Proof sheets that read well in 3D

Proofscene builds the 3D proof from the proof-sheet PDF the shop already makes: it separates the print artwork from
the proof guides and reads the job specification on the sheet (size, stock, thickness, die line, holes and the
finishes called for). The clearer the sheet, the better the reading.

Sources: https://proofscene.com/how-it-works/?ref=skill-print-proof,
https://proofscene.com/guides/what-should-a-print-proof-sheet-contain/?ref=skill-print-proof and
https://proofscene.com/guides/pdf-to-3d-card-proof/?ref=skill-print-proof. No sheet yet? The Proof Kit has demo
sheets and blank templates: https://proofscene.com/proof-kit/?ref=skill-print-proof

## Contents

1. What every sheet carries
2. Per product
3. Before sending
4. After the reading

## 1. What every sheet carries

| Block | Holds |
|---|---|
| Header | Job number, customer, job title, proof version, date, who prepared it |
| Artwork | Every printed surface at true proportion: front and back, every panel, every version |
| Die line or keyline | In a distinct non-printing color, labelled as such |
| Specification | Finished size, flat size (folded work), substrate, printed sides (for example 4/1), quantity, process |
| Color and ink | CMYK builds, every spot color by its Pantone reference, special inks (metallic, fluorescent, opaque white); an engraved product with no printing needs none |
| Finishing | Lamination and which sides; spot UV, foil and embossing with their exact areas; die cutting and creasing |
| Sign-off | Approver, role, company, date, the version approved, and the options: approved, approved with changes, new proof |

The job number becomes the link's code: `--slug` with the same reference keeps the shop's numbering in the address.

## 2. Per product

| Product | Make sure the sheet shows |
|---|---|
| Cards and hotel key cards | Front and back, card size (CR80 is 85.60 x 53.98 mm, 0.76 mm thick), material (PVC, PET, wood, paper), lamination, foil and raised UV areas, magnetic stripe, contact chip, signature panel |
| Folding boxes and packaging | The flat die line with every panel and glue flap, the board and its thickness, the inside print if any |
| Card carriers and sleeves | The carrier's die line and folds, where the card sits, both sides |
| Wristbands | The band's length and width, the tag or closure, every printed side |
| Key fobs | The shape and its hole, the thickness, both sides |
| SIM cards | The card body with its punch-out outline and chip position, both sides |
| Wood cards | The engraving artwork as clean vectors inside the sheet |

## 3. Before sending

- Check the PDF on the computer first, no key needed: `python3 scripts/proof_preflight.py proof.pdf` gives every page's
  size, bleed and format, the fonts, the job number with the line it is on, the sheet's lines in reading order
  (`sheet_text`) and the checklist from the guide above. Answer each checklist item from those lines, the page's
  `artifacts` and its form `fields`, quoting the one that answers it, against section 1: a sign-off block is one to fill
  in ("Signed: ____", "Approved by:", approval boxes), not a heading such as "Proof for approval"; a colour build names
  its inks ("CMYK 4/4", "Pantone 286 C"), not a date or a disclaimer about colours.
- Many shops outline every word before sending, or flatten the sheet to one image. The check names those pages
  (`pages_without_text`, and `pages_with_little_text` when a slug line or one heading is the only live text, each with
  a `text_note`), and sets a watermark, header or footer the PDF marks as such apart as `artifacts`, still reading the
  job number from a header or footer there. Before telling the shop a block is missing, look at the page
  itself when you can read PDFs or images; when you cannot, say the check did not find that block in the sheet's text
  and ask them to confirm it. A block is never missing from `sheet_text` alone, nor past the cut on a page marked
  `truncated` or `not_read`.
- One proof per PDF, up to 32 MB through the API; flatten or downsample very large images to get under it.
- Keep text as text or outlines and images at print resolution, so small print stays sharp when the client zooms.
- Front and back orientation and every finish instruction unambiguous: "foil: gold, area as marked", not "foil logo".
- The current revision only; the version number appears on the sheet.

## 4. After the reading

Each send puts the sheet, with the artwork and the job and client details it prints, in the shop's own Proofscene
workspace, where Proofscene reads it into the 3D proof; the client sees the published link, with the password,
title and client name the shop gives it.

The reading lists `name`, `product` (type, material, size, finishes), `faces` and `warnings`. Compare them with the
sheet before publishing:

- A reversed back face, a missing mark or a finish in the wrong place is a reason to stop, fix the sheet and send it
  again.
- A proof adjusted or paired in the 3D Proof Studio is published from the Studio (`publish_in_studio`).
- After publishing, open the client's link and check what they will see, password included.
