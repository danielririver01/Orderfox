"""El prototipo M2 no debe activarse en el producto ni ejecutarse fuera de CI."""
from types import SimpleNamespace

import pytest
import sqlalchemy as sa
from alembic.script import ScriptDirectory
from sqlalchemy.engine import make_url

from scripts.marketplace import m2_draft_schema as draft
from scripts.marketplace import test_m2_draft_postgis as rehearsal


def fake_op(url):
    bind = SimpleNamespace(engine=SimpleNamespace(url=make_url(url)),
                           dialect=SimpleNamespace(name='postgresql'))
    return SimpleNamespace(get_bind=lambda: bind)


@pytest.fixture
def enabled(monkeypatch, tmp_path):
    old = tmp_path / 'orderfox-old-app'
    old.mkdir()
    for key, value in {
        'CI': 'true', 'GITHUB_ACTIONS': 'true', 'M2_DRAFT_SYNTHETIC_ONLY': 'yes',
        'M1_FULL_RECOVERY_SYNTHETIC_ONLY': 'yes', 'RUNNER_TEMP': str(tmp_path), 'M1_OLD_APP_DIR': str(old),
        'M1_FULL_RECOVERY_SOURCE_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m1_test',
        'M1_FULL_RECOVERY_TARGET_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_full_restore_m1_test',
        'M2_DRAFT_DATABASE_URL': 'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m2_draft_test',
    }.items():
        monkeypatch.setenv(key, value)


def test_geometria_nullable_en_tienda_aunque_direccion_exija_ubicacion(monkeypatch):
    """GeoAlchemy2 muta el tipo: reutilizarlo propagaba NOT NULL a la tienda."""
    tables = {}
    metadata = sa.MetaData()

    class RecordingOp:
        def create_table(self, name, *items):
            tables[name] = sa.Table(name, metadata, *items)

        def add_column(self, name, column):
            if name not in tables:
                tables[name] = sa.Table(name, metadata)
            tables[name].append_column(column)

        def __getattr__(self, name):
            return lambda *args, **kwargs: None

    monkeypatch.setattr(draft, 'guard', lambda op: None)
    draft.upgrade(RecordingOp())
    assert tables['customer_addresses'].c.location.nullable is False
    assert tables['restaurants'].c.location.nullable is True
    assert tables['customer_addresses'].c.location.type is not tables['restaurants'].c.location.type


def test_prototipo_fuera_de_la_cadena_de_migraciones():
    scripts = ScriptDirectory(str(rehearsal.ROOT / 'migrations'))
    assert scripts.get_revision('cd92f3a4b5c6').down_revision == 'bc81e2f3a4b5'
    assert scripts.get_revision('de03a4b5c6d7').down_revision == 'cd92f3a4b5c6'
    assert scripts.get_revision('ef14b5c6d7e8').down_revision == 'de03a4b5c6d7'
    assert scripts.get_revision('fa25c6d7e8f9').down_revision == 'ef14b5c6d7e8'
    assert scripts.get_revision('0b36d7e8f9a0').down_revision == 'fa25c6d7e8f9'
    assert scripts.get_revision('1c47e8f9a0b1').down_revision == '0b36d7e8f9a0'
    assert scripts.get_revision('2d58f9a0b1c2').down_revision == '1c47e8f9a0b1'
    assert scripts.get_revision('3e69a0b1c2d3').down_revision == '2d58f9a0b1c2'
    assert scripts.get_revision('4f7ab1c2d3e4').down_revision == '3e69a0b1c2d3'
    assert scripts.get_revision('508bc2d3e4f5').down_revision == '4f7ab1c2d3e4'
    assert scripts.get_heads() == ['508bc2d3e4f5']
    assert draft.__file__.startswith(str(rehearsal.ROOT / 'scripts'))


@pytest.mark.parametrize('key', ['CI', 'GITHUB_ACTIONS', 'M2_DRAFT_SYNTHETIC_ONLY'])
def test_no_funciona_sin_guardas(enabled, monkeypatch, key):
    monkeypatch.delenv(key)
    monkeypatch.setattr(rehearsal, 'create_engine', lambda *args, **kw: pytest.fail('intentó conectar'))
    with pytest.raises(RuntimeError):
        rehearsal.run()
    with pytest.raises(RuntimeError):
        draft.guard(fake_op('postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m2_draft_test'))


@pytest.mark.parametrize('url', [
    'postgresql://orderfox:fake@remote:5432/orderfox_m2_draft_test',
    'postgresql://orderfox:fake@127.0.0.1:5432/production',
    'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_full_restore_m1_test',
    'postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m2_draft_test?host=remote',
    'postgresql://orderfox:fake@localhost:5432/orderfox_m2_draft_test',
])
def test_rechaza_destinos_no_permitidos(enabled, monkeypatch, url):
    monkeypatch.setenv('M2_DRAFT_DATABASE_URL', url)
    monkeypatch.setattr(rehearsal, 'create_engine', lambda *args, **kw: pytest.fail('intentó conectar'))
    with pytest.raises(ValueError):
        rehearsal.run()
    with pytest.raises(ValueError):
        draft.guard(fake_op(url))


def test_acepta_solo_destino_sintetico(enabled):
    source, target, _ = rehearsal.validate()
    assert source.database == 'orderfox_full_restore_m1_test'
    assert target.database == draft.DATABASE
    draft.guard(fake_op('postgresql://orderfox:fake@127.0.0.1:5432/orderfox_m2_draft_test'))
