// Optional browser check. Install playwright-core for development only.
const assert = require("node:assert/strict");
const { resolve } = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright-core");

async function check(browser, width) {
  const page = await browser.newPage({ viewport: { width, height: 820 }, offline: true });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", req => {
    if (!req.url().startsWith("file:")) errors.push(req.url());
  });
  page.setDefaultTimeout(4000);
  const find = selector => page.locator(selector);
  const click = selector => find(selector).click();
  const fits = async () => assert(await page.evaluate(() =>
    document.documentElement.scrollWidth <= window.innerWidth
  ), `Horizontal overflow at ${width}px`);

  await page.goto(pathToFileURL(resolve(__dirname, "../assets/interactive-lesson.html")).href);
  await fits();
  assert(await find("#paper").isHidden());
  assert(await find("#back").isDisabled());
  await click("#next");
  const slider = find("#width");
  await slider.press("Home");
  for (let w = 1; w <= 11; w++) {
    const h = 12 - w;
    const [x, y, dx, dy] = await find("#fence").evaluate(el =>
      ["x","y","width","height"].map(name => el[name].baseVal.value)
    );
    assert.equal((x - 92) % 28, 0);
    assert.equal((y - 40) % 28, 0);
    assert.deepEqual([dx, dy], [28*w, 28*h]);
    assert.equal(await find("#formula").innerText(), `${w} m × ${h} m = ${w*h} m²`);
    if (w < 11) await slider.press("ArrowRight");
  }
  await click("#next");
  assert(await find("#square").isVisible());
  assert.match(await find("#formula").innerText(), /25 m² lost/);
  for (let w = 11; w >= 1; w--) {
    const clear = await page.evaluate(() => {
      const bounds = id => document.getElementById(id).getBoundingClientRect();
      const frame = bounds("square");
      return bounds("widthLabel").bottom <= frame.top && bounds("lengthLabel").left >= frame.right;
    });
    assert(clear, `Reference square covers a label at w=${w}`);
    if (w > 1) await slider.press("ArrowLeft");
  }
  await slider.press("End");
  await fits();
  await click("#back");
  assert.equal(await slider.inputValue(), "11");
  await click("#reset");
  assert.equal(await slider.inputValue(), "4");
  assert(await find("#square").isHidden());
  assert(await find("#back").isDisabled());

  await click("#practiceTab");
  assert(await find("#prevItem").isDisabled());
  const active = "article:visible ";
  const input = find(active + "textarea");
  assert(await find(active + "details p").first().isHidden());
  await input.fill("My first try");
  await find(active + "input").check();
  const solution = find(active + "summary").last();
  await solution.press("Enter");
  assert(await find(active + "details p").last().isVisible());
  await find("#nextItem").press("Enter");
  assert(await find(active + "h2").evaluate(el => el === document.activeElement));
  await page.keyboard.press("Tab");
  assert(await input.evaluate(el => el === document.activeElement));
  assert.equal(await input.inputValue(), "");
  assert(!(await find(active + "input").isChecked()));
  assert.equal(await find(active + "details[open]").count(), 0);
  await input.fill("Another attempt");
  await find(active + "summary").first().click();
  await find("#nextItem").press("Enter");
  assert(await find("#nextItem").isDisabled());
  await page.keyboard.press("Tab");
  assert(await input.evaluate(el => el === document.activeElement));
  await find("#prevItem").press("Enter");
  assert.equal(await input.inputValue(), "Another attempt");
  await click("#items button:last-child");
  assert(await find(active + "h2").evaluate(el => el === document.activeElement));
  assert.equal(await input.inputValue(), "");
  await fits();
  await click("#exploreTab");
  await click("#practiceTab");
  await click("#items button:first-child");
  assert.equal(await input.inputValue(), "My first try");
  assert(await find(active + "input").isChecked());
  assert(await find(active + "details p").last().isVisible());
  await solution.click();
  assert.match(await find(active + "small").innerText(), /Solution seen/);
  await click("#nextItem");
  assert.equal(await input.inputValue(), "Another attempt");
  assert.match(await find(active + "small").innerText(), /Hint seen/);
  assert.deepEqual(errors, []);
  await page.close();
  console.log(`Passed offline at ${width}px`);
}

async function checkPaperVersion(browser) {
  const page = await browser.newPage({
    offline: true, javaScriptEnabled: false, viewport: { width: 320, height: 720 }
  });
  await page.goto(pathToFileURL(resolve(__dirname, "../assets/interactive-lesson.html")).href);
  assert.equal(await page.locator("button:visible, input:visible").count(), 0,
    "A static lesson should not present dead controls");
  const paper = page.locator("#paper");
  assert(await paper.isVisible());
  assert.match(await paper.innerText(), /24/);
  assert(await paper.locator("details p").isHidden());
  await paper.locator("summary").press("Enter");
  assert.match(await paper.locator("details p").innerText(), /36 m²/);
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
  await page.close();
  console.log("Passed without JavaScript at 320px");
}

(async () => {
  // Keep any browser logs outside the repository.
  process.chdir(require("node:os").tmpdir());
  const browser = await chromium.launch({ executablePath: process.env.LESSON_BROWSER });
  try {
    await checkPaperVersion(browser);
    for (const width of [320, 390, 768, 1280]) await check(browser, width);
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
