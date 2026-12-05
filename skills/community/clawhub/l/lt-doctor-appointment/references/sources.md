# Review sources: what each is worth

Checked 2026-11. Re-check now and then; sites change.

| Source | Who writes | Who runs it | Per-doctor? | Used how |
|---|---|---|---|---|
| **pincetas.lt** | Anyone, anonymous or registered | Independent review site | Yes, plus licence, detailed scores, per-workplace ratings | Main review signal; scripted |
| **manodaktaras.lt** | Only patients who booked through it | Booking company paid by clinics | Yes, plus what the doctor treats, languages, education, prices, its own free times | Verified-visit volume and texts; scripted, but not used to separate doctors |
| tevu-darzelis.lt, supermama.lt forums | Parents | Parenting portals | In threads | Personal experiences via web search (context, not ratings) |
| reddit.com/r/lithuania and city subreddits | Residents, expats | Community | In threads | Personal experiences via web search (context, not ratings) |
| Google Maps | Anyone | Google | Clinic only | Only when the clinic is the question |
| Clinic testimonial pages (e.g. hila.lt/atsiliepimai) | Patients, as chosen by the clinic | The clinic | Yes | Ignore: the clinic selects them |
| whatclinic.com, bookimed.com | Few | Medical-tourism businesses | Clinic | Ignore: thin and commercial |

## pincetas.lt

- Each review has a date, recommend / not recommend / neutral, and registered or anonymous. Registered reviewers show how many reviews they've written. Anonymous reviews show the IP in the page; the script drops it.
- **Old negative texts are hidden.** Negative reviews older than about 3 years show "Neigiamas atsiliepimas parašytas prieš N m., todėl nebeaktualus ir nerodomas" ("this negative review was written N years ago, so it is no longer relevant and not shown") instead of the text. The vote still counts toward the site's percentage. Profile owners can also hide the text of reviews older than 5 years.
- The site's % is all-time, so a doctor who improved (or got worse) years ago carries the old record. That's why the script reports recency-weighted and last-24-months figures alongside it.
- **Detailed scores:** 1–5 averages on seven questions (waiting, diagnosis accuracy, treatment effect, answers, time given, follow-up, price) are shown as `detailed_ratings`. They're all-time, like the %.
- **Licence:** title, issue date and status (`licences`), which tells you roughly how long the doctor has practised. Also each workplace's own % and review count (`workplace_stats`).
- There is also a per-year cumulative "% recommend" chart (`cumulative_recommend_pct_by_year`). It's cumulative, so year-on-year changes are damped.
- Specialty labels can differ from IPR's (e.g. a cardiologist listed under "Vidaus ligos" (internal medicine)). The report flags this as `listed as: …`.

### Leaving a review on pincetas.lt

Checked 2026-11-30. `SKILL.md` step 7 says how the agent helps; these are the site's facts.

- **Where:** the *Įvertinti gydytoją* button on a doctor's page leads to `https://www.pincetas.lt/doctor/<id>/rate`. The `<id>` is the number in the doctor's page address, `/gydytojas/<id>/<slug>`.
- **Login:** the scores can be saved without an account. Writing a comment needs a login, by email, Google or Facebook.
- **Captcha:** the submit button (*Išsaugoti įvertinimą*) is protected by reCAPTCHA.
- **Nine questions**, each with fixed options that include a "can't say" answer. Read the wording and options from the live page:
  1. Would you recommend the doctor to a family member? (yes / no / no opinion)
  2. How long did you wait to be seen?
  3. How accurately was the problem diagnosed?
  4. Was the treatment effective?
  5. Were all your questions answered?
  6. Was enough time given?
  7. Did the doctor follow up after the visit?
  8. How do you rate the prices?
  9. Did you pay the doctor personally?
- **Rules** (pincetas.lt/kontaktai/#comments):
  - **Whose experience:** only your own.
  - **Not allowed:** knowingly false or ambiguous information; unethical or "too emotional" reviews; unfounded accusations; insults; obscene language; adverts, links, phone numbers or email addresses of third parties.
  - **Shown publicly:** only the review's date, not the reviewer's contact details.
- **Moderation:** each review is checked automatically before it appears, which can take up to two working days. The site can refuse it or publish only part.
- **Clinics can dispute a negative review.** It can be removed, or hidden while the clinic contacts the patient. A hidden one still shows that a negative review exists.

## manodaktaras.lt

- Only people who booked a visit through the platform can review ("Atsiliepimus gali palikti tik pas šį gydytoją apsilankę manodaktaras.lt vartotojai"), so the reviews are verified.
- The platform is paid by clinics, and almost every profile scores 100%. A doctor with 33 of 33 positive here can have around 55% on pincetas.lt. Use it for the texts and the volume of recent verified visits, not as a rating.
- **Structured data** on the page gives prices per service and clinic, and its own free times (often paid slots that aren't in IPR). The "about" block lists what the doctor treats, licences, languages, education and training. The script keeps the site's own section labels rather than assuming them.
- It lists sub-specialty tags (Aritmologas, Echoskopuotojas, Sporto medicinos gydytojas, …), which help narrow the choice of doctor.

## Forums and Reddit

- These are the most community-driven sources, but you can't query them well with a script: Reddit's JSON API returns 403 to anonymous clients, and tevu-darzelis.lt uses Google Custom Search in the browser. The agent should search the web for the doctor's name and read the threads.
- Expect few hits per doctor. Absence means nothing. Posts are personal experiences, not ratings, and are often years old, so check dates.
