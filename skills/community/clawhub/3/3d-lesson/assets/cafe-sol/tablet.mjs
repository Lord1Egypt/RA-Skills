import { webkit } from 'playwright'
import { pathToFileURL } from 'node:url'
import assert from 'node:assert/strict'
import { writeFileSync } from 'node:fs'
const b = await webkit.launch()
try {
  const p = await b.newPage({
    viewport: { width: 1024, height: 768 },
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 2,
    offline: true,
    reducedMotion: 'reduce',
  })
  const errors = []
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (m) => {
    if (m.type() === 'error') console.error(m.text().slice(0, 175))
  })
  await p.goto(pathToFileURL('dist/index.html').href)
  await p.waitForTimeout(850)
  const three = await p.isVisible('canvas')
  console.log('WebKit', b.version(), 'WebGL', three)
  await p.selectOption('#chapters', '8')
  await p.locator('[data-test="3"]').tap()
  await p.locator('#timeline').evaluate((e) => {
    e.value = '548'
    e.dispatchEvent(new Event('input'))
  })
  if (three) {
    await p.selectOption('#mode', 'mac')
    await p.waitForTimeout(2700)
    const rect = await p.locator('canvas').boundingBox()
    await p.touchscreen.tap(
      rect.x + rect.width * 0.75,
      rect.y + rect.height * 0.46,
    )
    assert.match(
      await p.locator('#detail').innerText({ timeout: 4000 }),
      /Máquina 2/,
    )
    await p.selectOption('#mode', 'overview')
  }
  await p.locator('[data-tab="kpi"]').tap()
  await p.waitForTimeout(2600)
  assert.match(await p.innerText('#measures'), /34/)
  assert.equal(
    await p.evaluate(() => document.documentElement.scrollWidth),
    1024,
  )
  await p.screenshot({ path: 'screenshots/24-webkit.jpg', quality: 93 })
  await p.setViewportSize({ width: 768, height: 1024 })
  await p.locator('[data-tab="lesson"]').tap()
  await p.locator('#next').tap()
  await p.waitForTimeout(2000)
  assert.equal(
    await p.evaluate(() => document.documentElement.scrollWidth),
    768,
  )
  await p.screenshot({ path: 'screenshots/25-webkit-retrato.jpg', quality: 93 })
  assert.deepEqual(errors, [])
  const log = {
    webkit: b.version(),
    webgl: three,
    offline: true,
    toque: true,
    erros: errors,
  }
  writeFileSync('screenshots/webkit.json', JSON.stringify(log, null, 2))
  console.log(log)
} finally {
  await b.close()
}
