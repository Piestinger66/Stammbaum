"""empty families – Bestand aufräumen

Familien ohne Partner mit höchstens einem Kind entstanden, wenn der einzige Elternteil gelöscht
wurde. Seit Plan 5 löscht services/families.remove_empty_families sie gleich mit; diese
Migration räumt bereits vorhandene auf (gleiche Regel).

Revision ID: 6290a74c0837
Revises: 0131d6111079
Create Date: 2026-11-11 17:19:05.048130

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import stammbaum.db.types


# revision identifiers, used by Alembic.
revision: str = "6290a74c0837"
down_revision: Union[str, Sequence[str], None] = "0131d6111079"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Kind-Zuordnungen zuerst – nicht auf PRAGMA foreign_keys verlassen.
    empty = """
        SELECT f.id FROM family f
        WHERE f.partner1_id IS NULL AND f.partner2_id IS NULL
          AND (SELECT COUNT(*) FROM family_child c WHERE c.family_id = f.id) <= 1
    """
    op.execute(f"DELETE FROM family_child WHERE family_id IN ({empty})")
    op.execute(f"DELETE FROM family WHERE id IN ({empty})")


def downgrade() -> None:
    """Downgrade schema."""
    # Gelöschte leere Familien lassen sich nicht wiederherstellen (stecken in der Sicherung).
