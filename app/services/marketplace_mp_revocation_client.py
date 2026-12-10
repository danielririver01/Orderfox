"""Cierre sandbox por vencimiento: GET validado → PUT acotado → GET confirmado."""

import re
import time
from datetime import datetime, timedelta

import requests

from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_preference_client import _receipt
from app.services.marketplace_mp_preference_reader import BASE, MPPreferenceReader


def _verified(body, identifier, payload, tokens):
    # La expiración es el único campo del snapshot que este servicio puede cambiar.
    expiry = datetime.fromisoformat(body["expiration_date_to"].replace("Z", "+00:00"))
    if expiry.tzinfo is None or body.get("id") != identifier:
        raise ValueError("Invalid resource")
    _receipt(
        body,
        {**payload, "expiration_date_to": expiry.isoformat()},
        tokens.seller_id,
        allow_expired=True,
    )
    return expiry


def expire(identifier, payload, tokens, *, deadline=None):
    common.enabled()
    if not isinstance(identifier, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]{1,100}", identifier
    ):
        raise ValueError("Invalid preference ID")
    deadline = min(deadline, time.monotonic() + 20) if deadline is not None else time.monotonic() + 20
    reader = MPPreferenceReader()
    url = BASE + "/" + identifier
    try:
        body = reader._get(url, tokens, deadline)
        expiry = _verified(body, identifier, payload, tokens)
        if expiry <= common.now():
            return
        cutoff = common.now() - timedelta(seconds=1)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise MPConnectError('Cierre remoto sin presupuesto de tiempo', uncertain=True)
        response = requests.put(
            url,
            json={
                "expires": True,
                "expiration_date_from": (cutoff - timedelta(days=1)).isoformat(),
                "expiration_date_to": cutoff.isoformat(),
            },
            headers={"Authorization": "Bearer " + tokens.access_token},
            timeout=(min(3, remaining / 2), min(7, remaining / 2)),
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise MPConnectError("Cierre remoto no confirmado", uncertain=True)
        body = reader._get(url, tokens, deadline)
        if _verified(body, identifier, payload, tokens) > cutoff:
            raise MPConnectError("La preferencia continúa abierta", uncertain=True)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError("La preferencia remota no corresponde al checkout") from None
    except requests.RequestException:
        raise MPConnectError("Cierre remoto incierto", uncertain=True) from None
