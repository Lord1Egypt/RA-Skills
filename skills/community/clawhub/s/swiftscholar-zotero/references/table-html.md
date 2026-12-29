# Table Formatting Guide

Read this reference when transcribing paper tables with multi-level headers or merged cells (`rowspan` / `colspan`).

## Format Selection

| Case | Format |
| --- | --- |
| Extracted table image is available and user prefers visual embedding | Embed the local image path, introduced by a sentence in text |
| Flat rectangular grid (no merged cells) | Standard Markdown table |
| Any merged cells (`rowspan` or `colspan`) | HTML `<table>` |

Markdown tables cannot represent row or column spans. Never fake multi-level headers with empty columns (`| |`).

## Anti-Pattern: Empty Markdown Columns

Avoid this — it does not express that `Model A` and `Model B` each span 3 columns:

```markdown
| Method | Model A | | | Model B | | |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| | Acc | F1 | Loss | Acc | F1 | Loss |
| Baseline | 61.00 | 53.00 | 1.46 | 46.00 | 59.00 | 1.49 |
```

## Correct: HTML `<table>` with `rowspan` and `colspan`

### Column-Group Header

```html
<table>
  <thead>
    <tr>
      <th rowspan="2">Method</th>
      <th colspan="3">Model A</th>
      <th colspan="3">Model B</th>
    </tr>
    <tr>
      <th>Acc</th><th>F1</th><th>Loss</th>
      <th>Acc</th><th>F1</th><th>Loss</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Baseline</td>
      <td>61.00</td><td>53.00</td><td>1.46</td>
      <td>46.00</td><td>59.00</td><td>1.49</td>
    </tr>
    <tr>
      <td>Ours</td>
      <td>64.20</td><td>57.80</td><td>1.21</td>
      <td>58.40</td><td>62.10</td><td>1.18</td>
    </tr>
  </tbody>
</table>
```

### Row Header + Column Groups

```html
<table>
  <thead>
    <tr>
      <th rowspan="2">Regime</th>
      <th colspan="2">Training</th>
      <th colspan="2">Evaluation</th>
    </tr>
    <tr>
      <th>Metric X</th><th>Metric Y</th><th>Metric X</th><th>Metric Y</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Small budget</td>
      <td>-90.9%</td><td>-34.7%</td><td>-96.5%</td><td>-76.1%</td>
    </tr>
    <tr>
      <td>Large budget</td>
      <td>-92.5%</td><td>-46.6%</td><td>-98.5%</td><td>-85.6%</td>
    </tr>
  </tbody>
</table>
```

## Fidelity & Formatting Rules

- If the HTML `<table>` sits inside an indented list or block, keep consistent indentation on every line.
- Keep column headers verbatim from the original paper; do not rename headers or merge distinct columns.
- Preserve exact numeric precision, signs (`+`/`-`), percentages, and units from the paper — never round or pad trailing zeros.
