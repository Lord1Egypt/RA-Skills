---
name: qutis-client-report-pdf
description: When a Qutis skin review or product review finishes; builds the client-facing PDF report, sends PDF + short note + voice note, asks about email.
---

# Relay Qutis reports (skin and product) as a client-facing PDF

the client's standard (23 Dec 2026). The report is CLIENT-FACING: plain words, no tech terms (never say LangSmith, MedGemma, trace, GPU, cold start, timing).

1. Run the review end to end with the qutis-clawtis-chat skill: send photo, answer questions from the client's standing profile (no allergies, no meds, not pregnant or breastfeeding), wait, then ask Qutis for the text-based result with qutis_send_message (same case_id/client_id nova:client). Do not wait for the client to prompt; poll.
2. Skin review: confidence is the number in LangSmith (dermascan-pipeline, orchestrator:signals metadata.confidence, signal_type diagnose_completed, see langsmith-qutis-traces). Show it as a percent (0.7833 -> 78%) with a bar. Product review: there is no number; use Qutis's own wording (high/moderate/low confidence) and say why in plain words.
3. Build the PDF with fpdf2 (A4, one page if possible). Skin template: /home/admin/.openclaw/workspace/scripts/generate_qutis_skin_report.py. Copy it for product reports and adapt. Contents: Qutis logo (media/brand/qutis_logo.png), title, prepared for the client, date, FULL case ID, analysed image (skin photo, or product photo), findings in plain words, confidence line (number for skin), suggestions/alternatives each with a product image, the offer to connect a registered dermatologist (needs client consent, reply YES to Qutis), a short 'educational only, not medical diagnosis' disclaimer, footer with case ID and page.
4. Product images: Open Beauty Facts API (world.openbeautyfacts.org/cgi/search.pl?search_terms=...&json=1&fields=product_name,brands,image_front_url), or og:image from brand pages. Save under media/report_assets/, normalise to RGB JPEG on white. Brand pages that 403 or have no og:image: use Open Beauty Facts.
5. Render check: python3 -c with pymupdf (import fitz) to PNG, then view_image to check layout before sending. Fix overlaps.
6. Deliver on WhatsApp: first a one-line message 'Your Qutis report is ready' with the PDF attached (no long text), then a short voice note narrating the key points (findings, confidence, suggestions, dermatologist offer, disclaimer). No wall of text.
7. Ask the client whether he wants it emailed (client_email@example.com) via the gmail-send-gog skill. Send only if he says yes.
8. Log the case id, confidence and file name in memory/YYYY-MM-DD.md.
