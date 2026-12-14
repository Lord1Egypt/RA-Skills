import { chromium } from 'playwright'
import { readFileSync, mkdirSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
const data = JSON.parse(readFileSync('lesson.json', 'utf8')),
  url = pathToFileURL('dist/index.html').href
const browser = await chromium
  .launch({ args: ['--enable-unsafe-swiftshader'] })
  .catch(() =>
    chromium.launch({
      channel: 'chrome',
      args: ['--enable-unsafe-swiftshader'],
    }),
  )
const errors = []
mkdirSync('screenshots', { recursive: true })
try {
  const page = await browser.newPage({ offline: true, reducedMotion: 'reduce' })
  page.setDefaultTimeout(4500)
  page.on('pageerror', (e) => errors.push(e.message))
  page.on('request', (req) => {
    if (/^https?:/.test(req.url())) errors.push(req.url())
  })
  const click = (sel) => page.locator(sel).click()
  const shot = async (name) => {
    await page.waitForTimeout(180)
    await page.screenshot({ path: 'screenshots/' + name + '.png', fullPage: true })
  }
  const seek = async (value) =>
    page.locator('input').evaluate((el, v) => {
      el.value = v
      el.dispatchEvent(new Event('input'))
    }, value)
  await page.goto(url)
  await page.waitForSelector('canvas')
  assert(
    await page.locator('canvas').evaluate((el) => !!el.getContext('webgl2')),
  )
  for (const [width, height] of [
    [390, 844],
    [1280, 720],
    [1440, 900],
  ]) {
    await page.setViewportSize({ width, height })
    await shot('start-' + width)
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      'Horizontal overflow at ' + width,
    )
  }
  await click('#play')
  await page.waitForFunction(
    () => Number(document.querySelector('input').value) > 0,
  )
  await click('#play')
  await click('#wide')
  assert(!(await page.isVisible('aside')))
  await click('#wide')
  await seek(0)
  const tag = page.locator('.tag').first()
  const previous = await tag.boundingBox()
  const rect = await page.locator('canvas').boundingBox()
  const x = rect.x + rect.width * 0.45,
    y = rect.y + rect.height * 0.65
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x - 75, y, { steps: 5 })
  await page.mouse.up()
  await page.waitForFunction(
    (left) =>
      Math.abs(
        document.querySelector('.tag').getBoundingClientRect().x - left,
      ) > 2,
    previous.x,
  )
  await click('#focus')
  await seek(460)
  await shot('focus')
  await click('#reset')
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('ArrowLeft')
  assert.equal(
    await page.textContent('#heading'),
    data.lessons[0].steps[0].title,
  )
  await click('.tag.active')
  await click('#close')
  for (const [i, l] of data.lessons.entries()) {
    for (const [j, s] of l.steps.entries()) {
      assert.equal(await page.textContent('#heading'), s.title)
      await seek(450)
      if (i === 0 && j === 0) await shot('motion')
      if (s.variant) {
        await click('#experiment button:last-child')
        assert.equal(
          await page.textContent('#event'),
          s.variant.event ?? s.event,
        )
        await seek(900)
        await shot('variant-' + i + '-' + j)
        await click('#experiment button:first-child')
        assert.equal(await page.textContent('#event'), s.event)
      }
      await click('#detail')
      await click('#close')
      if (j < 2) await click('#next')
    }
    await click('#quiz')
    const wrong = (l.quiz.answer + 1) % l.quiz.options.length
    await click('#content div button:nth-child(' + (wrong + 1) + ')')
    assert((await page.innerText('dialog')).includes('Try again'))
    await click('#content > button:first-of-type')
    assert.equal(
      await page.textContent('#heading'),
      l.steps[l.quiz.review].title,
    )
    await click('#tabs button:last-child')
    await click('#quiz')
    await click('#content div button:nth-child(' + (l.quiz.answer + 1) + ')')
    assert((await page.innerText('dialog')).includes(l.quiz.why))
    await click('#close')
    if (i + 1 < data.lessons.length) await click('#next')
  }
  await page.addInitScript(() => {
    const old = HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext = function (type, ...args) {
      return type.startsWith('webgl') ? null : old.call(this, type, ...args)
    }
  })
  await page.reload()
  await page.waitForSelector('#reading')
  await click('#next')
  assert.equal(
    await page.textContent('#heading'),
    data.lessons[0].steps[1].title,
  )
  assert.deepEqual(errors, [])
  console.log(
    'Navigation, variants, quiz and offline reading passed. See screenshots/.',
  )
} finally {
  await browser.close()
}
