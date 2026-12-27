// A copy travels with each skill. No packages, telemetry or network access.
import {
  constants,
  closeSync,
  fstatSync,
  lstatSync,
  mkdirSync,
  openSync,
  readSync,
  writeFileSync,
} from 'node:fs'
import { join } from 'node:path'

export function check(condition, message) {
  if (!condition) throw new Error(message)
}
export const record = (value) => !!value && typeof value === 'object' && !Array.isArray(value)
export const html = (text) =>
  text.replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
export const json = (value) => JSON.stringify(value, null, 2) + '\n'

function read(path) {
  check(!/^(?:[a-z][a-z\d+.-]*:\/\/|[\\/]{2})/i.test(path), 'Choose a local input file.')
  check(lstatSync(path).isFile(), 'Choose a regular file without a symbolic link.')
  const fd = openSync(path, constants.O_RDONLY | (constants.O_NOFOLLOW ?? 0))
  try {
    const { size } = fstatSync(fd)
    check(size > 0 && size <= 262144, 'Input must be between 1 byte and 256 KiB.')
    const buffer = Buffer.alloc(size)
    check(readSync(fd, buffer) === size, 'Input changed while reading. Retry with a stable copy.')
    let text
    try {
      text = new TextDecoder('utf-8', { fatal: true }).decode(buffer).replace(/\r\n?/g, '\n')
    } catch {
      throw new Error('Use a UTF-8 text file.')
    }
    check(!/[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(text), 'Remove binary content.')
    return text
  } finally {
    closeSync(fd)
  }
}

export function parse(text) {
  try {
    return JSON.parse(text)
  } catch {
    throw new Error('Invalid JSON. Check the example and quoting.')
  }
}

export function publicText(value, limit, label) {
  check(
    typeof value === 'string' &&
      value.trim() &&
      value.length <= limit &&
      !/[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069]/.test(value),
    'Check ' + label + ' (plain text, 1–' + limit + ' characters).',
  )
  check(
    !/-----BEGIN [^\n]*PRIVATE KEY-----|\b(?:sk-[\w-]{16,}|gh[pousr]_[a-z0-9]{20,}|bearer\s+[\w.-]{8,})|(?:api[_ -]?key|password|access[_ -]?token|secret)\s*[:=]\s*\S+/i.test(
      value,
    ),
    'Possible credential. Remove private content before building.',
  )
  return value.trim()
}

export function build(convert) {
  try {
    const [input, out, extra] = process.argv.slice(2)
    check(
      input && out && !extra && !/^(?:[a-z][a-z\d+.-]*:\/\/|[\\/]{2})/i.test(out),
      'Use node scripts/build.mjs INPUT NEW_DIRECTORY with local paths.',
    )
    const files = convert(read(input), input)
    // Validate first. mkdir without recursion refuses existing directories and links.
    mkdirSync(out, { mode: 0o700 })
    for (const [name, content] of Object.entries(files)) {
      writeFileSync(join(out, name), content, { flag: 'wx', mode: 0o600 })
    }
    console.log('Created ' + Object.keys(files).join(', ') + '. Review locally before sharing.')
  } catch (error) {
    // System and parsing errors can include the original path or data.
    const message =
      error.code === 'EEXIST'
        ? 'Output already exists. Choose a new directory.'
        : error.code || error.constructor !== Error
          ? 'Cannot access local files. Check paths and permissions.'
          : error.message
    console.error(message)
    process.exitCode = 1
  }
}
