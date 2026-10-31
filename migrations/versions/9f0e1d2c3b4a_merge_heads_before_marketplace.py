"""Unifica las ramas declaradas antes de M1, sin cambios de esquema.

La segunda revisión desciende de la primera: f6a7b8c9d0e1 ya es
antecesora de e1f2a3b4c5d6. No son dos revisiones independientes.

Revision ID: 9f0e1d2c3b4a
Revises: f6a7b8c9d0e1, e1f2a3b4c5d6
"""
revision = '9f0e1d2c3b4a'
down_revision = ('f6a7b8c9d0e1', 'e1f2a3b4c5d6')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
