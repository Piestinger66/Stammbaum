"""places as own entries (Plan 19)

Revision ID: 26a14c3d44a9
Revises: c3a7e5d2b918
Create Date: 2026-11-22 10:00:00

Aus den Ortstexten (Geburt, Tod, Heirat) werden Einträge der Tabelle `place`. Gleiche Namen
(ohne Groß-/Kleinschreibung, Leerraum vereinheitlicht) werden ein Ort mit der Schreibweise
des ersten Vorkommens. Rückwärts werden die Namen wieder als Text eingetragen.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "26a14c3d44a9"
down_revision: Union[str, Sequence[str], None] = "c3a7e5d2b918"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (Tabelle, alte Textspalte, neue Verweisspalte) – Reihenfolge bestimmt das „erste Vorkommen“
_COLUMNS = (
    ("person", "birth_place", "birth_place_id"),
    ("person", "death_place", "death_place_id"),
    ("family", "marriage_place", "marriage_place_id"),
)


def _normalize(text: str) -> str:
    # Gleiche Regel wie stammbaum.db.models.place_key (hier bewusst kopiert: Migrationen dürfen
    # sich nicht ändern, wenn sich der App-Code ändert).
    return " ".join(text.split())


def upgrade() -> None:
    op.create_table(
        "place",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("name_key", sa.String(length=200), nullable=False),
        sa.Column("parish", sa.String(length=200), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=True),
        sa.Column("longitude", sa.Double(), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.CheckConstraint("(latitude IS NULL) = (longitude IS NULL)", name="place_coordinates"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name_key"),
    )
    for table in ("person", "family"):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for owner, _old, new in _COLUMNS:
                if owner != table:
                    continue
                batch_op.add_column(sa.Column(new, sa.Integer(), nullable=True))
                batch_op.create_index(batch_op.f(f"ix_{table}_{new}"), [new], unique=False)
                batch_op.create_foreign_key(
                    batch_op.f(f"fk_{table}_{new}_place"), "place", [new], ["id"],
                    ondelete="RESTRICT",
                )  # fmt: skip

    connection = op.get_bind()
    place_ids: dict[str, int] = {}  # Schlüssel → id
    for table, old, new in _COLUMNS:
        rows = connection.execute(
            sa.text(f"SELECT id, {old} FROM {table} WHERE {old} IS NOT NULL ORDER BY id")
        ).fetchall()
        for row_id, text in rows:
            name = _normalize(text)[:200]
            if not name:
                continue
            key = name.casefold()
            if key not in place_ids:
                result = connection.execute(
                    sa.text("INSERT INTO place (name, name_key) VALUES (:name, :key)"),
                    {"name": name, "key": key},
                )
                place_ids[key] = result.lastrowid
            connection.execute(
                sa.text(f"UPDATE {table} SET {new} = :place WHERE id = :id"),
                {"place": place_ids[key], "id": row_id},
            )

    for table in ("person", "family"):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for owner, old, _new in _COLUMNS:
                if owner == table:
                    batch_op.drop_column(old)


def downgrade() -> None:
    for table in ("person", "family"):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for owner, old, _new in _COLUMNS:
                if owner == table:
                    batch_op.add_column(sa.Column(old, sa.String(length=200), nullable=True))

    connection = op.get_bind()
    for table, old, new in _COLUMNS:
        connection.execute(
            sa.text(
                f"UPDATE {table} SET {old} = (SELECT name FROM place WHERE place.id = {new}) "
                f"WHERE {new} IS NOT NULL"
            )
        )

    for table in ("person", "family"):
        with op.batch_alter_table(table, schema=None) as batch_op:
            for owner, _old, new in _COLUMNS:
                if owner != table:
                    continue
                batch_op.drop_constraint(batch_op.f(f"fk_{table}_{new}_place"), type_="foreignkey")
                batch_op.drop_index(batch_op.f(f"ix_{table}_{new}"))
                batch_op.drop_column(new)
    op.drop_table("place")
