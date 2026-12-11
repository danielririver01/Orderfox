const { defineConfig } = require('@playwright/test');
const path = require('node:path');
const apiPort = Number(process.env.MENU_TEST_API_PORT || 5109);
const menuPort = Number(process.env.MENU_TEST_PORT || 4319);
process.env.MENU_TEST_API = `http://127.0.0.1:${apiPort}`;
process.env.MENU_TEST_URL = `http://127.0.0.1:${menuPort}`;
module.exports = defineConfig({
  testDir: __dirname,
  testMatch: 'public-menu.spec.js',
  workers: 1,
  reporter: 'line',
  webServer: [
    {
      cwd: path.resolve(__dirname, '..'),
      command: `${process.env.MENU_TEST_PYTHON || '.venv/bin/python'} -m tests.public_menu_browser_server`,
      url: `${process.env.MENU_TEST_API}/api/public/menu/prueba`,
      reuseExistingServer: false,
      timeout: 30000,
    },
    {
      cwd: path.resolve(__dirname, '..'),
      command: `npm --prefix astro run dev -- --host 127.0.0.1 --port ${menuPort} --strictPort`,
      url: `${process.env.MENU_TEST_URL}/prueba/`,
      env: { PUBLIC_MENU_API_URL: `${process.env.MENU_TEST_API}/api/public`, ASTRO_TELEMETRY_DISABLED: '1' },
      reuseExistingServer: false,
      timeout: 60000,
    },
  ],
});
