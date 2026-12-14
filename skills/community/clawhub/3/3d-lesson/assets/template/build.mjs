import './validate.mjs'
import { build } from 'esbuild'
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs'
const read = (p) => readFileSync(p, 'utf8')
const result = await build({
  entryPoints: ['main.js'],
  bundle: true,
  minify: true,
  write: false,
  format: 'iife',
  target: 'es2020',
  charset: 'utf8',
})
const font = readFileSync(
  'node_modules/@fontsource-variable/manrope/files/manrope-latin-wght-normal.woff2',
).toString('base64')
const css =
  '@font-face{font-family:Manrope;font-weight:200 800;src:url(data:font/woff2;base64,' +
  font +
  ')}' +
  read('style.css')
const licenses = ['three', '@fontsource-variable/manrope']
  .map((p) => read('node_modules/' + p + '/LICENSE'))
  .join('\n')
const js = result.outputFiles[0].text.replace(/<\/script/gi, '<\\/script')
const html = read('index.html')
  .replace('<!--style-->', () => '<style>' + css + '</style>')
  .replace(
    '<!--app-->',
    () => '<script>' + js + '</script>\n<!--\n' + licenses + '\n-->',
  )
mkdirSync('dist', { recursive: true })
writeFileSync('dist/index.html', html)
console.log('Open dist/index.html')
