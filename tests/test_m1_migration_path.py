"""El respaldo reportado como e1 no tiene la revisión f6 pendiente."""
from pathlib import Path

from alembic.script import ScriptDirectory

MIGRATIONS = str(Path(__file__).resolve().parents[1] / 'migrations')


def test_m1_path_from_reported_mirror_revision():
    scripts = ScriptDirectory(MIGRATIONS)
    assert scripts.get_revision('b8c9d0e1f2a3').down_revision == 'f6a7b8c9d0e1'
    assert scripts.get_revision('e1f2a3b4c5d6').down_revision == 'b8c9d0e1f2a3'
    revisions = list(scripts.iterate_revisions('2f01a1b2c3d4', 'e1f2a3b4c5d6'))
    assert [revision.revision for revision in reversed(revisions)] == [
        '9f0e1d2c3b4a', '2f01a1b2c3d4',
    ]
    # La radicación de soporte sigue a la auditoría marketplace sin abrir otra rama.
    assert scripts.get_revision('8f6a7b8c9d0e').down_revision == '7e5f6a7b8c9d'
    # El vínculo producto↔ítem continúa la cadena sin abrir una rama nueva.
    assert scripts.get_revision('9b8c9d0e1f2a').down_revision == '8f6a7b8c9d0e'
    assert scripts.get_revision('ab80d1e2f3a4').down_revision == '9b8c9d0e1f2a'
    assert scripts.get_revision('bc81e2f3a4b5').down_revision == 'ab80d1e2f3a4'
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
