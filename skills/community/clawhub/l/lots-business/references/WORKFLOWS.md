# LotsBusiness Common Workflows

## 1. Start a business (no website yet)

```
1. Already listed on lots.business (an unclaimed listing)? claim_business, then verify_business_claim
2. create_business(name, business_type, category_slugs, city_slug or city and state, country_code, phone)
   with only the values the owner confirms; categories from list_business_categories ("other" when nothing fits)
   -> not live, nothing paid. NOT_LIVE_LIMIT: an account has at most 2 businesses that are not live
   the free directory listing is on; list_in_directory: false only if the owner does not want it
3. get_business_completeness(business_id)           -> ask the owner only for what is missing
4. update_business (details, hours for all seven days, links) / set_business_services / set_business_faqs / business_media(action: "add")
```

## 2. Build the free website and publish it

```
1. get_build_status(business_id)                     -> the interview questions, allowance (1 build and 3 AI edits
                                                        with the free website) and website.state (free / free_used / paid)
   free_used: this business's website needs to go live (a plan or pay as you go); tell the owner (workflow 3), or use the business that holds it
2. build_site_with_ai(business_id, answers)          -> free; nothing to confirm
3. get_build_status(business_id) until ready         -> the private preview link (1 hour; the draft stays)
4. Show the owner the preview; changes: build_site_with_ai(business_id, instruction), or by hand with
   get_site_content / update_site_content (free, unlimited; one page, no own script)
5. publish_site_content(site_id)                     -> only after the owner approves; live on yourname.lotssite.com
   waiting_for_review: it goes live by itself within a few minutes when the safety check passes
   SITE_REVIEW_REFUSED: tell the owner what the check found; change it and publish again
```

## 2b. Go live (own domain, business email, more pages)

```
1. go_live(business_id)                              -> how (plan, credits: pay as you go or past a full plan at its rate, or pay), message
   a manager or viewer gets may_go_live: false: ask the owner or an admin
2. go_live(business_id, confirm: true)               -> only after the owner agrees to the price
   how was "pay": create_checkout(plan, cycle, business_id) or create_checkout(amount_usd, business_id); see workflow 3
```

## 3. After a checkout

```
1. create_checkout(..., business_id)                 -> give the owner the link; never pay for them
2. When they say they paid: go_live(after_payment: true, business_id, paid_with: "plan" or "credits")
   "plan" after a plan checkout; "credits" after a credits top-up (pay as you go)
3. activated lists what went live; to_choose: the plan has fewer places than businesses waiting,
   so the owner picks and you call go_live(business_id, confirm: true)
   nothing yet: the payment can take a minute; call once more, or check get_billing
```

## 4. Already have a website: the free report

```
1. website_reports(action: "run", url, service, town)            -> up to 3 minutes; public addresses only
   status running: website_reports(action: "get", report_id) a minute later; failed: pass on message (not counted)
   REPORT_LIMIT: 2 per account every 30 days (details.limits.next_free_at); REPORT_BUDGET: try after retry_after
2. Pass on each check's issues and fixes; offer only what next lists. Never promise a ranking
3. website_reports(action: "list")                              -> one per website, with limits (used, left, next_free_at)
```

## 5. Move my website to LotsBusiness

```
1. website_reports(action: "run", url, service, town)            -> workflow 4
2. create_business(...) with the details the report found (confirm them with the owner)
3. build_site_with_ai(business_id, report_id)        -> or from_website; reads the home page and up to 5 main pages
   and rebuilds it with their own words, fixing what the report found (free with the free website, workflow 2)
4. get_build_status(business_id)                     -> from_site and before_after; show the owner the preview
5. publish_site_content (free website); go_live first only for the own domain (price, then confirm: true)
6. site_domains(action: "connect", site_id, hostname) with the domain they already own; the old site works until they switch
7. Link their Google profile (workflow 9), then workflow 10. Never offer to buy or transfer a domain
   To keep a static site exactly as it is instead: import_static_site once the business is live
```

## 6. Website from a kit (live business)

```
1. create_site(business_id, from_kit, theme)         -> kits: salon, clinic, restaurant, trades, professional, agency
2. preview_site_content(site_id) and send the owner the preview link; changes with update_site_content
3. publish_site_content(site_id)                     -> only after the owner approves
```

## 7. Custom website written by you (live business)

```
1. get_site_guide                                    -> markers, editable regions, quality bar
2. create_site(business_id)
3. upload_site_image(site_id, path="images/shop.jpg", image_url)   -> add it to the draft (change op add_asset)
4. list_site_section_types, then update_site_content(site_id, content or changes)   -> custom sections for a designed site
5. preview_site_content(site_id) and screenshot_site: fix every page check error, share the preview, publish_site_content after approval
```

## 8. Own domain and business email

```
1. site_domains(action: "connect", site_id, hostname="www.example.com")   -> the DNS record to add
2. The owner adds it at their registrar
3. site_domains(action: "status", site_id)                             -> wait for active
4. business_email(action: "setup", business_id)                           -> the ownership TXT record to add
5. business_email(action: "verify", business_id) after the owner adds it
6. The owner finishes in LotsMail (manage_url): it shows the mail records (MX, SPF, DKIM, DMARC), checks them, and creates mailboxes
```

## 9. Google Business Profile

```
1. start_google_business_oauth(business_id)          -> the owner connects Google in their browser
2. get_google_business_connection_status             -> an existing profile? link_google_business_location instead
   0 profiles found? Maybe the wrong Google account: disconnect_google_business(confirm: true, after the owner agrees), then step 1 again (Google's account chooser)
3. search_google_business_categories(query)          -> the Google category name
4. prepare_google_business_profile(business_id, google_account_name, google_category_name)   -> show the owner the exact payload
5. create_google_business_profile(preview_id, confirmation_token)   -> only after the owner approves
6. google_business_verification(action: "options")          -> offer what Google offers; never promise the result
7. google_business_posts(action: "create", business_id, summary, image_url or call_to_action)   -> after the owner approves the text
```

## 10. Same details everywhere

```
1. check_same_details(business_id)                   -> google, website and directories next to the business's details
   pass on summary; compared is how many places were really checked
2. Google differs: prepare_google_business_update(business_id, from_business: true)   -> show the owner the changes
   then apply_google_business_update(preview_id, confirmation_token) after their yes
3. A directory differs: the owner updates it there, then business_directories(action: "record", ..., status) again
```

## 11. Local directories

```
1. business_directories(action: "list", business_id)            -> audited directories for its country and trade
2. business_directories(action: "pack", business_id)                     -> the same facts for every directory; fix anything in `missing` first
3. The owner or agency submits on each directory's site
4. business_directories(action: "record", business_id, directory_id, status, listing_url)
```

## 12. Agency: build for a client, then hand it over

```
1. create_workspace(name="Acme Agency")
2. workspace_members(action: "invite", workspace_id, email, role="manager")   for the team
3. create_business(..., workspace_id) and build its site as in workflow 2 (or 6 and 7 once it is live)
4. approval_links(action: "create", business_id, scope="all")                 -> the client approves without an account
5. business_handover(action: "preview", business_id)                         -> show the person what moves and what stays, and why
6. business_handover(action: "start", business_id, to_email)                  -> the client accepts into their own workspace; the business and its linked apps move in one step and they pay from then on
7. business_handover(action: "finish", business_id)                           -> later, moves what waited (see moves in business_handover(action: "list"))
```
