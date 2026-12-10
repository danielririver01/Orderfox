/* Lee el email real de la cuenta de prueba ya logueada (solo lectura). */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const shots = path.join(process.env.LOCALAPPDATA, 'Temp', 'opencode');

(async () => {
  const context = await chromium.launchPersistentContext(
    path.join(process.env.LOCALAPPDATA, 'Temp/opencode/mp-buyer-profile'),
    {
      headless: true,
      ...(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}),
      viewport: { width: 1280, height: 900 },
      locale: 'es-CO',
    },
  );
  try {
    const page = context.pages()[0] || await context.newPage();
    const found = new Set();
    page.on('response', async response => {
      const url = response.url();
      if (/users|account|profile|me\b/i.test(url) && response.status() === 200) {
        try {
          const text = await response.text();
          for (const match of text.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g)) found.add(match[0]);
        } catch { /* cuerpo no disponible */ }
      }
    });

    await page.goto('https://www.mercadopago.com.co/', { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(8000);
    const body = (await page.locator('body').innerText().catch(() => '')).slice(0, 1200);
    await page.screenshot({ path: path.join(shots, 'cuenta-inicio.png'), fullPage: true });

    const account = ['https://www.mercadopago.com.co/my-account', 'https://www.mercadopago.com.co/my-account/personal-data'];
    for (const url of account) {
      await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 90000 }).catch(() => {});
      await page.waitForTimeout(6000);
      const text = await page.locator('body').innerText().catch(() => '');
      for (const match of text.matchAll(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g)) found.add(match[0]);
      await page.screenshot({ path: path.join(shots, `cuenta-${account.indexOf(url) + 1}.png`), fullPage: true });
      console.log('URL', page.url());
      console.log('TEXT', text.slice(0, 800).replace(/\s+/g, ' '));
    }

    console.log('EMAILS', JSON.stringify([...found]));
  } finally {
    await context.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
