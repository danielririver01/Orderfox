const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const captures = path.join(__dirname, 'capturas'); fs.mkdirSync(captures, { recursive: true });
  const errors = [], requests = []; let checks = 0;
  try {
    for (const width of [320, 390, 768, 1100]) {
      const page = await browser.newPage({ viewport: { width, height: 1200 }, reducedMotion: 'reduce' });
      page.on('pageerror', error => errors.push(error.message));
      await page.route(/^https?:/, route => { requests.push(route.request().url()); return route.abort(); });
      await page.goto(pathToFileURL(path.join(__dirname, 'index.html')).href);
      await page.evaluate(() => document.fonts.ready);
      assert(await page.evaluate(() => document.fonts.check('700 16px Jakarta'))); checks++;
      const primary = page.locator('#primary-phone');
      for (const state of ['disconnected', 'loading', 'waiting', 'connected', 'reconnect_required', 'error']) {
        await page.locator('#preview-state').selectOption(state);
        assert.equal(await primary.getAttribute('data-state'), state); checks++;
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `Overflow ${width}/${state}`); checks++;
        const dimensions = await primary.locator('button').evaluateAll(buttons => buttons.map(button => button.getBoundingClientRect().height));
        assert(dimensions.every(height => height >= 44), `Touch targets ${width}/${state}: ${dimensions}`); checks++;
        if (state === 'loading') { assert(await primary.locator('[data-action="main"]').isDisabled()); checks++; }
        if (width === 390) await primary.screenshot({ path: path.join(captures, state + '.png') });
      }
      await page.locator('#preview-state').selectOption('disconnected');
      await primary.locator('[data-action="main"]').click();
      assert.equal(await primary.getAttribute('data-state'), 'waiting'); checks++;
      await primary.locator('[data-action="main"]').click();
      assert.equal(await primary.getAttribute('data-state'), 'connected'); checks++;
      await primary.locator('[data-action="secondary"]').click();
      assert(await page.locator('#disconnect-dialog').isVisible()); checks++;
      assert.match(await page.locator('#disconnect-dialog').textContent(), /se solicitará el cierre/); checks++;
      if (width === 390) await page.screenshot({ path: path.join(captures, 'confirmar-desconexion.png'), fullPage: false });
      await page.locator('#cancel-disconnect').click();
      assert.equal(await primary.getAttribute('data-state'), 'connected'); checks++;
      await primary.locator('[data-action="secondary"]').click();
      await page.locator('#confirm-disconnect').click();
      assert.equal(await primary.getAttribute('data-state'), 'disconnected'); checks++;
      assert(!(await page.locator('#disconnect-dialog').isVisible())); checks++;
      if (width === 1100) await page.screenshot({ path: path.join(captures, 'propuesta-m09.png'), fullPage: true });
      if (width === 320) await page.screenshot({ path: path.join(captures, 'responsive-320.png'), fullPage: true });
      await page.close();
    }
    assert.deepEqual(errors, []); assert.deepEqual(requests, []); checks += 2;
    console.log(JSON.stringify({ checks, page_errors: errors.length, external_requests: requests.length, screenshots: captures }));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
