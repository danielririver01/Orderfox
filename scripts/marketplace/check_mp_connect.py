"""Diagnóstico local sin red, sin valores de credenciales ni activación de MP."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
CALLBACK_PATH = "/api/v1/marketplace/merchant/mp/callback"


def _url(value):
    if (
        not isinstance(value, str)
        or not value
        or any(not 33 <= ord(c) <= 126 for c in value)
    ):
        return None
    try:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            return None
        _ = parsed.port  # Validar puertos malformados sin mostrarlos en excepciones.
        return parsed
    except ValueError:
        return None


def inspect_configuration(values, *, hub_api_url=None):
    issues = {}
    for name in (
        "MP_CONNECT_CLIENT_ID",
        "MP_CONNECT_CLIENT_SECRET",
        "MP_CONNECT_REDIRECT_URI",
        "MP_CONNECT_ENCRYPTION_KEY",
    ):
        value = values.get(name)
        if not value:
            issues[name] = "missing"
    identifier = values.get("MP_CONNECT_CLIENT_ID")
    if identifier and (
        not isinstance(identifier, str) or not re.fullmatch(r"[0-9]{1,80}", identifier)
    ):
        issues["MP_CONNECT_CLIENT_ID"] = "invalid_format"
    secret = values.get("MP_CONNECT_CLIENT_SECRET")
    if secret and (
        not isinstance(secret, str)
        or not 1 <= len(secret) <= 4096
        or any(not 33 <= ord(c) <= 126 for c in secret)
    ):
        issues["MP_CONNECT_CLIENT_SECRET"] = "invalid_format"
    key = values.get("MP_CONNECT_ENCRYPTION_KEY")
    if key and (not isinstance(key, str) or len(key) < 32):
        issues["MP_CONNECT_ENCRYPTION_KEY"] = "minimum_32_characters"
    redirect = _url(values.get("MP_CONNECT_REDIRECT_URI"))
    if values.get("MP_CONNECT_REDIRECT_URI") and (
        redirect is None or redirect.path != CALLBACK_PATH
    ):
        issues["MP_CONNECT_REDIRECT_URI"] = "exact_https_callback_required"
    api = _url(hub_api_url)
    if api is None:
        issues["HUB_API_URL"] = "public_https_api_url_required"
    elif redirect and (redirect.hostname.lower(), redirect.port or 443) != (
        api.hostname.lower(),
        api.port or 443,
    ):
        issues["HUB_API_URL"] = "origin_must_match_callback"
    return {
        "configuration_complete": not issues,
        "issues": issues,
        "expected_callback_path": CALLBACK_PATH,
        "requests_enabled": str(values.get("MP_CONNECT_REQUESTS_ENABLED", "")).lower()
        in {"true", "1", "on", "yes"},
        "worker_enabled": str(
            values.get("MP_CONNECT_REVOCATION_WORKER_ENABLED", "")
        ).lower()
        in {"true", "1", "on", "yes"},
        "external_sandbox_verified": False,
        "external_checks_not_performed": [
            "app_pkce",
            "registered_redirect",
            "seller_test_account",
            "callback_access_logs",
        ],
        "provider_requests_sent": 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--hub-api-url",
        help="URL HTTPS pública configurada en EXPO_PUBLIC_API_URL de Hub; no es una clave.",
    )
    args = parser.parse_args(argv)
    try:
        result = inspect_configuration(
            dotenv_values(ROOT / ".env"), hub_api_url=args.hub_api_url
        )
    except Exception:  # noqa: BLE001 -- No revelar errores de configuración que contengan valores privados.
        print(
            json.dumps(
                {
                    "configuration_complete": False,
                    "error": "LOCAL_CONFIGURATION_UNREADABLE",
                }
            )
        )
        return 1
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["configuration_complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
