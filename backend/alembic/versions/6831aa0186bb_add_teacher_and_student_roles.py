"""add teacher and student values to userrole enum

Revision ID: 6831aa0186bb
Revises: 1a9ab97c964a
Create Date: 2025-12-05 00:00:00.000000
"""

from alembic import op

# обязательно: revision должно совпадать с префиксом имени файла
revision = "6831aa0186bb"
down_revision = "1a9ab97c964a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Добавляем значения 'teacher' и 'student' в тип enum userrole (если ещё не существуют)."""
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'userrole' AND e.enumlabel = 'teacher'
            ) THEN
                ALTER TYPE userrole ADD VALUE 'teacher';
            END IF;
            IF NOT EXISTS (
                SELECT 1 FROM pg_type t
                JOIN pg_enum e ON t.oid = e.enumtypid
                WHERE t.typname = 'userrole' AND e.enumlabel = 'student'
            ) THEN
                ALTER TYPE userrole ADD VALUE 'student';
            END IF;
        END$$;
        """
    )


def downgrade() -> None:
    """no-op: удаление значений enum требует сложной процедуры"""
    pass
