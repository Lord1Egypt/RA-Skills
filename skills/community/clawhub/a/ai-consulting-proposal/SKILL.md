---
name: ai-consulting-proposal
description: >-
  Use when an AI or automation consultant wants to turn discovery notes or
  client interviews into an ROI-led proposal and close: pains sorted into make
  money, improve quality or save time with a dollar value backed by a client
  quote, a conservative headline ROI, a price set off the year-1 return, "done
  when" tests, and a same-day invoice and e-sign close, even if they never say
  "ROI". Also for structuring a paid assessment before the proposal. Not for
  running the discovery itself, strategy decks (use strategy-memo), sales pages
  or ads (use sales-copy), editing a finished proposal (use wordsmith), or
  contract wording. Drafts only; it never sends an invoice or contract.
version: 0.1.0
metadata:
  openclaw:
    requires:
      anyBins:
        - python3
    homepage: https://skillsmith.tech/
---

# ai-consulting-proposal

Turn what a client told you into a proposal they can say yes to: the money
first, every number in their own words, a price that is a fraction of the
return, and a close that takes minutes. The method comes from Corey Ganim
([@coreyganim](https://x.com/coreyganim)), who described how his team closed
a large AI consulting deal
([post](https://x.com/coreyganim/status/2128936375198310503)). The steps below
are restated, and his figures are starting points to adjust, not rules.

Open `references/proposal-outline.md` before you write the proposal: it holds
the ledger format, the section order and the close email. Open
`references/trigger-cases.md` only when you are tuning this description.

## Ground rules

- **No quote, no number.** A dollar figure needs a client quote beside it, or a
  formula built from inputs the client gave. A figure you guessed is an
  assumption: label it, keep it out of the headline, and list it apart.
- **Never invent a figure.** Missing hourly rate, volume or margin? Write
  `[supply this]` and ask once. Do not fill it from a "typical" business.
- **Conservative headline.** The headline ROI is the sum of quoted or derived
  pains only. Say plainly what you could not quantify. That keeps the number
  believable and is the opening for the next piece of work.
- **ROI leads.** The proposal opens with the return, and the numbers stay in
  view for objections. Features and tools come after.
- **Price off the return.** Implementation is a share of the year-1 return.
  Start at 30% (Corey's figure) and say if the client's context calls for
  another rate. Show the rate and the arithmetic.
- **Every feature has a "done when".** One sentence a person can check, with no
  "works well" or "good UX".
- **Drafts only.** Write the proposal, the invoice email and the close
  checklist. Do not send an email, an invoice or a contract, and do not draft
  contract terms: send those to the person's lawyer or contract template.
- **Hand off the neighbours.** The discovery itself, strategy decks
  (`strategy-memo`), sales pages and ads (`sales-copy`), edits to a finished
  proposal (`wordsmith`). Name the skill and stop.

## Procedure

1. **Check the inputs.** You need what the client said (interview notes or
   transcripts), the pains found, and any numbers they gave. No discovery yet?
   Go to step 2. Otherwise skip to step 3.
2. **Sell a paid assessment first.** Offer a fixed-fee assessment before the
   bigger proposal, and credit the fee toward the build if they sign within a
   set window (Corey: $5K, 7 days; set your own). Interview the owner first,
   then write the team's questions using the owner's own words. Record
   quotes with the speaker's name.
3. **Build the pain ledger.** One row per pain, in the JSON format in
   `references/proposal-outline.md`: bucket (`make_money`, `improve_quality`,
   `save_time`), annual value, the formula or quote that supports it, the
   speaker, and `basis` (`client_stated`, `derived`, or `assumption`). List
   what you could not quantify in `unquantified`.
4. **Run the numbers.** `python3 scripts/roi_pack.py check ledger.json` and fix
   every error, then `python3 scripts/roi_pack.py summary ledger.json` for the
   bucket table, headline ROI, price and build order. Paste the numbers it
   prints. Do not re-add them by hand.
5. **Write the proposal.** Follow the section order in the outline: ROI
   headline, bucket table, what is not quantified, price and its arithmetic,
   features each with its quote beside the dollar figure and a "done when",
   build order by speed to ROI, training (Corey offered three 60-minute
   workshops with the core team), terms handed to the client's own contract.
6. **Prepare the close.** Draft one email with a one-click invoice and the
   onboarding plan together (Corey's was paid 18 minutes after it went out), and
   a checklist to send the contract for e-signature the same day as the verbal
   yes. Mark both as drafts for the person to send.
7. **Run the checklist, then report.**

## Pre-ship checklist

- [ ] Every pain has a bucket, an annual value, a speaker and a quote or formula
- [ ] No assumption is inside the headline ROI
- [ ] `roi_pack.py check` exits 0 and its numbers are the ones in the proposal
- [ ] The proposal opens with the ROI, and price and rate are shown with the arithmetic
- [ ] Each feature has one checkable "done when" and sits beside the dollar figure it backs
- [ ] The build order runs from fastest to slowest return
- [ ] What could not be quantified is stated
- [ ] The close email and the e-sign checklist are drafts. Nothing was sent. No contract terms were written

## Report

Lead with the headline ROI and the price, then the bucket table and the open
assumptions. Then the proposal path and the two close drafts. End with the one
thing the person must supply or send themselves.
