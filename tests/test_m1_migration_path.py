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
    # Head tras M2 (VLZ-49): la serie M2/M2b/M2c/M2d cuelga de M1.
    assert scripts.get_heads() == ['6d4e5f6a7b8c']
