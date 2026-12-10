/* Lista los campos del checkout para automatizar sin adivinar selectores. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile'),
    {
      headless: false,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  const page = context.pages()[0] || await context.newPage();
  await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForTimeout(6000);
  const inputs = await page.locator('input').evaluateAll(elements => elements.map((element, index) => {
    const style = getComputedStyle(element);
    return {
      index,
      type: element.type,
      name: element.name,
      id: element.id,
      placeholder: element.placeholder,
      ariaLabel: element.getAttribute('aria-label'),
      inputMode: element.getAttribute('inputmode'),
      autocomplete: element.autocomplete,
      visible: style.display !== 'none' && style.visibility !== 'hidden' && element.offsetParent !== null,
      valueLength: element.value ? element.value.length : 0,
    };
  }));
  const buttons = await page.getByRole('button').evaluateAll(elements => elements.map(element => ({
    text: (element.innerText || '').trim().slice(0, 60),
    ariaLabel: element.getAttribute('aria-label'),
    visible: element.offsetParent !== null,
  })).filter(item => item.visible));
  console.log(JSON.stringify({ url: page.url(), inputs, buttons }, null, 2));
  await context.close();
})().catch(error => { console.error(error); process.exitCode = 1; });
