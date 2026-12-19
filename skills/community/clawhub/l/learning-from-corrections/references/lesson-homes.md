# Lesson homes

Read this at step 7 when it isn't obvious where a lesson goes, or when a correction has come back a second time.

The layers themselves (persona, standing rules, profile, memory, skills, strategy notes, task records) are listed in the agent-memory skill.

## Examples

Each correction below is followed by the lesson and the home it goes in.

- "That's last year's price." If the price list was stale, refresh the source and note in the quoting skill that prices are read from the live list each time. The price itself lives in the price list, never in memory.
- "I hate bullet points in emails." User profile, worded as "The owner prefers emails as plain paragraphs without bullets."
- "You sent the report to the old address." Fix the record that holds the address. If the agent used a remembered address, correct that memory entry at its home.
- "Never use that courier for fragile items." If it's a business decision, strategy notes or the shipping skill, as a rule with the reason. Check whether the owner meant all fragile items or one order before generalising.
- "This client wants invoices in their purchase order format." The client's notes or a client reference file inside the invoicing skill. Keep it out of the general invoicing steps.
- "Why did you stop? I told you to finish it." A rule for all work. It goes in the standing rules, worded as what finished means.
- "We decided last month to stop selling the small size." Strategy notes, and search the tracker for any open work that still assumes the small size.

## Right and wrong entries

- Wrong. "Tuesday's email to the customer was too long." Right. "Customer replies answer the questions in the order asked, then stop."
- Wrong. "Always write short reports!" in memory. Right. "The owner prefers reports of five lines or fewer" in the user profile. An imperative read back weeks later can override what the person is asking for today.
- Wrong. Appending a line telling the agent to ignore step 4 and use the API instead. Right. Rewriting step 4 to use the API.
- Wrong. A new skill named after one client's job. Right. A section or reference in the skill for that kind of job.

## When the same correction comes back

Work out which of these happened, fix that cause, then re-record.

- Never saved. The lesson lived only in chat. Save it now and treat the miss as the bigger fault.
- Wrong home. The rule sits in a skill the agent doesn't load for this job, or in memory where it is drowned out. Move it to the layer that is read when this job runs.
- Out-voted. Another rule says the opposite and was read later or worded more strongly. Fix the contradiction at its source.
- Overfitted. The rule was worded around the first example and didn't match the second. Rewrite it as the general principle.
- Too weak. "Consider" or "where possible" let the agent skip it. Make it a plain rule with its reason.
- Not tested. Nobody checked that the next run read the change. Check it this time.

Something said twice usually applies more widely than one job. After fixing the cause, consider whether it belongs in the standing rules or the user profile.
