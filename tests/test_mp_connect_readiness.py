"""La preparación no demuestra sandbox ni expone los valores de configuración."""

import json

import pytest

from scripts.marketplace import check_mp_connect as checker


def config():
    return {
        "MP_CONNECT_CLIENT_ID": "123",
        "MP_CONNECT_CLIENT_SECRET": "synthetic-private-app-value",
        "MP_CONNECT_ENCRYPTION_KEY": "0" * 32,
        "MP_CONNECT_REDIRECT_URI": "https://api.example.test" + checker.CALLBACK_PATH,
    }


def test_complete_local_shape_never_claims_external_connection_or_enables_flags():
    result = checker.inspect_configuration(
        config(), hub_api_url="https://api.example.test"
    )
    assert result["configuration_complete"] is True
    assert (
        result["requests_enabled"]
        is result["worker_enabled"]
        is result["external_sandbox_verified"]
        is False
    )
    assert result["provider_requests_sent"] == 0
    assert "synthetic-private-app-value" not in json.dumps(result)
    assert "0" * 32 not in json.dumps(result)


@pytest.mark.parametrize(
    "name,value",
    [
        ("MP_CONNECT_CLIENT_ID", "not-an-app"),
        ("MP_CONNECT_CLIENT_SECRET", "private\nvalue"),
        ("MP_CONNECT_ENCRYPTION_KEY", "short"),
        ("MP_CONNECT_REDIRECT_URI", "http://api.example.test" + checker.CALLBACK_PATH),
        ("MP_CONNECT_REDIRECT_URI", "https://api.example.test/other"),
        (
            "MP_CONNECT_REDIRECT_URI",
            "https://user:private@api.example.test" + checker.CALLBACK_PATH,
        ),
        (
            "MP_CONNECT_REDIRECT_URI",
            "https://api.example.test" + checker.CALLBACK_PATH + "?code=private",
        ),
        (
            "MP_CONNECT_REDIRECT_URI",
            "https://api.example.test:bad" + checker.CALLBACK_PATH,
        ),
    ],
)
def test_invalid_config_is_rejected_without_echoing_values(name, value):
    values = config()
    values[name] = value
    result = checker.inspect_configuration(
        values, hub_api_url="https://api.example.test"
    )
    assert result["configuration_complete"] is False and name in result["issues"]
    assert value not in json.dumps(result)


def test_missing_and_different_hub_origin_are_reported_without_secrets():
    missing = checker.inspect_configuration({})
    assert set(config()) <= missing["issues"].keys()
    mismatch = checker.inspect_configuration(
        config(), hub_api_url="https://another.example.test"
    )
    assert mismatch["issues"] == {"HUB_API_URL": "origin_must_match_callback"}


def test_cli_reads_local_file_without_modifying_it_or_sending_requests(
    monkeypatch, capsys
):
    values = config()
    monkeypatch.setattr(checker, "dotenv_values", lambda path: values)
    assert checker.main(["--hub-api-url", "https://api.example.test"]) == 0
    output = capsys.readouterr().out
    assert "synthetic-private-app-value" not in output
    assert values == config()
