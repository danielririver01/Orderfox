"""Contrato remoto de cierre: nunca confundir PUT aceptado con cierre confirmado."""

from copy import deepcopy
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import requests

from app.services import marketplace_mp_common as common
from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_revocation_client import expire
from tests import test_marketplace_mp_preferences as preferences

frozen_payload = preferences.frozen_payload


@pytest.fixture
def close_case(app, db, monkeypatch, frozen_payload):
    payload, body = frozen_payload
    payload['expiration_date_to'] = (common.now() + timedelta(hours=1)).isoformat()
    body['expiration_date_to'] = payload['expiration_date_to']
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    monkeypatch.setitem(
        app.config, "MP_CONNECT_ENCRYPTION_KEY", "synthetic-key-at-least-32-characters"  # gitleaks:allow -- synthetic fixture
    )
    return (
        *frozen_payload,
        SimpleNamespace(access_token="synthetic-only", seller_id=123),
    )


@pytest.mark.parametrize(
    "change",
    [
        {"id": "another"},
        {"collector_id": 124},
        {"metadata": {}},
        {"marketplace_fee": 1},
        {"items": []},
        {"external_reference": "other"},
        {"expires": False},
        {"live_mode": "yes"},
        {"expiration_date_to": "2026-12-08T15:00:00"},
    ],
)
def test_mismatched_resource_never_receives_put(close_case, change):
    payload, body, tokens = close_case
    with (
        patch(
            "requests.get",
            return_value=Mock(
                status_code=200, json=Mock(return_value={**body, **change})
            ),
        ),
        patch("requests.put") as put,
    ):
        with pytest.raises(ValueError):
            expire("123-test", payload, tokens)
        put.assert_not_called()


@pytest.mark.parametrize(
    "result",
    [
        Mock(status_code=302),
        Mock(status_code=401),
        Mock(status_code=500),
        requests.Timeout("synthetic"),
    ],
)
def test_update_failure_never_claims_success(close_case, result):
    payload, body, tokens = close_case
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=body)),
        ),
        patch("requests.put", side_effect=[result]),
        pytest.raises(MPConnectError),
    ):
        expire("123-test", payload, tokens)


def test_successful_put_without_confirmed_get_is_uncertain(close_case):
    payload, body, tokens = close_case
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=body)),
        ) as get,
        patch("requests.put", return_value=Mock(status_code=200)) as put,
    ):
        with pytest.raises(MPConnectError):
            expire("123-test", payload, tokens)
        assert get.call_count == 2 and put.call_count == 1


def test_expired_resource_is_confirmed_without_another_mutation(close_case):
    payload, body, tokens = close_case
    body = {**deepcopy(body), "expiration_date_to": "2020-01-01T00:00:00Z"}
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=body)),
        ),
        patch("requests.put") as put,
    ):
        expire("123-test", payload, tokens)
        put.assert_not_called()


def test_disabled_flag_never_calls_provider(close_case, app, monkeypatch):
    payload, _, tokens = close_case
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", False)
    with (
        patch("requests.get") as get,
        patch("requests.put") as put,
        pytest.raises(MPConnectError),
    ):
        expire("123-test", payload, tokens)
    get.assert_not_called()
    put.assert_not_called()


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/mp/preferences/revocations"),
        ("post", "/mp/preferences/" + "a" * 32 + "/revoke"),
    ],
)
def test_revocation_endpoints_require_staff_session(client, method, path):
    with patch("requests.get") as get, patch("requests.put") as put:
        result = getattr(client, method)("/api/v1/marketplace" + path)
        assert (
            result.status_code == 401 and result.headers["Cache-Control"] == "no-store"
        )
    get.assert_not_called()
    put.assert_not_called()
