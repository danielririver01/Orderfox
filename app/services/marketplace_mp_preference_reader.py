"""Búsqueda acotada y GET de preferencias; sin POST, PUT o confianza en resúmenes."""

import re
import time
from dataclasses import dataclass

import requests

from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_preference_client import PreferenceReceipt, _receipt

BASE = "https://api.mercadopago.com/checkout/preferences"
LIMIT = 5
MAX_RESULTS = 10
MAX_PAGES = 2


@dataclass(frozen=True)
class PreferenceSearch:
    matches: tuple[PreferenceReceipt, ...]
    invalid_ids: tuple[str, ...]
    complete: bool


class MPPreferenceReader:
    def _get(self, url, tokens, deadline, params=None):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise MPConnectError("La consulta de recuperación agotó su plazo")
        try:
            response = requests.get(
                url,
                headers={"Authorization": "Bearer " + tokens.access_token},
                params=params,
                timeout=(min(3, remaining / 2), min(7, remaining / 2)),
                allow_redirects=False,
            )
            if response.status_code != 200:
                raise MPConnectError("La consulta de recuperación no pudo verificarse")
            result = response.json()
            if not isinstance(result, dict):
                raise TypeError
            return result
        except (requests.RequestException, ValueError, TypeError):
            raise MPConnectError("Consulta de recuperación no disponible") from None

    def find(self, payload, tokens):
        common.enabled()
        deadline = time.monotonic() + 20
        offset, total, ids = 0, None, []
        complete = False
        for _ in range(MAX_PAGES):
            page = self._get(
                BASE + "/search",
                tokens,
                deadline,
                {
                    "external_reference": payload["external_reference"],
                    "limit": LIMIT,
                    "offset": offset,
                },
            )
            elements, count, next_offset = (
                page.get("elements"),
                page.get("total"),
                page.get("next_offset"),
            )
            if (
                not isinstance(elements, list)
                or type(count) is not int
                or count < 0
                or type(next_offset) is not int
                or next_offset < 0
                or len(elements) > LIMIT
            ):
                raise MPConnectError("Paginación de recuperación no verificable")
            if count > MAX_RESULTS or (total is not None and total != count):
                return PreferenceSearch((), (), False)
            total = count
            if next_offset != offset + len(elements):
                raise MPConnectError(
                    "La búsqueda omitió resultados o no avanzó de forma verificable"
                )
            for item in elements:
                identifier = item.get("id") if isinstance(item, dict) else None
                if (
                    not isinstance(identifier, str)
                    or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", identifier)
                    or identifier in ids
                ):
                    raise MPConnectError("Índice de preferencias no verificable")
                ids.append(identifier)
            if len(ids) == total and next_offset >= total:
                complete = True
                break
            if len(ids) > total or next_offset <= offset or not elements:
                raise MPConnectError("Paginación de recuperación inconsistente")
            offset = next_offset
        if not complete:
            return PreferenceSearch((), (), False)
        matches, invalid = [], []
        for identifier in ids:
            body = self._get(BASE + "/" + identifier, tokens, deadline)
            metadata = body.get("metadata")
            # Los resúmenes omiten metadata: nunca se elige por el resultado
            # de search. Solo el GET completo puede demostrar el vínculo propio.
            if (
                not isinstance(metadata, dict)
                or metadata.get("velzia_checkout_id")
                != payload["metadata"]["velzia_checkout_id"]
            ):
                continue
            try:
                if body.get("id") != identifier:
                    raise ValueError("Resource ID changed")
                matches.append(
                    _receipt(body, payload, tokens.seller_id, allow_expired=True)
                )
            except (ValueError, TypeError, KeyError, AttributeError):
                invalid.append(identifier)
        return PreferenceSearch(tuple(matches), tuple(invalid), True)
