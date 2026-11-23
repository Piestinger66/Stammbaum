"""research tasks (Plan 20)

Revision ID: 7d2e4f1a9c35
Revises: 26a14c3d44a9
Create Date: 2026-11-23 17:00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7d2e4f1a9c35"
down_revision: Union[str, Sequence[str], None] = "26a14c3d44a9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "research_task",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("person_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("done", sa.Boolean(), server_default=sa.text("0"), nullable=False),
        sa.Column("done_at", sa.Date(), nullable=True),
        sa.Column("location", sa.String(length=300), nullable=True),
        sa.Column("priority", sa.String(length=10), server_default="normal", nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "priority IN ('high', 'normal', 'low')", name="research_task_priority"
        ),
        sa.ForeignKeyConstraint(["person_id"], ["person.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("research_task", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_research_task_person_id"), ["person_id"], unique=False
        )


def downgrade() -> None:
    op.drop_table("research_task")
