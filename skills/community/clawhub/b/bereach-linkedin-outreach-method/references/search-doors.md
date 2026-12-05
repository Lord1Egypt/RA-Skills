# Finding people

## People already in the account (first, always)

- Count: `bereach_contacts` with `engaged: false`, `outreachStatus: "none"`, `lifecycleStage: "contact"`,
  `doNotContact: false`, `limit: 1`; read `total`. Without `engaged: false` the call answers only people
  already touched, and nothing fails.
- Read them: the same call with `hasProfileData: true`, `sortBy: "profileUpdatedAt_desc"`, `limit: 100`,
  then `nextPage`. There is no title, headline or place filter: sort the rows yourself by `headline`,
  `currentRole` and `company`. For one list, add its `campaignId`; its rows then carry `whyNow`.
- Stop reading once enough people fit for this batch. Never page a whole account.
- Before inviting, take out anyone `bereach_invitations` with `direction: "sent"` already lists, and
  anyone the same contacts call returns with `engaged: true` (touched in a way their status does not show).

## When more people are needed

Ask the user nothing the tools can answer. The first row that fits what they said:

| The user has | Door | Saved to the list |
|---|---|---|
| Names or profile addresses | `bereach_get_profile` with `profileUrls`, up to 25 a call | yes |
| A subject their buyers post about | `bereach_find_posts` (one to three words, each angle its own search), then `bereach_collect_engagers` on the two or three best posts | authors yes unless `save: "skip"`; engagers always |
| Nothing yet, LinkedIn connected | `bereach_recommended_people` | yes |
| Companies by name | `bereach_find_employees`, or `bereach_find_people` with the company and a role | yes |
| Customers they want more of | `bereach_find_people` with `likeCompanies` (companies like them, never them) | yes |
| An event at the company (a raise, a new executive) | `bereach_find_signals`: events first, read them, then resolve the chosen companies with the role | at resolve |
| A role, a kind of company, a place | `bereach_find_people`, one call per role and kind of company | yes |

- Plan the searches yourself from everything known (their website, memory's `offering`, their words), each
  part in its own field: `filters.title` every way the role is written, most wanted first, in English and
  the market's languages; `filters.industry` and `filters.employees`; `filters.location` and
  `filters.countryCode`. Ask only what none of that answers. A role, kind or place you merely propose is not
  searched until the user picks it.
- Posts come back unchecked: read them and remove the authors whose post is off the subject, in one
  `bereach_contact_update` (`lifecycleStage: "rejected"`, the list's `campaignId`).
- A search that returns mostly people already known: change one part (another title, one more place),
  never loosen a criterion without asking.
- A dated reason to write for a whole list: `bereach_add_signals`, then again with `start: false` for its
  progress. Job ads are a weak reason: say so.

## Links to give (one, when its step is done)

| When | Link |
|---|---|
| A search ran | the list link it returned |
| Invitations went out | https://chat.bereach.ai/connections |
| First messages wait for a read | https://chat.bereach.ai/drafts |
| LinkedIn is not connected | https://chat.bereach.ai/connect/linkedin, or the link the refusal carries |

A `fixUrl` that starts with `/` gets `https://chat.bereach.ai` in front.
