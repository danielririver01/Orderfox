"""Lectura remota acotada: paginación no verificable no autoriza reintentar POST."""

from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
from flask_jwt_extended import create_access_token

from app.services.marketplace_mp_client import MPConnectError
from app.services.marketplace_mp_preference_reader import MPPreferenceReader


@pytest.fixture
def reader_config(app, db, monkeypatch):
    monkeypatch.setitem(app.config, "MP_CONNECT_REQUESTS_ENABLED", True)
    monkeypatch.setitem(
        app.config, "MP_CONNECT_ENCRYPTION_KEY", "synthetic-key-at-least-32-characters"  # gitleaks:allow -- synthetic fixture
    )
    return {
        "external_reference": "42",
        "metadata": {"velzia_checkout_id": "a" * 32},
    }, SimpleNamespace(access_token="synthetic-only", seller_id=123)


@pytest.mark.parametrize(
    "page",
    [
        {"elements": {}, "total": 0, "next_offset": 0},
        {"elements": [], "total": True, "next_offset": 0},
        {"elements": [], "total": -1, "next_offset": 0},
        {"elements": [], "total": 1, "next_offset": "1"},
        {"elements": [{"id": "../../other"}], "total": 1, "next_offset": 1},
        {"elements": [{"id": "same"}, {"id": "same"}], "total": 2, "next_offset": 2},
        {"elements": [{"id": "one"}], "total": 2, "next_offset": 0},
        {"elements": [{"id": "one"}], "total": 1, "next_offset": 2},
    ],
)
def test_bad_search_metadata_never_selects_a_candidate(reader_config, page):
    with (
        patch(
            "requests.get",
            return_value=Mock(status_code=200, json=Mock(return_value=page)),
        ) as get,
        patch("requests.post") as post,
        pytest.raises(MPConnectError),
    ):
        MPPreferenceReader().find(*reader_config)
    assert get.call_count == 1
    post.assert_not_called()


def test_large_result_set_is_incomplete_not_a_guess(reader_config):
    page = {"elements": [], "total": 999, "next_offset": 0}
    with patch(
        "requests.get", return_value=Mock(status_code=200, json=Mock(return_value=page))
    ) as get:
        result = MPPreferenceReader().find(*reader_config)
    assert result.complete is False and result.matches == ()
    assert get.call_count == 1


@pytest.mark.parametrize(
    "response",
    [
        Mock(status_code=302),
        Mock(status_code=200, json=Mock(side_effect=ValueError("synthetic"))),
    ],
)
def test_redirect_and_malformed_json_are_controlled_errors(reader_config, response):
    with patch("requests.get", return_value=response), pytest.raises(MPConnectError):
        MPPreferenceReader().find(*reader_config)


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/mp/preferences/recovery"),
        ("post", "/mp/preferences/" + "a" * 32 + "/recover"),
    ],
)
def test_recovery_api_requires_staff_authentication(client, db, method, path):
    with patch("requests.get") as get:
        result = getattr(client, method)("/api/v1/marketplace" + path)
    assert result.status_code == 401
    assert result.headers["Cache-Control"] == "no-store"
    get.assert_not_called()


def test_customer_identity_is_not_a_recovery_actor(client, sample_user):
    header = {
        "Authorization": "Bearer "
        + create_access_token(identity="customer:" + str(sample_user.id))
    }
    with patch("requests.get") as get:
        result = client.post(
            "/api/v1/marketplace/mp/preferences/" + "a" * 32 + "/recover",
            headers=header,
        )
    assert result.status_code == 403
    get.assert_not_called()
