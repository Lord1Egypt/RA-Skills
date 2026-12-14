import { cpSync, mkdirSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
const [output, mode] = process.argv.slice(2)
const examples = new Map([
  [undefined, 'template'],
  ['--team-office', 'team-office'],
  ['--cafe-sol', 'cafe-sol'],
])
if (!output || process.argv.length > 4 || !examples.has(mode)) {
  throw Error('Usage: node create.mjs NEW_DIRECTORY [--team-office | --cafe-sol]')
}
const dir = resolve(output)
const assets = fileURLToPath(new URL('../assets/', import.meta.url))
const options = { recursive: true, force: false, errorOnExist: true }
mkdirSync(dir)
cpSync(join(assets, examples.get(mode)), dir, options)
if (mode) {
  for (const file of ['package.json', 'package-lock.json', 'build.mjs']) {
    cpSync(join(assets, 'template', file), join(dir, file), options)
  }
}
console.log('Project created in', dir)
