/* Inspecciona el checkout de MP: vuelca botones/links/inputs disponibles antes de tocar nada. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const file = path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp_checkout_test.json');
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const shots = path.join(process.env.LOCALAPPDATA, 'Temp/opencode');

const snapshot = async (page, label) => {
  const buttons = await page.locator('button').evaluateAll(list => list.map((el, i) => ({
    i,
    text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80),
    labelledby: el.getAttribute('aria-labelledby'),
    id: el.id,
    visible: el.offsetParent !== null,
  })).filter(item => item.text || item.labelledby));
  const links = await page.getByRole('link').evaluateAll(list => list.map(el => ({
    text: (el.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 60),
    href: (el.getAttribute('href') || '').slice(0, 120),
    visible: el.offsetParent !== null,
  })).filter(item => item.text));
  const inputs = await page.locator('input').evaluateAll(list => list.map((el, i) => ({
    i, type: el.type, id: el.id, name: el.name,
    placeholder: el.placeholder, aria: el.getAttribute('aria-label'),
    visible: el.offsetParent !== null,
  })));
  const frames = page.frames().map(f => ({ name: f.name(), url: f.url().slice(0, 120) }));
  await page.screenshot({ path: path.join(shots, `explore-${label}.png`), fullPage: true }).catch(() => {});
  console.log(JSON.stringify({ label, url: page.url(), buttons, links, inputs, frames }, null, 2));
};

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile-4'),
    {
      headless: false,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  try {
    const page = context.pages()[0] || await context.newPage();
    page.setDefaultTimeout(45000);
    await page.goto(data.checkout_url, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(9000);
    await snapshot(page, 'opciones');

    const login = page.getByText('Ingresar con mi cuenta', { exact: false }).first();
    const count = await login.count();
    console.log('LOGIN_COUNT', count);
    if (count) {
      await login.click({ force: true, timeout: 30000 }).catch(error => console.log('LOGIN_CLICK_ERROR ' + String(error).slice(0, 200)));
      await page.waitForTimeout(10000);
      await snapshot(page, 'login');
    }
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
