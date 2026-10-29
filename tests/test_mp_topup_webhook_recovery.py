"""Notificaciones de recarga de tokens: proveedor simulado, nunca una compra real."""
import hashlib
import hmac
from unittest.mock import MagicMock

import mercadopago

from app.models import AITokenTransaction, AITokenWallet
from app.utils.subscription import TOP_UP_PACKS, initialize_or_reset_token_wallet

SECRET = 'fake-webhook-secret'
PAYMENT = 'fake-payment-1'
REQUEST = 'fake-request-1'
TS = '1790653594'


def send(client, signature=None):
    manifest = f'id:{PAYMENT};request-id:{REQUEST};ts:{TS};'
    signature = signature or hmac.new(SECRET.encode(), manifest.encode(), hashlib.sha256).hexdigest()
    return client.post('/api/v1/webhooks/mercadopago',
                       json={'type': 'payment', 'data': {'id': PAYMENT}},
                       headers={'x-signature': f'ts={TS},v1={signature}', 'x-request-id': REQUEST})


def fake_sdk(monkeypatch, app, user_id, status='approved'):
    monkeypatch.setitem(app.config, 'MP_WEBHOOK_SECRET', SECRET)
    monkeypatch.setitem(app.config, 'MP_ACCESS_TOKEN', 'fake-access-token')
    sdk = MagicMock()
    sdk.payment.return_value.get.return_value = {'response': {
        'status': status, 'external_reference': f'token_topup:{user_id}:50'
    }}
    monkeypatch.setattr(mercadopago, 'SDK', lambda token: sdk)
    return sdk


def test_recarga_firmada_y_reenvio_secuencial_acreditan_una_sola_vez(
        app, client, db, sample_user, monkeypatch):
    sdk = fake_sdk(monkeypatch, app, sample_user.id)
    wallet = initialize_or_reset_token_wallet(sample_user)
    initial = wallet.extra_tokens

    first = send(client)
    assert first.status_code == 200 and first.get_json()['status'] == 'topup_credited'
    second = send(client)
    assert second.status_code == 200 and second.get_json()['status'] == 'already_processed'
    db.session.expire_all()
    wallet = AITokenWallet.query.filter_by(user_id=sample_user.id).one()
    assert wallet.extra_tokens == initial + TOP_UP_PACKS['50']['tokens']
    transactions = AITokenTransaction.query.filter_by(mp_payment_id=PAYMENT).all()
    assert len(transactions) == 1 and transactions[0].type == 'topup_purchase'
    sdk.payment.return_value.get.assert_called_once_with(PAYMENT)


def test_no_se_acredita_sin_firma_valida(app, client, db, sample_user, monkeypatch):
    sdk = fake_sdk(monkeypatch, app, sample_user.id)
    response = send(client, '0' * 64)
    assert response.status_code == 401
    assert AITokenTransaction.query.filter_by(mp_payment_id=PAYMENT).count() == 0
    sdk.payment.assert_not_called()


def test_pago_pendiente_no_acredita(app, client, db, sample_user, monkeypatch):
    fake_sdk(monkeypatch, app, sample_user.id, status='pending')
    response = send(client)
    assert response.status_code == 200 and response.get_json()['status'] == 'no_action'
    assert AITokenTransaction.query.filter_by(mp_payment_id=PAYMENT).count() == 0
