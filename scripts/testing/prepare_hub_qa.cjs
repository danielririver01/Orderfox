/* App de QA aislada que importa los componentes reales y sustituye solo Clerk. */
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../..');
const target = path.join(root, 'mobile/.pytest_cache/hub-qa');
fs.mkdirSync(target, { recursive: true });
fs.writeFileSync(path.join(target, 'package.json'), JSON.stringify({ name: 'velzia-hub-synthetic-qa', private: true, main: 'index.tsx' }, null, 2));
fs.writeFileSync(path.join(target, 'app.json'), JSON.stringify({ expo: { name: 'Hub QA sintético', slug: 'velzia-hub-qa', version: '1.0.0', web: { bundler: 'metro' } } }, null, 2));
fs.writeFileSync(path.join(target, 'index.tsx'), [
  "import { registerRootComponent } from 'expo';",
  "import Home from '../../apps/comercios/app/index';",
  "import { MerchantSessionProvider } from '../../apps/comercios/components/merchant-session';",
  'function App() { return <MerchantSessionProvider><Home /></MerchantSessionProvider>; }',
  'registerRootComponent(App);', '',
].join('\n'));
fs.writeFileSync(path.join(target, 'metro.config.js'), [
  "const path = require('node:path');",
  "const { getDefaultConfig } = require('expo/metro-config');",
  'const config = getDefaultConfig(__dirname);',
  "const workspace = path.resolve(__dirname, '../..');",
  "const fixture = path.resolve(workspace, '../tests/browser/hub_clerk_fixture.tsx');",
  'config.watchFolders = [workspace, path.dirname(fixture)];',
  "config.resolver.nodeModulesPaths = [path.join(workspace, 'node_modules')];",
  'const previous = config.resolver.resolveRequest;',
  'config.resolver.resolveRequest = (context, name, platform) => {',
  "  if (name === '@clerk/expo' || name === '@clerk/expo/token-cache') return { type: 'sourceFile', filePath: fixture };",
  '  return previous ? previous(context, name, platform) : context.resolveRequest(context, name, platform);',
  '};',
  'module.exports = config;', '',
].join('\n'));
console.log('QA aislado listo: mobile/.pytest_cache/hub-qa; no se modificó la configuración de ninguna app.');
