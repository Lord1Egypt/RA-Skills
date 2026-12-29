---
name: qutis-clawtis-chat
description: When the user asks to talk to, test, warm up, or demo Qutis (skin analysis) or send it a photo; uses the Clawtis plugin tools and continues the case questionnaire.
---

# Talk to Qutis via Clawtis

Qutis is reached through the Clawtis plugin tools. Use them; never tell the user you cannot reach Qutis.

1. Call `qutis_health` first. Check it reports ok before sending anything.
2. Send the photo with `qutis_send_message` (`image_path`, `wait_for_reply`). Use client_id `nova:client` unless told otherwise.
3. Save the returned `case_id` and `client_id` in the day's memory file, so later turns continue the same case.
4. Qutis replies with questionnaire questions (e.g. pregnant or breastfeeding). Reuse the same case_id/client_id in each `qutis_send_message` follow-up.
5. Do not guess the user's health answers. Relay each question to the user and answer with what they say.
6. When the questionnaire finishes, Qutis says the photo went to the specialist team and the personalized report follows later, so no confidence score appears in chat. Get the confidence and cold-start timing from LangSmith with the langsmith-qutis-traces skill (project dermascan-pipeline, run metadata.confidence).
7. First image after idle triggers a MedGemma cold start (about 60 s on Modal). Warm GPUs stay up only for a few minutes, so tell the client to record the demo right after the trace shows the medgemma job finished.
7b. the client's standing profile for questionnaires: no skin allergies, no current medications, not pregnant, not breastfeeding. Answer these myself without asking the client; only ask if the question is new or ambiguous. Add 'I only need the text-based review' for product reviews.
7c. Run end to end without prompting: send the photo, answer questions, then query Qutis for the result (qutis_send_message asking for the text-based result and decision confidence). Reply to the client with a short voice note AND the full compiled Qutis report text in a text message, including decision confidence (product: from the report and LangSmith signal_rules:product; skin analysis: confidence in LangSmith metadata). Email the report only if the client asks.
7d. Reports are CLIENT-FACING (Client). No tech words (no LangSmith, MedGemma, traces, GPU, cold start, timing). Use plain words: 'confidence: high/moderate/low' plus the number as a percent for skin reviews (e.g. 78%). Always include: case ID, date, findings, suggestions with product images, the confidence line, the offer to connect a dermatologist (consent), the analysed skin image, a short 'educational only' disclaimer, and the Qutis logo. Deliver as a nicely designed PDF (fpdf2 on this server; scripts in workspace/scripts) with a short WhatsApp message 'Your report is ready' plus a voice note narrating the key points. Ask the client if he wants it emailed (client_email@example.com). Qutis logo: use the file the client shared (save under workspace/media/brand/).
8. To check for the specialist report, call qutis_get_turn with the last request_id, and look for new outbound:messages runs in LangSmith. Do not claim the report arrived unless one of them shows it.

Prefer a short voice-note reply on WhatsApp when the user is on the go.
