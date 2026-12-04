/* Regresión: los adjuntos nativos deben viajar como Blob, no como objetos URI. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const Module = require('node:module');
const ts = require('../../mobile/node_modules/typescript');
const root = path.resolve(__dirname, '../../mobile/apps/comercios/lib');
const bytes = Buffer.from('synthetic-image-content');
let mimeType = 'image/png', canceled = false;
const deleted = [];
const written = [];
let sharingAvailable = true, sharingFails = false;
class NativeFile extends File {
  constructor(...parts) {
    const uri = parts.map(part => typeof part === 'string' ? part : part.uri).join('/');
    super([bytes], path.posix.basename(uri), { type: mimeType }); this.uri = uri;
  }
  get exists() { return true; }
  write(value) { written.push({ uri: this.uri, bytes: Buffer.from(value) }); }
  delete() { deleted.push(this.uri); }
}
function load(name, dependencies, filename = path.join(root, name + '.ts')) {
  const output = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = new Module(filename, moduleParent);
  module.filename = filename;
  module.require = name => {
    assert(Object.hasOwn(dependencies, name), `Dependencia inesperada: ${name}`);
    return dependencies[name];
  };
  module._compile(output, filename);
  return module.exports;
}
const moduleParent = module;
const kinds = ['identity', 'selfie'];
const documents = load('hub-documents', {
  'react-native': { Platform: { OS: 'android', Version: 36 } },
  './hub-api': { documentKinds: kinds },
});
const files = load('hub-files', {
  'expo-document-picker': { getDocumentAsync: async options => {
    assert.equal(options.copyToCacheDirectory, false);
    return canceled ? { canceled: true } : {
      canceled: false, assets: [{ uri: 'content://test.documents/synthetic.png', name: 'synthetic.png', size: bytes.length, mimeType }],
    };
  } },
  'react-native': { Platform: { OS: 'android' } },
  'expo-file-system': { File: NativeFile, Paths: { cache: { uri: 'file:///cache/' } } },
  'expo-sharing': {
    isAvailableAsync: async () => sharingAvailable,
    shareAsync: async (uri, options) => {
      assert.match(uri, /velzia-constancia-1-\d+\.pdf$/);
      assert.equal(options.mimeType, 'application/pdf');
      if (sharingFails) throw new Error('synthetic share failure');
    },
  },
  './hub-api': { receiptBytes: async () => new Uint8Array(Buffer.from('%PDF-synthetic-receipt')) },
  './hub-documents': documents,
});
(async () => {
  const identity = await files.pickDocument('identity');
  const selfie = await files.pickDocument('selfie');
  const body = documents.dossierForm(' Persona QA ', ' QA-123 ', { identity, selfie });
  assert.equal(body.get('legal_name'), 'Persona QA');
  assert.equal(body.get('document_id'), 'QA-123');
  assert.equal(body.get('device'), 'Velzia Hub / android 36');
  assert.deepEqual([...body.keys()].sort(), ['device', 'document_id', 'identity', 'legal_name', 'selfie']);
  for (const kind of kinds) {
    const attachment = body.get(kind);
    assert(attachment instanceof Blob);
    assert.equal(attachment.name, 'synthetic.png');
    assert.equal(attachment.type, 'image/png');
    assert.deepEqual(Buffer.from(await attachment.arrayBuffer()), bytes);
  }
  const request = new Request('http://example.test/unused', { method: 'POST', body });
  const multipart = Buffer.from(await request.arrayBuffer());
  assert(multipart.includes(bytes));
  assert(multipart.toString().includes('filename="synthetic.png"'));
  // Usa el convertidor instalado de Expo: File implementa Blob sin heredarlo.
  const expoRoot = path.resolve(__dirname, '../../mobile/node_modules/expo/src/winter');
  const patch = load('FormData', {}, path.join(expoRoot, 'FormData.ts'));
  const converter = load('convertFormData', {
    '../../utils/blobUtils': { blobToArrayBufferAsync: value => value.arrayBuffer() },
  }, path.join(expoRoot, 'fetch/convertFormData.ts'));
  class ReactNativeFormData { constructor() { this._parts = []; } }
  const previous = globalThis.FormData;
  try {
    globalThis.FormData = patch.installFormDataPatch(ReactNativeFormData);
    const nativeBlob = { name: 'synthetic.png', type: 'image/png', bytes: async () => new Uint8Array(bytes) };
    const selected = { ...identity, file: nativeBlob };
    const nativeBody = documents.dossierForm('Persona QA', 'QA-123', { identity: selected, selfie: selected });
    const encoded = await converter.convertFormDataAsync(nativeBody);
    assert(Buffer.from(encoded.body).includes(bytes));
    assert(Buffer.from(encoded.body).toString().includes('filename="synthetic.png"'));
  } finally { globalThis.FormData = previous; }
  mimeType = 'application/pdf';
  await assert.rejects(files.pickDocument('selfie'), /selfie debe ser JPG o PNG/);
  assert.deepEqual(deleted, []);
  files.releaseDocument({ uri: 'file:///cache/DocumentPicker/synthetic.png' });
  assert.deepEqual(deleted, ['file:///cache/DocumentPicker/synthetic.png']);
  files.releaseDocument({ uri: 'file:///storage/original.png' });
  assert.equal(deleted.length, 1);
  canceled = true;
  assert.equal(await files.pickDocument('identity'), null);
  await files.saveReceipt(1, async () => 'synthetic');
  sharingFails = true;
  await assert.rejects(files.saveReceipt(1, async () => 'synthetic'), /synthetic share failure/);
  assert.equal(written.length, 2);
  for (const entry of written) {
    assert.equal(entry.bytes.toString(), '%PDF-synthetic-receipt');
    assert(deleted.includes(entry.uri));
  }
  sharingAvailable = false;
  await assert.rejects(files.saveReceipt(1, async () => 'synthetic'), /no permite abrir o guardar/);
  assert.equal(written.length, 2);
  console.log('Adjuntos nativos: bytes multipart, nombre/MIME, validación, cancelación y limpieza aprobados.');
})().catch(error => { console.error(error); process.exitCode = 1; });
