# NDA guide

## Before you sign an NDA, check four things

1. **What counts as confidential?** Only information marked
   Confidential — not "all information" you ever hear.
2. **How long?** Two years from disclosure is standard for a
   freelance NDA. Five or ten years, or forever, is too long.
3. **Is something smuggled in?** A non-compete does not belong
   in an NDA. Neither does an IP transfer.
4. **What happens when it ends?** The NDA should say the
   secrets are returned or destroyed on request.

## Use the template

```text
python3 scripts/contract_scan.py nda --output my-nda.md
```

Fill in the names, the date, and the governing law before
signing. The template has a narrow confidentiality definition,
a 2-year limit, a portfolio carve-out, return-or-destroy, and
no restriction on other work. Scan it afterwards:

```text
python3 scripts/contract_scan.py scan my-nda.md --type nda
```

It should come back clean. If you change it, scan it again.

This is general information, not legal advice.
