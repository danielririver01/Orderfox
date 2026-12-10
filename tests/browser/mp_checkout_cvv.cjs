/* Inspecciona el campo de CVV del checkout (puede ser un componente no nativo). */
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
  const info = await page.evaluate(() => {
    const frames = Array.from(document.querySelectorAll('iframe')).map(frame => ({
      src: frame.src, name: frame.name, id: frame.id,
      width: frame.offsetWidth, height: frame.offsetHeight,
    }));
    const found = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      if ((node.textContent || '').includes('Código de seguridad')) {
        const element = node.parentElement;
        found.push({
          text: (node.textContent || '').trim().slice(0, 100),
          tag: element?.tagName,
          html: element?.outerHTML.slice(0, 1200),
          parentHtml: element?.parentElement?.outerHTML.slice(0, 2000),
        });
      }
    }
    return { frames, found };
  });
  console.log(JSON.stringify(info, null, 2));
  await context.close();
})().catch(error => { console.error(error); process.exitCode = 1; });
