/* Playwright API integration: against the isolated test server, never production. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { request } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

(async () => {
  const api = await request.newContext({ baseURL: 'http://127.0.0.1:5098' });
  try {
    const session = await (await api.get('/__test__/session')).json();
    const owner = { Authorization: 'Bearer ' + session.tokens.owner };
    const operator = { Authorization: 'Bearer ' + session.tokens.operator };
    const base = '/api/v1/marketplace';
    const image = fs.readFileSync(path.join(__dirname, '../../mobile/apps/clientes/assets/profile-avatar.png'));
    const multipart = { legal_name: 'Persona de prueba', document_id: 'TEST123', device: 'Playwright API test' };
    for (const key of ['identity', 'rut', 'bank_account', 'selfie']) {
      multipart[key] = { name: key + '.png', mimeType: 'image/png', buffer: image };
    }
    const noAuth = await api.post(base + '/merchant/dossiers', { multipart });
    assert.equal(noAuth.status(), 401);
    const create = await api.post(base + '/merchant/dossiers', { headers: owner, multipart });
    assert.equal(create.status(), 201, await create.text());
    const row = (await create.json()).data;
    const root = base + '/merchant/dossiers/' + row.id;
    assert.equal(row.status, 'draft');
    assert.equal((await api.post(root + '/otp', { headers: owner })).status(), 200);
    const mail = (await (await api.get('/__test__/session')).json()).mail;
    const code = mail.at(-1).match(/\b\d{6}\b/)[0];
    const payload = { accepted: true, code, contract_hash: row.evidence.contract.sha256 };
    const accepted = await api.post(root + '/accept', { headers: owner, data: payload });
    assert.equal(accepted.status(), 200, await accepted.text());
    assert.equal((await accepted.json()).data.status, 'pending');
    assert.equal((await api.post(root + '/accept', { headers: owner, data: payload })).status(), 400);
    const checks = { identity_matches: true, selfie_matches: true, documents_valid: true, bank_account_matches: false };
    const review = await api.post(base + '/operator/dossiers/' + row.id + '/review',
      { headers: operator, data: { checks, reason: 'Cuenta de tercero: discrepancia sintética' } });
    assert.equal(review.status(), 200, await review.text());
    assert.equal((await review.json()).data.status, 'observed');
    const pdf = await api.get(root + '/receipt', { headers: owner });
    assert.equal(pdf.status(), 200);
    assert.equal((await pdf.body()).subarray(0, 5).toString(), '%PDF-');
    const repeat = await api.post(base + '/merchant/dossiers', { headers: owner, multipart });
    assert.equal(repeat.status(), 201);
    const next = (await repeat.json()).data;
    const nextRoot = base + '/merchant/dossiers/' + next.id;
    assert.equal((await api.post(nextRoot + '/otp', { headers: owner })).status(), 200);
    const nextMail = (await (await api.get('/__test__/session')).json()).mail;
    const acceptedNext = await api.post(nextRoot + '/accept', { headers: owner, data: {
      accepted: true, code: nextMail.at(-1).match(/\b\d{6}\b/)[0],
      contract_hash: next.evidence.contract.sha256,
    }});
    assert.equal(acceptedNext.status(), 200);
    checks.bank_account_matches = true;
    const approved = await api.post(base + '/operator/dossiers/' + next.id + '/review',
      { headers: operator, data: { checks, reason: 'Revisión manual sintética favorable' } });
    assert.equal(approved.status(), 200, await approved.text());
    assert.equal((await approved.json()).data.status, 'approved');
    console.log('Playwright API: auth, uploads, OTP, acceptance, replay, mismatch, correction, approval, PDF: PASS');
  } finally {
    await api.dispose();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
