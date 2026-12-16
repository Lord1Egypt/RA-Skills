# Indicator catalogue, refusal policy and request budget

Everything here is a PATTERN. No sender name, no profile link, no live worker name and no captured
base64 string from any real case appears in this package; the examples use reserved hosts so nothing can
be clicked by accident.

## 1. Link shape (judged before a socket is opened)

| Indicator | Why it matters |
| --- | --- |
| a shortener hop (share.google, zpr.io, bit.ly, t.co, lnkd.in and their kin) | the destination is hidden from the reader until the click |
| lands on a free, self-publishable platform (Google Sites, `*.workers.dev`, Pages, Vercel, Netlify, GitHub Pages, Firebase Hosting, Notion public pages) | anyone with a free account can publish there in minutes, so the host proves nothing about the brand |
| two or more redirect hops before the page shown | chains are used to break simple link analysis and to hide the origin |
| an opaque token in the path | consistent with one link generated per recipient, so a leak identifies the reader |
| the host borrows a brand token while sitting on somebody else's platform | e.g. a platform path segment carrying a bank's name |

## 2. Page source (read as data, never executed)

| Indicator | Why it matters |
| --- | --- |
| the operator's own rebrand block, i.e. a comment such as "EDIT THIS BLOCK TO REBRAND" and a small config object with name, wordmark and suffix | the page is a kit: five values are swapped and the same page becomes another company's campaign |
| a company name still present in the static HTML while a script substitutes a different brand at runtime | the previous campaign's name was never cleaned up, and the runtime brand is not the page's own content |
| content hidden inside an embed or an escaped payload | a scanner that reads page text sees almost nothing; only an unescaped view shows the real page |
| a form asking for name, e-mail and a profile URL | the harvest is a clean record plus a confirmed account, not a conversation |
| an invisible field no human can fill (off-screen container, `tabindex="-1"`, aria-hidden) | a kit screening automated researchers |
| the collection endpoint stored base64-encoded so the source contains no address | URL matching finds nothing; the destination is assembled at submit time |
| a next step that is another free-hosted page rather than a document | the escalation continues off the brand's own infrastructure |
| `noindex` on a page that claims to be a company's public notice | it asks not to be found |

## 3. Sender and message layer

| Indicator | Why it matters |
| --- | --- |
| a verified, premium or "recruiter" badge | it authenticates that an account exists and is claimed by someone; it says nothing about who is typing today, and a long-lived account is worth more to an attacker than a fresh fake |
| the sender writes from a consumer mailbox, not the company domain | real recruitment and real panels write from the company's own domain |
| the sender's domain publishes no SPF and no DMARC | nobody has constrained who may send as that domain |
| the message names no company, promises compensation with no amount, and applies pressure ("confidential", "by invitation", "a few seats") | the fog is deliberate: a vague offer cannot be fact-checked |
| the first step is an unpaid call before any written terms | commitment is extracted before any document exists |

## 4. Refusal policy and request budget (enforced in `scripts/check_link_locally.py`)

- https only; a non-https scheme is refused before any connection.
- Private, loopback, link-local, multicast, reserved and cloud-metadata destinations are refused after
  resolution, and every redirect hop is judged again before it is followed.
- At most five redirect hops and at most six GET requests per run, counted together, plus ONE TLS handshake to a host that passed the same destination check; 10 seconds per request, 2 MB per body.
- Redirects are never followed inside the HTTP client: every hop is judged before it is contacted and counted against the budget.
- No cookies, no referer, no JavaScript, no credentials, no ambient proxy or credential environment.
- One request per host is not a guarantee of invisibility: fetching a per-recipient link can tell its
  operator that somebody opened it. The script prints which host it contacted so this is visible, and
  it sends no cookies, no referer and nothing that identifies the caller beyond the address it
  connects from.
- The address of every hop is resolved ONCE, judged, and the connection is PINNED to that judged
  address, with TLS hostname verification retained. Resolving again at connect time is the rebinding
  gap a hostile name would use to pass the check and then reach an internal service.
- The script never issues POST, PUT, PATCH or DELETE against a target, never submits a form and never
  signs in. It therefore cannot see the page a victim would get after submitting.

## 5. Usage

```bash
python3 scripts/check_link_locally.py --link https://shortener.invalid/AbC123
python3 scripts/check_link_locally.py --link https://example.invalid/panel --show-evidence
```

The default run prints the impression (verdict, score, per-component reasons); `--show-evidence` adds the
raw findings. The script writes NOTHING to disk - there is no output file option, which is why the package
declares `file_write: none`. Exit code 0 means the run completed, whatever the verdict.

## 6. What this package will not do

It will not call the hosted paid check for you, hold or read a key, spend anything, submit a form,
authenticate anywhere, store your message text, or send a report to any third party. Those are decisions
for the operator of the agent, and the payment belongs to a separate artifact with its own declared
permissions.
