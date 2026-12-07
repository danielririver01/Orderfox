"""La preparación local no debe poder apuntar a servicios ajenos o producción."""
from unittest.mock import Mock

import pytest

from scripts.marketplace.local_pilot import checked_url, verify


@pytest.mark.parametrize('url', [
    'postgresql://user:password@db.example.com/orderfox',
    'postgresql://user:password@localhost:5433/orderfox',
    'postgresql://user:password@localhost/other',
    'postgresql://user:password@localhost/orderfox?host=remote.example.com',
    'sqlite:///:memory:', 'mysql://localhost/orderfox',
    'postgresql+pg8000://localhost/orderfox',
])
def test_refuses_nonlocal_or_ambiguous_database(url):
    with pytest.raises(ValueError, match='local'):
        checked_url(url)


@pytest.mark.parametrize('host', ['localhost', '127.0.0.1', '[::1]'])
def test_accepts_only_named_local_project_database(host):
    url = checked_url(f'postgresql://local:secret@{host}:5432/orderfox')
    assert url.database == 'orderfox'
    assert url.port == 5432


@pytest.mark.parametrize('revision', ['de03a4b5c6d7', 'ef14b5c6d7e8', 'fa25c6d7e8f9', '0b36d7e8f9a0', '1c47e8f9a0b1', '2d58f9a0b1c2'])
def test_pilot_loader_accepts_known_compatible_additive_heads(revision):
    connection = Mock()
    identity, version = Mock(), Mock()
    identity.one.return_value = ('orderfox', '127.0.0.1', 5432)
    version.scalars.return_value.all.return_value = [revision]
    connection.execute.side_effect = [identity, version]
    assert verify(connection) == revision


@pytest.mark.parametrize('revisions', [['unknown'], ['de03a4b5c6d7', 'ef14b5c6d7e8'], []])
def test_unknown_or_multiple_heads_still_fail_closed(revisions):
    connection = Mock()
    identity, version = Mock(), Mock()
    identity.one.return_value = ('orderfox', '::1', 5432)
    version.scalars.return_value.all.return_value = revisions
    connection.execute.side_effect = [identity, version]
    with pytest.raises(ValueError, match='Revisión'):
        verify(connection)
