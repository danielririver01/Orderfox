"""La preparación local no debe poder apuntar a servicios ajenos o producción."""
import pytest

from scripts.marketplace.local_pilot import checked_url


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
