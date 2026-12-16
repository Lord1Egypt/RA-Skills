# Verdict, weights and confidence - how to redo the arithmetic

The verdict is a weighted sum of named components, each with a published weight and a stated reason. It
is deterministic: there is no model, no sampling and no randomness, so the same inputs produce the same
document.

## Weights

| Weight | Component |
| --- | --- |
| 18 | `rebrand_template_marker` - the operator's own rebrand block or data-company placeholders are present |
| 15 | `brand_mismatch_static_vs_runtime` - the static HTML names a different company than the runtime brand |
| 15 | `hidden_endpoints_encoded` - a collection endpoint is stored base64-encoded in the source |
| 12 | `host_is_not_claimed_brand_domain` - the page claims a corporate brand but is not served from that brand's domain |
| 12 | `form_collects_identity` - the form asks for identity fields (name plus e-mail plus profile URL) |
| 10 | `lands_on_free_hosting` - the destination is a free, self-publishable hosting platform |
| 10 | `form_posts_to_third_party` - the form targets a different origin than the page it sits on |
| 10 | `form_hidden_honeypot` - an off-screen field no human can fill |
| 10 | `domain_age_under_90d` - the registrable domain is younger than 90 days |
| 8 | `hidden_embed_content` - the real content sits inside an embed or escaped payload |
| 8 | `host_carries_brand_token` - the host or path borrows a brand token on somebody else's platform |
| 8 | `sender_domain_no_mail_auth` - the sender's domain publishes no SPF and no DMARC |
| 8 | `sender_domain_mismatch_brand` - the sender domain is not the domain of the claimed brand |
| 8 | `decoded_endpoint_free_host` - the decoded destination is another free-hosting origin |
| 8 | `tls_cert_unusable` - the certificate could not be validated |
| 8 | `message_compensation_without_figure` - compensation promised with no amount anywhere |
| 6 | `link_is_a_shortener`, `runtime_brand_hydration`, `kit_wording`, `sender_domain_is_free_mailbox`, `message_pressure_wording`, `message_asks_for_documents` |
| 5 | `long_redirect_chain` (two or more hops), `second_stage_page` |
| 4 | `per_recipient_token`, `noindex_page`, `tls_cert_under_30d`, `message_names_no_company` |
| 2 | `message_unpaid_step_first` |

The total is capped at 100.

## Bands

- `phishing` - 70 or more points, or 55 or more with at least one hard marker present (rebrand block,
  brand mismatch, encoded endpoint, third-party form post).
- `suspicious` - 40 to 69 points.
- `no_evidence_found` - under 40 points, with at least one component measured. The document carries an
  explicit sentence saying this is not a clean bill of health.
- `unknown` - nothing measurable, or the content could not be read. This is reported as its own verdict,
  never as a low score.

## Confidence

Confidence is the share of components whose inputs were actually readable: `high` at 80% or more,
`medium` at 50% or more, `low` below that. The document states the ratio, e.g. "19/27 components
measurable from what we could read", so a low-confidence number is never presented as a certainty.

Two rules keep the number honest and are worth copying into any similar model:

1. A component that could not run earns zero points AND is flagged as unmeasured, so it neither inflates
   the score nor masquerades as a negative finding. A check that ran and found nothing is recorded as
   measured-with-zero, which is a different statement.
2. An unmeasurable answer is never substituted from a different population. If RDAP returns no
   registration event, or a platform subdomain makes the domain age meaningless, the component says so.

## Reading the document

- `redirect_chain` - every hop with its status and the location it handed back.
- `evidence[]` - one row per triggered component with a severity and the reason in words.
- `components[]` - every component with `points`, `max`, `measured` and its reason, so the arithmetic can
  be redone component by component.
- `data_collected_by_form` - the identity fields asked for, the honeypot field, password fields and the
  submit targets, plus a plain sentence naming what a reader would hand over.
- `decoded_hidden_endpoints` - the destinations decoded out of the page source, with their kind; they are
  recorded, never called.
- `sender_assessment` - the badge caveat, the sender domain's mail authentication and the brand match.
- `do[]` - the actions that follow from the findings, and `report_templates{}` - paste-ready text for the
  platform, the hosting provider and the impersonated company.
- `not_checked[]` - what this method cannot answer, so no reader mistakes silence for clearance.
