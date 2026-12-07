"""Adaptador preparado, desactivado por defecto. No decide ni activa comercios.

Contrato primario: https://dev.truora.com/guides/document_validation_api/
Sin reintentos automáticos de POST: un timeout puede haber creado un cargo.
"""
import re
from dataclasses import dataclass

import requests
from flask import current_app


class TruoraUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class Validation:
    id: str
    account_id: str
    status: str
    kind: str
    failure_status: str | None = None
    reason: str | None = None
    remaining_retries: int | None = None


class TruoraClient:
    BASE = 'https://api.validations.truora.com/v1/validations'

    def _request(self, method, suffix='', data=None):
        if current_app.config.get('TRUORA_REQUESTS_ENABLED') is not True:
            raise TruoraUnavailable('La conexión con Truora no está habilitada')
        key = current_app.config.get('TRUORA_API_KEY')
        if not key:
            raise TruoraUnavailable('La conexión con Truora no está configurada')
        try:
            response = requests.request(method, self.BASE + suffix, data=data,
                                        headers={'Truora-API-Key': key}, timeout=20,
                                        allow_redirects=False)
            if response.status_code != 200:
                raise TruoraUnavailable('Truora no pudo completar la solicitud; consulta antes de reintentar')
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise TruoraUnavailable('No pudimos confirmar el resultado de Truora') from exc
        if not isinstance(payload, dict):
            raise TruoraUnavailable('Truora devolvió un resultado no reconocido')
        return payload

    @staticmethod
    def _account(value):
        if not isinstance(value, str) or not re.fullmatch(r'merchant-\d+-dossier-\d+', value):
            raise ValueError('La validación requiere un identificador interno de comercio y expediente')

    @staticmethod
    def _valid_id(value):
        return isinstance(value, str) and re.fullmatch(r'VLD[A-Za-z0-9_-]{6,120}', value) is not None

    @staticmethod
    def _code(value):
        if value is not None and (not isinstance(value, str) or not re.fullmatch(r'[a-z0-9_-]{1,120}', value)):
            raise TruoraUnavailable('Truora devolvió una causa no reconocida')
        return value

    @staticmethod
    def _result(payload, account_id, validation_id=None, kind='document-validation'):
        if payload.get('account_id') != account_id or (validation_id and payload.get('validation_id') != validation_id):
            raise TruoraUnavailable('El resultado no corresponde al expediente solicitado')
        if payload.get('validation_status') not in ('pending', 'success', 'failure'):
            raise TruoraUnavailable('La validación no tiene un resultado concluyente reconocido')
        if payload.get('type') != kind or not TruoraClient._valid_id(payload.get('validation_id')):
            raise TruoraUnavailable('Tipo de validación no reconocido')
        failure = TruoraClient._code(payload.get('failure_status'))
        reason = TruoraClient._code(payload.get('declined_reason') if failure == 'declined'
                                   else payload.get('expired_reason') if failure == 'expired' else None)
        retries = payload.get('remaining_retries')
        if retries is not None and (type(retries) is not int or not 0 <= retries <= 2_147_483_647):
            raise TruoraUnavailable('Truora devolvió un número de intentos no reconocido')
        if failure is not None and payload['validation_status'] != 'failure':
            raise TruoraUnavailable('Truora devolvió estados contradictorios')
        # Solo hechos estructurados: no conservar mensajes libres, URLs ni biometría.
        # success facial no acredita por sí solo liveness, referencia ni consentimiento.
        return Validation(payload['validation_id'], account_id, payload['validation_status'],
                          payload['type'], failure, reason, retries)

    def create_document(self, account_id, *, user_authorized=False):
        self._account(account_id)
        if user_authorized is not True:
            raise ValueError('Se requiere autorización expresa para verificar la identidad')
        payload = self._request('POST', data={
            'type': 'document-validation', 'user_authorized': 'true',
            'country': 'CO', 'document_type': 'national-id', 'account_id': account_id,
        })
        return self._result(payload, account_id)

    def read_validation(self, validation_id, account_id):
        self._account(account_id)
        if not self._valid_id(validation_id):
            raise ValueError('Identificador de validación inválido')
        return self._result(self._request('GET', '/' + validation_id), account_id, validation_id)

    def read_face_validation(self, validation_id, account_id):
        """Consulta servidor; no crea sesiones faciales ni decide la activación.

        Contrato: https://dev.truora.com/guides/face_validation_api/
        El orquestador debe acreditar referencia documental y prueba de vida.
        """
        self._account(account_id)
        if not self._valid_id(validation_id):
            raise ValueError('Identificador de validación inválido')
        return self._result(self._request('GET', '/' + validation_id), account_id,
                            validation_id, kind='face-recognition')
