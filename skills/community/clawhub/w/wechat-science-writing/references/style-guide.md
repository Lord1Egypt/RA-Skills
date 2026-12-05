# WeChat Science Writing Style Guide

## Scope

Use this guide for long-form science, technology, health, social science, and ideas articles prepared for WeChat Official Accounts. Adapt typography and branding to the target account.

## De-AI Editing Pass

Before layout, rewrite prose that shows machine-like habits:

- Repeated `不是……而是……`, `不仅……而且……`, and other binary constructions
- Mechanical three-item lists or three-part paragraphs
- Formulaic transitions such as `此外`, `综上所述`, `由此可见`, `值得注意的是`
- Inflated claims such as `至关重要`, `关键转折点`, `深刻证明`
- Vague attribution such as `专家认为` when a concrete source exists
- Excessive bold, decorative headings, and one-line rhetorical paragraphs
- Paragraphs that restate the previous point in more abstract language
- Slogan endings or generic positive conclusions

Preserve named studies, figures, dates, sample sizes, source links, uncertainty, technical terms, and the author's point of view. Complete the rewrite rather than merely listing the patterns.

## Article Shape

A useful default is:

1. Title
2. Optional reading guide
3. Narrative opening
4. Claim-led sections
5. Explanatory figures where evidence requires them
6. Conclusion shaped by the argument
7. `参考文献`

Do not force every article into the same structure. Headings may use `01｜…`, questions, or another consistent scheme.

## Writing Craft

Before drafting or revising, read [writing-craft.md](writing-craft.md). Use its reader-promise, title, opening, section, detail, rhythm, evidence, and pre-layout checks.

The craft pass must not invent evidence, scenes, quotations, or data. A formatting-only request does not authorize a rewrite.

## Optional Reading Guide

Use a light-gray bordered table only when it improves navigation:

```html
<table style="border:1px solid #e8e8e8;border-collapse:collapse;width:100%;background:#fafafa;margin:0 0 28px 0;">
  <tbody>
    <tr>
      <td style="padding:18px 20px;font-size:15px;line-height:1.85;color:#555;">
        <p style="margin:0 0 10px 0;"><strong>本文约 4000 字，核心问题：</strong></p>
        <p style="margin:0 0 4px 0;">• 核心问题一</p>
        <p style="margin:0 0 4px 0;">• 核心问题二</p>
        <p style="margin:0;">• 核心问题三</p>
      </td>
    </tr>
  </tbody>
</table>
```

Use three to five bullets. The word count should be close to the actual body count.

## Mobile Body Styles

- Body: 16px, line-height 1.8 to 1.95, paragraph spacing 16 to 24px.
- Section heading: 20 to 22px, bold.
- Figure caption: 13px, muted color, centered.
- Reference: 13px, compact spacing.
- Prefer paragraphs of two to four mobile lines.
- Use one clear visual focus per screen where possible.
- Use full-width figures without decorative borders unless the account requires them.

## Figure Rules

Prefer a figure or table that directly supports the adjacent claim.

Suggested caption:

```text
图 N｜Author (Year), Figure/Table X. Explanation. Source: Journal, license.
```

Use only open-access or explicitly cleared figures. Verify DOI, retraction status, and license through [paper-research.md](paper-research.md). Do not reproduce a figure when rights are unclear.

## Ending

The ending should:

1. Return to the main question or opening scene.
2. State the strongest conclusion the evidence supports.
3. Name the remaining uncertainty or limitation.
4. End in the form the article actually needs.

An ending may be conclusive, conditional, practical, or open. Avoid vague rhetorical questions, forced calls to action, universal morals, and slogans used as substitutes for a conclusion.

## Cover

Use the target account's required dimensions and branding. When no requirement is supplied, use a clear editorial image at approximately 2.35:1, such as `1280×546` or `900×383`.

Do not add a logo, publication name, black panel, or wordmark unless the user requests it. The image should express the article's subject or tension rather than repeat a body chart.

## Summary

Write one sentence, normally 20 to 60 Chinese characters and never more than 120. State the article's question, finding, or consequence without exaggeration.

## Publishing Boundary

The default terminal action is `保存为草稿`. Public publishing requires a separate explicit request and confirmation immediately before clicking a public-publish action.
