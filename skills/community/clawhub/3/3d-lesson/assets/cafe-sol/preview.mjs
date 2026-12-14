import { chromium } from 'playwright'
import assert from 'node:assert/strict'
import { mkdirSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
const args = ['--enable-unsafe-swiftshader']
const browser = await chromium
  .launch({ args })
  .catch(() => chromium.launch({ channel: 'chrome', args }))
const url = pathToFileURL('dist/index.html').href
const errors = [],
  shots = []
mkdirSync('screenshots', { recursive: true })
try {
  const p = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
    offline: true,
  })
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (m) => {
    if (m.type() === 'error' || m.text().includes('GL_INVALID'))
      errors.push(m.text().slice(0, 180))
  })
  p.on('request', (r) => {
    if (/^https?:/.test(r.url())) errors.push(r.url())
  })
  p.setDefaultTimeout(16000)
  await p.goto(url)
  const click = (selector) => p.locator(selector).first().click()
  const scene = (i) => p.selectOption('#chapters', String(i - 1))
  const seek = (t) =>
    p.locator('#timeline').evaluate((e, t) => {
      e.value = t
      e.dispatchEvent(new Event('input'))
    }, t)
  const view = (v) => p.selectOption('#mode', v)
  const shot = async (name, delay = 2200) => {
    await p.waitForTimeout(delay)
    await p.screenshot({ path: 'screenshots/' + name + '.jpg', quality: 93 })
    shots.push(name)
    console.log(name)
  }
  assert(await p.isVisible('canvas'))
  await shot('01-abertura', 550)
  await click('#play')
  await p.waitForFunction(
    () => +document.querySelector('#timeline').value > 0.25,
  )
  await click('#play')
  await seek(6)
  await shot('02-bruno', 500)
  await click('#tags')
  await p.waitForTimeout(480)
  assert((await p.locator('.badge').count()) >= 4)
  await click('#tags')
  await scene(2)
  await seek(4.5)
  await shot('03-entrada')
  await seek(20.8)
  await shot('04-caixa')
  const area = await p.locator('canvas').boundingBox()
  await p.mouse.click(area.x + area.width * 0.618, area.y + area.height * 0.481)
  assert.match(await p.innerText('#detail'), /Camila/)
  await click('[data-tab="lesson"]')
  await view('auto')
  await scene(3)
  await seek(17)
  await shot('05-extracao')
  await scene(4)
  await seek(8.7)
  await shot('06-retirada')
  await seek(24)
  await shot('07-salao')
  await scene(5)
  await seek(126)
  await shot('08-pico')
  await scene(6)
  await seek(7)
  await shot('09-espera')
  await scene(7)
  await seek(15.9)
  await click('#play')
  await p.waitForFunction(
    () =>
      document.querySelector('#timeline').value === '16' &&
      document.querySelector('#play').title === 'Reproduzir',
  )
  await click('[data-guess="1"]')
  assert.match(await p.innerText('#content'), /Hipótese registrada/)
  await shot('10-hipotese')
  await scene(8)
  await seek(12)
  await shot('11-investigacao')
  await seek(22)
  await p.waitForTimeout(420)
  assert.match(await p.innerText('#content'), /preparo é o gargalo/)
  await scene(9)
  await p.selectOption('[data-config="rate"]', '4')
  await seek(548)
  assert.match(await p.innerText('#stats'), /24/)
  await p.selectOption('[data-config="rate"]', '3')
  await seek(0)
  async function test(i, t) {
    await click('[data-test="' + i + '"]')
    await seek(t)
  }
  await test(1, 45)
  await shot('12-caixa-extra')
  await test(2, 60)
  await shot('13-entrega-extra')
  await test(0, 548)
  await shot('14-fila-original')
  await test(3, 4)
  await shot('15-montagem')
  await seek(50)
  await view('mac')
  await shot('16-duas-maquinas')
  const surface = await p.locator('canvas').boundingBox()
  await p.mouse.click(
    surface.x + surface.width * 0.75,
    surface.y + surface.height * 0.45,
  )
  await p.waitForTimeout(300)
  console.log(
    'Seleção por raio',
    await p.locator('#detail').innerText({ timeout: 2000 }),
  )

  assert.match(await p.innerText('#detail'), /Máquina 2/)
  await view('mac')
  await p.waitForTimeout(2700)
  await p.mouse.click(
    surface.x + surface.width * 0.294,
    surface.y + surface.height * 0.385,
  )
  assert.match(await p.innerText('#detail'), /Barista/)
  await click('[data-tab="inspect"]')
  await click('[data-station="mac1"]')
  assert.match(await p.innerText('#detail'), /Máquina 2/)
  await click('[data-person="Ana"]')
  assert.match(await p.innerText('#detail'), /Barista/)
  await click('#directory [data-person="Elisa"]')
  assert.match(await p.innerText('#detail'), /Expresso/)
  await click('#detail [data-follow]')
  assert.equal(await p.inputValue('#mode'), 'order')
  await shot('17-pedido')
  await click('[data-tab="kpi"]')
  await view('overview')
  await seek(548)
  await shot('18-fila-reduzida')
  assert.match(await p.innerText('#measures'), /34/)
  await click('#reset')
  assert.equal(await p.inputValue('#timeline'), '0')
  await click('#rotate')
  assert.equal(await p.inputValue('#mode'), 'free')
  await click('#plus')
  await click('#minus')
  await click('#collapse')
  await click('#open')
  await click('#hide')
  await click('#show')
  await scene(10)
  await seek(10)
  await shot('19-resultados')
  assert.match(await p.innerText('#content'), /fila inicial de 7 pedidos/)
  await click('[data-exam]')
  await click('[data-answer="0-0"]')
  assert.match(await p.innerText('#content'), /Revise a escolha/)
  for (let [i, k] of [1, 2, 0, 1, 2, 0].entries())
    await click('[data-answer="' + i + '-' + k + '"]')
  assert.match(await p.innerText('#content'), /6 de 6 acertos/)
  await p.locator('#content').evaluate((e) => (e.scrollTop = 0))
  await shot('20-questoes', 400)
  await p.setViewportSize({ width: 1024, height: 768 })
  await scene(6)
  await seek(9)
  await view('overview')
  await shot('21-tablet')
  await p.setViewportSize({ width: 390, height: 844 })
  await shot('22-celular')
  await scene(3)
  await seek(11)
  await shot('23-preparo-celular')
  assert.equal(
    await p.evaluate(() => document.documentElement.scrollWidth),
    390,
  )
  const fallback = await browser.newPage({
    offline: true,
    reducedMotion: 'reduce',
  })
  await fallback.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (k, ...args) {
      return k === 'webgl2' ? null : get.call(this, k, ...args)
    }
  })
  await fallback.goto(url)
  await fallback.waitForSelector('#reading article')
  assert.match(await fallback.innerText('#reading'), /Antes de abrir/)
  await fallback.selectOption('#chapters', '9')
  await fallback.locator('[data-exam]').click()
  assert.equal(await fallback.locator('[data-answer]').count(), 18)
  assert.deepEqual(errors, [])
  const log = {
    navegador: browser.version(),
    offline: true,
    capturas: shots,
    erros: errors,
    leituraSemWebGL: true,
    quiz: '6/6',
  }
  writeFileSync('screenshots/verificacao.json', JSON.stringify(log, null, 2))
  console.log('OK', log)
} finally {
  await browser.close()
}
