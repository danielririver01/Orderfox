"""OAuth Connect solo sandbox; sin cobros, persistencia ni credenciales móviles.

Contrato: https://www.mercadopago.com.co/developers/es/docs/security/oauth/creation
No reintentar grants inciertos: el código puede haberse consumido o rotado.
"""
import base64
import hashlib
import re
import secrets
from dataclasses import dataclass, field
from urllib.parse import urlencode, urlsplit

import requests
from flask import current_app


class MPConnectError(RuntimeError):
    def __init__(self, message, *, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


# MP puede conceder decenas de scopes; la columna local solo conserva los que
# el marketplace usa. Los scopes completos no se necesitan para renovar.
PERSISTED_SCOPES = frozenset({'read', 'write', 'offline_access'})


def persisted_scopes(scopes):
    return ' '.join(sorted(set(scopes) & PERSISTED_SCOPES))


@dataclass(frozen=True)
class OAuthTokens:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    seller_id: int
    expires_in: int
    scopes: frozenset[str]


def pkce_pair():
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    return verifier, challenge


def _opaque(value, minimum=1, maximum=4096):
    return (isinstance(value, str) and minimum <= len(value) <= maximum
            and all(33 <= ord(char) <= 126 for char in value))


class MPConnectClient:
    TOKEN_URL = 'https://api.mercadopago.com/oauth/token'
    AUTH_URL = 'https://auth.mercadopago.com/authorization'

    @staticmethod
    def _configuration():
        client_id = current_app.config.get('MP_CONNECT_CLIENT_ID')
        secret = current_app.config.get('MP_CONNECT_CLIENT_SECRET')
        redirect = current_app.config.get('MP_CONNECT_REDIRECT_URI')
        if (not isinstance(client_id, str) or not re.fullmatch(r'[0-9]{1,80}', client_id)
                or not _opaque(secret) or not isinstance(redirect, str)):
            raise MPConnectError('Mercado Pago Connect todavía no está configurado')
        parsed = urlsplit(redirect)
        local_http = parsed.scheme == 'http' and parsed.hostname in {'localhost', '127.0.0.1', '::1'}
        if (not parsed.hostname or (parsed.scheme != 'https' and not local_http)
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or any(ord(char) <= 32 or ord(char) >= 127 for char in redirect)):
            raise MPConnectError('La URL de retorno debe ser estática y segura')
        return client_id, secret, redirect

    def authorization_url(self, state, challenge):
        client_id, _, redirect = self._configuration()
        if (not isinstance(state, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43,128}', state)
                or not isinstance(challenge, str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}', challenge)):
            raise MPConnectError('El intento requiere state aleatorio y PKCE S256')
        return self.AUTH_URL + '?' + urlencode({
            'client_id': client_id, 'response_type': 'code', 'platform_id': 'mp',
            'state': state, 'redirect_uri': redirect,
            'code_challenge': challenge, 'code_challenge_method': 'S256',
        })

    @staticmethod
    def _tokens(payload):
        if not isinstance(payload, dict):
            raise MPConnectError('Respuesta OAuth no reconocida', uncertain=True)
        scopes = payload.get('scope')
        access = payload.get('access_token')
        token_type = payload.get('token_type')
        # Usuarios de prueba entregan APP_USR- (y pueden marcar live_mode); el
        # carácter ficticio lo acredita `exchange` con la etiqueta test_user.
        if (not _opaque(access) or not access.startswith(('APP_USR-', 'TEST-'))
                or not isinstance(token_type, str) or token_type.lower() != 'bearer'
                or type(payload.get('user_id')) is not int or payload['user_id'] <= 0
                or type(payload.get('expires_in')) is not int or not 0 < payload['expires_in'] <= 2_147_483_647
                or not _opaque(payload.get('refresh_token'))
                or not isinstance(scopes, str) or not {'write', 'offline_access'} <= set(scopes.split())):
            raise MPConnectError('El grant no acredita una conexión sandbox completa', uncertain=True)
        return OAuthTokens(payload['access_token'], payload['refresh_token'], payload['user_id'],
                           payload['expires_in'], frozenset(scopes.split()))

    def _request(self, grant, values):
        if current_app.config.get('MP_CONNECT_REQUESTS_ENABLED') is not True:
            raise MPConnectError('Las solicitudes de Mercado Pago Connect no están habilitadas')
        client_id, secret, redirect = self._configuration()
        data = {'grant_type': grant, 'client_id': client_id, 'client_secret': secret, **values}
        if grant == 'authorization_code':
            data['redirect_uri'] = redirect
        try:
            response = requests.post(self.TOKEN_URL, json=data, timeout=(5, 20), allow_redirects=False)
            if response.status_code != 200:
                raise MPConnectError('No se pudo confirmar el grant de Mercado Pago',
                                     uncertain=response.status_code >= 500 or 300 <= response.status_code < 400)
            payload = response.json()
        except (requests.RequestException, ValueError):
            # No encadenar errores que puedan incorporar códigos, tokens o cuerpos.
            raise MPConnectError('Resultado OAuth incierto; no reenviar el grant', uncertain=True) from None
        return self._tokens(payload)

    def exchange(self, code, verifier):
        if (not _opaque(code) or not isinstance(verifier, str)
                or not re.fullmatch(r'[A-Za-z0-9._~-]{43,128}', verifier)):
            raise MPConnectError('Código de autorización o verifier inválidos')
        result = self._request('authorization_code', {'code': code, 'code_verifier': verifier})
        self._require_test_user(result)
        return result

    USERS_ME_URL = 'https://api.mercadopago.com/users/me'

    def _require_test_user(self, tokens):
        """Solo se conectan vendedores `test_user`: garantiza dinero ficticio."""
        try:
            response = requests.get(self.USERS_ME_URL, timeout=(5, 20), allow_redirects=False,
                                    headers={'Authorization': 'Bearer ' + tokens.access_token})
            body = response.json() if response.status_code == 200 else None
        except (requests.RequestException, ValueError):
            body = None
        tags = body.get('tags') if isinstance(body, dict) else None
        if (not isinstance(tags, list) or 'test_user' not in tags
                or type(body.get('id')) is not int or body['id'] != tokens.seller_id):
            raise MPConnectError('Solo se pueden conectar usuarios de prueba de Mercado Pago')

    def refresh(self, refresh_token, *, expected_seller_id):
        if not _opaque(refresh_token) or type(expected_seller_id) is not int or expected_seller_id <= 0:
            raise MPConnectError('La renovación requiere token e identidad persistidos')
        result = self._request('refresh_token', {'refresh_token': refresh_token})
        if result.seller_id != expected_seller_id:
            raise MPConnectError('La renovación corresponde a otra cuenta', uncertain=True)
        return result
