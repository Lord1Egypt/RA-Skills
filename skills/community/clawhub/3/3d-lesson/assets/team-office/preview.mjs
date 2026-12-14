import { chromium } from 'playwright'
import { mkdirSync, readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const browser = await chromium
  .launch({ args: ['--enable-unsafe-swiftshader'] })
  .catch(() =>
    chromium.launch({
      channel: 'chrome',
      args: ['--enable-unsafe-swiftshader'],
    }),
  )
const scenes = JSON.parse(readFileSync('story.json', 'utf8'))
mkdirSync('screenshots', { recursive: true })
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    reducedMotion: 'reduce',
    offline: true,
  })
  const errors = []
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('console', (m) => {
    if (m.type() === 'warning') console.log(m.text().slice(0, 120))
  })
  page.on('request', (req) => {
    if (/^https?:/.test(req.url())) errors.push(req.url())
  })
  page.setDefaultTimeout(6000)
  await page.goto(pathToFileURL('dist/index.html').href)
  const shot = async (name) => {
    await page.waitForTimeout(350)
    await page.screenshot({
      path: 'screenshots/' + name + '.png',
      fullPage: true,
    })
  }
  const seek = async (sec) =>
    page.locator('#timeline').evaluate((el, v) => {
      el.value = v
      el.dispatchEvent(new Event('input'))
    }, sec)
  const click = (id) => page.locator('#' + id).click()
  await seek(6)
  await shot('office')
  assert(await page.isVisible('canvas'))
  const visible = await page.locator('.role:visible').count()
  console.log('Visible labels', visible)
  assert.equal(visible, 8)
  await click('play')
  await page.waitForFunction(
    () => +document.querySelector('#timeline').value > 6.1,
  )
  await click('play')
  for (const [i, s] of scenes.entries()) {
    await page.selectOption('#scene', String(i))
    assert.equal(await page.textContent('#speech'), s.speech)
    await seek(s.seconds * 0.65)
    if (i === 5) await shot('defect')
    if (i === 6) await shot('walk')
    if (i === 7) await shot('meeting')
  }
  await click('follow')
  await page.waitForTimeout(950)
  await click('quiz')
  await page.locator('#content div button').first().click()
  assert.match(await page.innerText('dialog'), /Try again/)
  await page.locator('#content div button').nth(1).click()
  assert.match(await page.innerText('dialog'), /Correct/)
  await click('close')
  await shot('proposal')
  await click('home')
  await click('cast')
  assert.equal(await page.locator('#content button').count(), 8)
  await click('close')
  await page.selectOption('#scene', '0')
  await page.setViewportSize({ width: 390, height: 844 })
  await shot('mobile')
  assert(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  )
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type.startsWith('webgl') ? null : get.call(this, type, ...args)
    }
  })
  await page.reload()
  await page.waitForSelector('#reading')
  await click('next')
  assert.equal(await page.textContent('#speech'), scenes[1].speech)
  assert.deepEqual(errors, [])
  console.log(
    'Team office passed offline, mobile, quiz and reading mode checks.',
  )
} finally {
  await browser.close()
}
