import { extname } from 'node:path'
import { build, check, html, json, parse, publicText, record } from './local.mjs'

// Extract explicit pairs only. Stop on ambiguous structures rather than
// appending unrelated paragraphs, hidden comments or sample code.
function extract(text, ext) {
  if (ext === '.json') {
    const rows = parse(text)
    check(Array.isArray(rows), 'Use an array of question and answer objects.')
    return rows.map((row, index) => {
      check(
        record(row) &&
          Object.keys(row).length === 2 &&
          Object.hasOwn(row, 'question') &&
          Object.hasOwn(row, 'answer'),
        'Expected only question and answer in item ' + (index + 1) + '.',
      )
      return { ...row, source: { item: index + 1 } }
    })
  }
  check(['.txt', '.md', '.markdown'].includes(ext), 'Use a .json, .txt, .md or .markdown input file.')
  check(
    !/<!--|^\s*(?:```|~~~|---\s*$)/m.test(text),
    'Remove comments, metadata and fenced code, or supply reviewed JSON.',
  )
  const rows = []
  const lines = text.split('\n')
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim()
    const q = /^Q:\s*(.+)$/i.exec(line)
    const heading = /^#{1,6}\s+(.+[?？])$/.exec(line)
    if (!q && !heading) {
      check(!/^[QA]:/i.test(line), 'Unpaired FAQ label on line ' + (i + 1) + '.')
      continue
    }
    const start = i + 1
    while (i + 1 < lines.length && !lines[i + 1].trim()) i++
    const paragraph = []
    if (q) {
      const answer = /^A:\s*(.+)$/i.exec(lines[i + 1]?.trim() || '')
      check(answer, 'Missing A: after question on line ' + start + '.')
      paragraph.push(answer[1])
      i++
    } else {
      while (i + 1 < lines.length && lines[i + 1].trim() && !/^\s*(?:#+\s|[QA]:)/i.test(lines[i + 1])) {
        paragraph.push(lines[++i].trim())
      }
      check(paragraph.length, 'Missing answer after heading on line ' + start + '.')
    }
    const end = i + 1
    let next = end
    while (next < lines.length && !lines[next].trim()) next++
    check(
      next === lines.length || /^\s*(?:#+\s|Q:)/i.test(lines[next]),
      'Additional prose after line ' + end + '. Use JSON to preserve multi-paragraph answers.',
    )
    rows.push({
      question: (q || heading)[1],
      answer: paragraph.join('\n'),
      source: { startLine: start, endLine: end },
    })
  }
  return rows
}

const md = (value) =>
  value.replace(/[\\#<>*_{}\[\]()!`~|&]/g, '\\$&').replace(/^(\s*)([-+]|\d+[.)])\s/gm, '$1\\$2 ')
build((text, name) => {
  const rows = extract(text, extname(name).toLowerCase())
  check(
    rows.length >= 1 && rows.length <= 80,
    'Supply 1–80 explicit questions and answers. No questions are inferred.',
  )
  const seen = new Set()
  for (const [index, row] of rows.entries()) {
    row.question = publicText(row.question, 180, 'question ' + (index + 1))
    row.answer = publicText(row.answer, 4000, 'answer ' + (index + 1))
    const key = row.question.normalize('NFKC').replace(/\s+/g, ' ').toLowerCase()
    check(!/[\r\n]/.test(row.question), 'Use one line per question.')
    check(!seen.has(key), 'Repeated question at item ' + (index + 1) + '. Resolve duplicate answers first.')
    seen.add(key)
  }
  const list = rows
    .map(
      ({ question, answer }) =>
        '<details open><summary>' + html(question) + '</summary><p>' + html(answer) + '</p></details>',
    )
    .join('\n')
  const ld = json({
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: rows.map(({ question, answer }) => ({
      '@type': 'Question',
      name: question,
      acceptedAnswer: { '@type': 'Answer', text: answer },
    })),
  }).replace(/[<>&\u2028\u2029]/g, (c) => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'))
  const page = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Frequently asked questions</title>
<style>
body{color:#163733;background:#f4f8f5;font:17px/1.6 system-ui;margin:auto;padding:7vh 5vw;max-width:42rem;overflow-wrap:anywhere}
h1{font-size:clamp(2rem,6vw,3rem);letter-spacing:-.05em;line-height:1.08}
details{border:1px solid #cfdfd7;background:white;border-radius:1rem;padding:1.25rem;margin:.85rem 0}
summary{cursor:pointer;color:#07594c;font-weight:650}p{margin:.75rem 0 0;white-space:pre-line}
</style>
<script type="application/ld+json">${ld}</script></head>
<body><main><h1>Frequently asked questions</h1>
${list}
</main></body></html>
`
  return {
    'faq.html': page,
    'faq.md': rows.map((r) => '## ' + md(r.question) + '\n\n' + md(r.answer)).join('\n\n') + '\n',
    'faq.jsonld': ld,
    'sources.json': json(rows.map(({ source }, i) => ({ faq: i + 1, ...source }))),
  }
})
