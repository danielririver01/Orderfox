const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '../..');
const captures = path.join(root, '.pytest_cache/operations-theme/capturas');
fs.mkdirSync(captures, { recursive: true });

function serve(folder, port) {
  const base = path.join(root, '.pytest_cache/operations-theme', folder);
  const mime = { '.html': 'text/html', '.js': 'application/javascript', '.ttf': 'font/ttf', '.jpg': 'image/jpeg', '.png': 'image/png' };
  return http.createServer((req, res) => {
    const file = path.resolve(base, '.' + decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
    if (!file.startsWith(base + path.sep) && file !== base) { res.writeHead(403).end(); return; }
    const target = file === base ? path.join(base, 'index.html') : file;
    const final = fs.existsSync(target) && fs.statSync(target).isFile() ? target : path.join(base, 'index.html');
    res.setHeader('Content-Type', mime[path.extname(final)] || 'application/octet-stream');
    fs.createReadStream(final).pipe(res);
  }).listen(port, '127.0.0.1');
}

(async () => {
  const servers = [serve('hub-web', 5191), serve('rider-web', 5192)];
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, headless: true });
  const errors = [];
  let groups = 0;
  try {
    for (const [name, port, heading] of [['hub', 5191, 'Tu negocio.'], ['rider', 5192, 'Tu próxima']]) {
      for (const width of [320, 390, 1440]) {
        const page = await browser.newPage({ viewport: { width, height: 844 } });
        page.on('pageerror', error => errors.push(error.message));
        await page.goto(`http://127.0.0.1:${port}`);
        await page.getByRole('heading').filter({ hasText: heading }).waitFor();
        await page.evaluate(() => document.fonts.ready);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        assert.equal(await page.getByText('Base móvil').count(), 0);
        if (name === 'hub') {
          assert(await page.getByRole('button', { name: 'Alta digital en preparación' }).isDisabled());
          assert(await page.evaluate(() => [...document.querySelectorAll('div')].some(el => getComputedStyle(el).backgroundImage.includes('tienda'))));
        } else {
          assert(await page.getByText('Aún no hay ofertas disponibles').isVisible());
          assert.equal(await page.getByRole('button', { name: 'Aceptar entrega' }).count(), 0);
        }
        await page.screenshot({ path: path.join(captures, `${name}-${width}.png`), fullPage: true });
        groups++;
        await page.close();
      }
    }
    assert.deepEqual(errors, []);
    // Control usa la cola de excepciones aprobada; sustituye el recorrido manual anterior.
    require("node:child_process").execFileSync(process.execPath, [path.join(__dirname, "control_exceptions.cjs")], { env: process.env, stdio: "inherit" });
    console.log(`${groups} grupos de capturas históricas Hub/Rider y nueva prueba Control aprobados.`);
  } finally {
    await browser.close();
    servers.forEach(server => server.close());
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
