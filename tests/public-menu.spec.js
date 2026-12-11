// Pruebas de navegador contra un menú y una API de prueba locales con datos ficticios.
// Requiere MENU_TEST_URL y MENU_TEST_API con host loopback; nunca usa producción.
const { test, expect } = require('@playwright/test');

const menuURL = process.env.MENU_TEST_URL;
const apiURL = process.env.MENU_TEST_API;
function localURL(value) {
  try { return ['127.0.0.1', 'localhost', '[::1]'].includes(new URL(value).hostname); }
  catch { return false; }
}
const configured = localURL(menuURL) && localURL(apiURL);
test.skip(!configured, 'Configura MENU_TEST_URL y MENU_TEST_API con servicios de prueba locales.');
test.use({
  viewport: { width: 390, height: 844 },
  bypassCSP: true,
  launchOptions: {
    ...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH
      ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH } : {}),
    args: ['--no-sandbox', '--disable-dev-shm-usage'],
  },
});

test.beforeEach(async ({ page }) => {
  await page.route('**/*', async route => {
    const req = route.request(), url = new URL(req.url());
    // Interceptar la URL de producción ANTES de cualquier acceso a red.
    if (url.hostname === 'velzia.shop' && url.pathname.startsWith('/menu/api/')) {
      if (req.method() === 'OPTIONS') return route.fulfill({ status: 204, headers: {
        'access-control-allow-origin': '*', 'access-control-allow-methods': 'GET,POST,OPTIONS',
        'access-control-allow-headers': 'content-type',
      }});
      const response = await route.fetch({ url: apiURL + url.pathname + url.search });
      return route.fulfill({ response, headers: { ...response.headers(), 'access-control-allow-origin': '*' } });
    }
    if (!localURL(req.url())) return route.abort();
    return route.continue();
  });
  await page.goto(menuURL + '/prueba/');
  // Solo suprimir la barra de desarrollo, que no forma parte del producto.
  await page.addStyleTag({ content: 'astro-dev-toolbar{display:none!important}' });
});

test('busca sin distinguir tildes ni mayúsculas', async ({ page }) => {
  for (const text of ['cafe', 'CAFÉ', 'Cafe', 'cAfÉ']) {
    await page.getByRole('textbox', { name: 'Buscar en el menú' }).fill(text);
    await expect(page.locator('article:visible h3')).toHaveText(['Café clásico']);
  }
});

test('paneles cerrados no reciben foco y Escape devuelve el foco', async ({ page }) => {
  for (let i = 0; i < 25; i++) {
    await page.keyboard.press('Tab');
    expect(await page.evaluate(() => !!document.activeElement.closest('[inert]'))).toBe(false);
  }
  const trigger = page.getByRole('button', { name: 'Agregar Café clásico al pedido' });
  await trigger.focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('#close-detail')).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(trigger).toBeFocused();
  await expect(page.locator('#product-detail')).toHaveAttribute('inert', '');
});

test('carrito, checkout y API local conservan cantidades y variantes', async ({ page }) => {
  for (const [modifier, quantity] of [['Leche', 2], ['Chocolate', 3]]) {
    await page.getByRole('button', { name: 'Agregar Café clásico al pedido' }).click();
    await page.getByLabel(modifier, { exact: false }).check();
    for (let i = 1; i < quantity; i++) await page.getByRole('button', { name: 'Aumentar cantidad' }).click();
    await page.getByRole('button', { name: 'Agregar al pedido', exact: true }).click();
    await expect(page.locator('#product-detail')).toHaveAttribute('inert', '');
  }
  await page.locator('#cart-toggle-btn').click();
  await expect(page.locator('#cart-total')).toHaveText('$33.000');
  await expect(page.locator('#cart-items')).toContainText('Leche');
  await expect(page.locator('#cart-items')).toContainText('Chocolate');
  await page.getByRole('button', { name: 'Hacer el pedido' }).click();
  await page.locator('#checkout-modal').getByLabel('Tu nombre', { exact: true }).fill('Prueba');
  await page.locator('#checkout-modal').getByLabel('WhatsApp / Teléfono', { exact: true }).fill('3000000000');
  // RN-02 exige que transcurran al menos tres segundos desde init-checkout.
  await page.waitForTimeout(3500);
  const responsePromise = page.waitForResponse(r => r.url().includes('/menu/api/order') && r.request().method() === 'POST');
  await page.locator('#checkout-submit').click();
  const response = await responsePromise;
  expect(response.status()).toBe(200);
  const result = await response.json();
  expect(result.total).toBe(33000);
  expect(result.items.map(i => [i.qty, i.extras])).toEqual([[2, ['Leche']], [3, ['Chocolate']]]);
  await expect(page.getByText('Pedido confirmado')).toBeVisible();
});

test('estado abierto y cerrado visible en móvil, tablet y escritorio', async ({ page }) => {
  for (const width of [390, 768, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto(menuURL + '/cerrado/');
    await expect(page.getByText('Cerrado', { exact: true })).toBeVisible();
    await page.goto(menuURL + '/prueba/');
    await expect(page.getByText('Abierto', { exact: true })).toBeVisible();
  }
});
