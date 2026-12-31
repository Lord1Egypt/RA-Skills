import { createHash } from 'node:crypto'
import { build, check, html, json, parse, publicText, record } from './local.mjs'

function copy(value, max, label) {
  const text = publicText(value, max, label)
  check(!/[<>\r\n]|javascript:/i.test(text), 'Use one line of plain text for ' + label + '.')
  return text
}
function prompt(value, label) {
  const question = copy(value, 80, label)
  check(
    !/password|credit.card|card.number|\bcvv\b|social security|passport|government id|bank account|medical history|密码|身份证/i.test(
      question,
    ),
    'Remove sensitive questions. Collect only the information needed for this waitlist.',
  )
  return question
}
function schemaOf(spec) {
  check(
    record(spec) && Object.keys(spec).every((k) => ['title', 'intro', 'consent', 'fields'].includes(k)),
    'Use title, intro, consent and fields only. Start with an example.',
  )
  const title = copy(spec.title, 80, 'title')
  const consent = prompt(spec.consent, 'notification permission')
  const fields = spec.fields === undefined ? [] : spec.fields
  check(Array.isArray(fields) && fields.length <= 18, 'Include at most 18 extra fields.')
  const properties = Object.create(null)
  properties.email = { type: 'string', format: 'email', title: 'Email address' }
  const required = ['email']
  const labels = new Set(['email address', consent.toLowerCase()])
  for (const [i, field] of fields.entries()) {
    const place = 'field ' + (i + 1)
    check(
      record(field) &&
        Object.keys(field).every((k) => ['key', 'label', 'type', 'options', 'required'].includes(k)),
      'Check the keys for ' + place + '.',
    )
    const key = field.key
    check(
      typeof key === 'string' &&
        /^[a-z][a-z0-9_]{0,39}$/.test(key) &&
        !['consent', 'constructor', 'prototype'].includes(key) &&
        !Object.hasOwn(properties, key),
      'Choose a unique lowercase key for ' + place + '.',
    )
    check(['text', 'date', 'choice'].includes(field.type), 'Choose text, date or choice for ' + place + '.')
    check(
      field.required === undefined || typeof field.required === 'boolean',
      'Use a boolean required flag for ' + place + '.',
    )
    const label = prompt(field.label, place)
    check(!labels.has(label.toLowerCase()), 'Repeated label in ' + place + '.')
    labels.add(label.toLowerCase())
    const p = { type: 'string', title: label }
    if (field.type === 'choice') {
      check(
        Array.isArray(field.options) && field.options.length >= 2 && field.options.length <= 20,
        'Provide 2–20 options in ' + place + '.',
      )
      p.enum = field.options.map((o) => copy(o, 60, 'option'))
      check(
        new Set(p.enum.map((o) => o.toLowerCase())).size === p.enum.length,
        'Remove repeated choices in ' + place + '.',
      )
    } else {
      check(!Object.hasOwn(field, 'options'), 'Only choice fields can have options.')
      if (field.type === 'date') p.format = 'date'
    }
    if (field.required) required.push(key)
    properties[key] = p
  }
  properties.consent = { type: 'boolean', const: true, title: consent }
  required.push('consent')
  const schema = { title, type: 'object', properties, required }
  check(Buffer.byteLength(json(schema)) <= 52000, 'Shorten the form to fit the 52 KB importer limit.')
  return schema
}
function control(p, required) {
  const label = html(p.title) + (required ? '&nbsp;<span aria-hidden="true">*</span>' : '')
  if (p.type === 'boolean')
    return '<label class="consent"><input type="checkbox" required> <b>' + label + '</b></label>'
  const must = required ? ' required' : ''
  const input = p.enum
    ? '<select' +
      must +
      '><option value="">Choose one</option>' +
      p.enum.map((option) => '<option>' + html(option) + '</option>').join('') +
      '</select>'
    : '<input autocomplete="off" type="' + (p.format || 'text') + '"' + must + '>'
  return '<label>' + label + input + '</label>'
}
// The form never submits. No named controls, persistence, cookies or requests.
const script = `const form=document.querySelector('form')
const status=document.getElementById('result')
form.addEventListener('submit',e=>e.preventDefault())
form.addEventListener('input',()=>{status.textContent=''})
form.addEventListener('reset',()=>{status.textContent=''})
document.getElementById('check').addEventListener('click',()=>{
  status.textContent=form.reportValidity()?'Looks good. Nothing was sent or saved.':'Check the highlighted fields.'
})`
const hash = createHash('sha256').update(script).digest('base64')
build((text) => {
  const spec = parse(text)
  const schema = schemaOf(spec)
  const title = html(schema.title)
  const intro = spec.intro === undefined ? '' : '<p>' + html(copy(spec.intro, 240, 'intro')) + '</p>'
  const list = Object.entries(schema.properties)
    .map(([key, p]) => control(p, schema.required.includes(key)))
    .join('\n')
  const page = `<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="robots" content="noindex,nofollow">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-${hash}'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>${title} · Preview</title>
<style>
*{box-sizing:border-box}body{background:#f3f6f4;color:#142c24;font:16px/1.5 system-ui;padding:5vh 4vw;margin:0}
main{max-width:35rem;margin:auto;border:1px solid #dae4dd;background:#fff;border-radius:1.25rem;padding:clamp(1.2rem,5vw,2.5rem);overflow-wrap:anywhere}
h1{font-size:clamp(1.8rem,5vw,2.7rem);line-height:1.12;letter-spacing:-.045em;margin:.8rem 0}
p,small{color:#53675c}small{font-size:.87rem}label{display:block;margin:1.2rem 0;font-weight:600}span{color:#9f392d}
input,select,button{font:inherit;border-radius:.65rem}input,select{color:inherit;background:white;border:1px solid #acbdb3;width:100%;padding:.75rem;margin-top:.35rem;font-weight:400}
.consent{display:flex;gap:.6rem;align-items:flex-start}.consent b{font-weight:450}.consent input{width:1.2rem;height:1.2rem;flex:none;accent-color:#006a4b;margin:.15rem 0 0}
button{cursor:pointer;background:#006a4b;color:white;padding:.75rem 1rem;border:none;font-weight:600}button[type=reset]{color:#275144;background:transparent}
:focus-visible{outline:3px solid #008861;outline-offset:3px}#result{color:#006a4b;margin:1rem 0 0}
</style></head><body><main><small>Local preview · Use sample data only</small>
<h1>${title}</h1>${intro}
<small>* Required. This preview sends and saves nothing.</small>
<form autocomplete="off" method="dialog">
${list}
<button type="button" id="check">Check my answers</button>
<button type="reset">Clear</button>
<p id="result" role="status"></p>
<noscript>Enable JavaScript for local validation.</noscript>
</form></main><script>${script}</script></body></html>
`
  return { 'waitlist.html': page, 'waitlist.schema.json': json(schema) }
})
