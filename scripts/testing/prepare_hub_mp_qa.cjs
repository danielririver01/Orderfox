/* QA aislada de M09: importa el componente real y simula API y navegador.
 * No toca la configuración de ninguna app de producto ni guarda credenciales. */
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const target = path.join(root, 'mobile/.pytest_cache/hub-mp-qa');
fs.mkdirSync(target, { recursive: true });
fs.writeFileSync(path.join(target, 'package.json'), JSON.stringify({
  name: 'velzia-hub-mp-synthetic-qa', private: true, main: 'index.tsx',
}, null, 2));
fs.writeFileSync(path.join(target, 'app.json'), JSON.stringify({
  expo: { name: 'Hub MP QA sintético', slug: 'velzia-hub-mp-qa', version: '1.0.0', web: { bundler: 'metro' } },
}, null, 2));
fs.writeFileSync(path.join(target, 'index.tsx'), [
  "import { registerRootComponent } from 'expo';",
  "import { ApiError } from '@velzia/api-client';",
  "import { OperationsShell } from '@velzia/ui/src/operations-shell';",
  "import { HubMPConnection } from '../../apps/comercios/components/hub-mp';",
  '',
  '// El escenario se elige por query string: ?s=connected, ?s=slow, ?s=error…',
  "const query = typeof window === 'undefined' ? '' : window.location.search;",
  "const scenario = new URLSearchParams(query).get('s') || 'disconnected';",
  '',
  'const CONNECTED = { status: \'connected\', connected: true, ready_for_sandbox_payments: true,',
  "  environment: 'sandbox', expires_at: '2026-12-10T12:00:00Z' };",
  'const UNREADY = { ...CONNECTED, ready_for_sandbox_payments: false };',
  'const DISCONNECTED = { status: \'disconnected\', connected: false, ready_for_sandbox_payments: false,',
  "  environment: 'sandbox', expires_at: null };",
  'const RECONNECT = { status: \'reconnect_required\', connected: true, ready_for_sandbox_payments: false,',
  "  environment: 'sandbox', expires_at: '2026-12-10T12:00:00Z' };",
  '',
  'const wait = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));',
  'const ticket = \'a\'.repeat(43);',
  "const AUTHORIZATION = { browser_url: 'http://127.0.0.1:5100/api/v1/marketplace/merchant/mp/browser?ticket=' + ticket,",
  "  expires_at: '2026-12-10T12:00:00Z' };",
  '',
  'const api = {',
  '  status: async () => {',
  "    if (scenario === 'slow') { await wait(2500); return DISCONNECTED; }",
  "    if (scenario === 'error') throw new ApiError('Fallo sintético', 502, 'MP_RESPONSE_INVALID');",
  "    if (scenario === 'connected') return CONNECTED;",
  "    if (scenario === 'connected_unready') return UNREADY;",
  "    if (scenario === 'reconnect') return RECONNECT;",
  '    return DISCONNECTED;',
  '  },',
  '  authorize: async () => AUTHORIZATION,',
  '  refresh: async () => (scenario === \'connected\' ? CONNECTED : DISCONNECTED),',
  '  disconnect: async () => DISCONNECTED,',
  '};',
  '',
  'function App() {',
  '  return <OperationsShell product="hub">',
  '    <HubMPConnection onBack={() => {}} api={api as never} openBrowser={async () => true} />',
  '  </OperationsShell>;',
  '}',
  '',
  'registerRootComponent(App);', '',
].join('\n'));
fs.writeFileSync(path.join(target, 'metro.config.js'), [
  "const path = require('node:path');",
  "const { getDefaultConfig } = require('expo/metro-config');",
  'const config = getDefaultConfig(__dirname);',
  "const workspace = path.resolve(__dirname, '../..');",
  'config.watchFolders = [workspace];',
  "config.resolver.nodeModulesPaths = [path.join(workspace, 'node_modules')];",
  'module.exports = config;', '',
].join('\n'));
console.log('QA M09 lista: mobile/.pytest_cache/hub-mp-qa; sin tocar configuraciones de producto.');
