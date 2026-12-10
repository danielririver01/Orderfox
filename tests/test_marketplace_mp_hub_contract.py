"""Contrato publicado de M09: campos públicos, errores y respuesta HTTP real."""

from unittest.mock import patch

import pytest
from flask_jwt_extended import create_access_token

from app.routes.api_marketplace_mp import MP_PATHS
from app.routes.marketplace_mp_contract import AUTHORIZATION_SCHEMA, CONNECTION_SCHEMA


@pytest.mark.parametrize(
    "path,method,success,schema",
    [
        ("/merchant/mp", "get", "200", CONNECTION_SCHEMA),
        ("/merchant/mp", "delete", "200", CONNECTION_SCHEMA),
        ("/merchant/mp/refresh", "post", "200", CONNECTION_SCHEMA),
        ("/merchant/mp/authorizations", "post", "201", AUTHORIZATION_SCHEMA),
    ],
)
def test_hub_contract_publishes_success_and_failure_without_secret_fields(
    client, path, method, success, schema
):
    public = client.get("/api/v1/marketplace/openapi.json")
    assert public.status_code == 200
    operation = public.json["paths"][path][method]
    assert operation["security"] == [{"BearerAuth": []}]
    assert {success, "400", "401", "403", "503"} <= operation["responses"].keys()
    envelope = operation["responses"][success]["content"]["application/json"]["schema"]
    assert (
        envelope["required"] == ["success", "data"]
        and envelope["additionalProperties"] is False
    )
    data = envelope["properties"]["data"]
    assert data == schema
    assert data["additionalProperties"] is False
    assert (
        not {"access_token", "refresh_token", "client_secret", "seller_id"}
        & data["properties"].keys()
    )


def test_actual_disconnected_status_matches_hub_fields(client, sample_user):
    token = create_access_token(identity=str(sample_user.id))
    response = client.get(
        "/api/v1/marketplace/merchant/mp", headers={"Authorization": "Bearer " + token}
    )
    assert (
        response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    )
    data = response.json["data"]
    assert set(data) == set(CONNECTION_SCHEMA["required"])
    assert data == {
        "status": "disconnected",
        "connected": False,
        "ready_for_sandbox_payments": False,
        "environment": "sandbox",
        "expires_at": None,
    }


def test_launch_http_envelope_and_status_match_documented_handoff(client, sample_user):
    token = create_access_token(identity=str(sample_user.id))
    launch = {
        "browser_url": "https://api.example.test/api/v1/marketplace/merchant/mp/browser?ticket="
        + "a" * 43,
        "expires_at": "2030-01-01T00:00:00+00:00",
    }
    with patch("app.services.marketplace_mp_flow.begin", return_value=launch) as begin:
        response = client.post(
            "/api/v1/marketplace/merchant/mp/authorizations",
            headers={"Authorization": "Bearer " + token},
        )
    assert response.status_code == 201 and response.json == {
        "success": True,
        "data": launch,
    }
    begin.assert_called_once_with(sample_user.id)
    assert set(response.json["data"]) == set(AUTHORIZATION_SCHEMA["required"])
    assert "201" in MP_PATHS["/merchant/mp/authorizations"]["post"]["responses"]
