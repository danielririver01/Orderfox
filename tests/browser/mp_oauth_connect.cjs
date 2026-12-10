/* Conecta MP con Playwright: el usuario inicia sesión una vez; el resto es automático. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = process.env.MP_OAUTH_FILE
  || path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_connect_test.json');
const profile = process.env.MP_OAUTH_PROFILE
  || path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-oauth-profile');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const callbackPath = '/api/v1/marketplace/merchant/mp/callback';

(async () => {
  const context = await chromium.launchPersistentContext(profile, {
    headless: false,
    ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
    viewport: { width: 1280, height: 900 },
    locale: 'es-CO',
  });
  const page = context.pages()[0] || await context.newPage();
  page.setDefaultTimeout(20000);
  console.log('Navegador abierto. Si pide login, entra con la cuenta de prueba 2584907869.');
  await page.goto(data.browser_url, { waitUntil: 'domcontentloaded', timeout: 120000 });

  const deadline = Date.now() + 5 * 60 * 1000;
  let clicked = 0;
  while (Date.now() < deadline) {
    if (page.url().includes(callbackPath)) break;
    const hasPassword = (await page.locator('input[type="password"]').count()) > 0;
    if (!hasPassword) {
      const buttons = page.getByRole('button', { name: /autoriz|permit|aceptar/i });
      const count = await buttons.count();
      for (let index = 0; index < count; index++) {
        const button = buttons.nth(index);
        if (await button.isVisible().catch(() => false)) {
          await button.click().catch(() => {});
          clicked += 1;
          break;
        }
      }
    }
    await page.waitForTimeout(1500);
  }

  await page.waitForTimeout(1500);
  const body = await page.locator('body').innerText().catch(() => '');
  const result = { url: page.url(), body, clicked };
  fs.writeFileSync(file.replace(/\.json$/, '-result.json'), JSON.stringify(result, null, 2), 'utf8');
  console.log('Resultado:', body.slice(0, 600));
  await context.close();
})().catch(error => { console.error(error); process.exitCode = 1; });
