"""Autorización acotada: jamás duplicar llamadas cobrables por reintentos."""
import json
from pathlib import Path

import pytest

from scripts.marketplace.run_moto_study import StudyError, run_study

PLAN = Path(__file__).resolve().parents[1] / 'docs/05-MARKETPLACE/datos/estudio-riosucio/plan-moto.json'


class Response:
    def __init__(self, status=200):
        self.status_code = status

    def json(self):
        return {'routes': [{'distanceMeters': 1800, 'duration': '300s'}]}


def test_explicit_approval_and_key_are_required_before_any_request(tmp_path):
    def forbidden(*args, **kwargs):
        pytest.fail('No debería intentar una llamada')
    for approved, key in [(False, 'synthetic'), (True, '')]:
        journal = tmp_path / 'no-calls.jsonl'
        with pytest.raises(StudyError):
            run_study(PLAN, journal, api_key=key, approved=approved, http_post=forbidden)
        assert not journal.exists()


def test_fifty_requests_are_recorded_before_post_and_never_replayed(tmp_path):
    journal = tmp_path / 'study.jsonl'
    calls = []

    def post(url, **kwargs):
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        assert records[-1]['event'] == 'attempt'
        assert records[-1]['index'] == len(calls) + 1
        assert kwargs['json']['travelMode'] == 'TWO_WHEELER'
        assert kwargs['headers']['X-Goog-FieldMask'] == 'routes.distanceMeters,routes.duration'
        assert kwargs['allow_redirects'] is False
        calls.append(kwargs)
        return Response()

    result = run_study(PLAN, journal, api_key='synthetic-secret', approved=True, http_post=post)
    assert len(calls) == result['attempts'] == result['successful_routes'] == 50
    assert result['within_12_minutes'] == 50
    assert 'synthetic-secret' not in journal.read_text()
    with pytest.raises(StudyError, match='existente'):
        run_study(PLAN, journal, api_key='synthetic-secret', approved=True, http_post=post)
    assert len(calls) == 50


@pytest.mark.parametrize('status', [302, 403, 429, 500])
def test_provider_error_stops_the_batch_without_retry(tmp_path, status):
    calls = []

    def post(*args, **kwargs):
        calls.append(1)
        return Response(status)

    journal = tmp_path / 'failed.jsonl'
    with pytest.raises(StudyError, match='HTTP'):
        run_study(PLAN, journal, api_key='synthetic', approved=True, http_post=post)
    assert calls == [1]
    records = [json.loads(line) for line in journal.read_text().splitlines()]
    assert len([row for row in records if row['event'] == 'attempt']) == 1


def test_uncertain_network_result_is_counted_and_not_retried(tmp_path):
    import requests

    calls = []

    def post(*args, **kwargs):
        calls.append(1)
        raise requests.Timeout('synthetic exception containing a secret that must not be logged')

    journal = tmp_path / 'uncertain.jsonl'
    with pytest.raises(StudyError, match='incierto'):
        run_study(PLAN, journal, api_key='synthetic', approved=True, http_post=post)
    assert calls == [1]
    assert 'containing a secret' not in journal.read_text()
    assert 'network_unknown' in journal.read_text()


def test_changed_plan_cannot_expand_authorized_scope(tmp_path):
    changed = tmp_path / 'changed.json'
    changed.write_text(PLAN.read_text() + '\n')
    with pytest.raises(StudyError, match='plan aprobado'):
        run_study(changed, tmp_path / 'journal.jsonl', api_key='synthetic', approved=True)
