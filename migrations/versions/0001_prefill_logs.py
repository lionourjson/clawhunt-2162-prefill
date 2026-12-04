"""Create private prefill audit records."""
from alembic import op
import sqlalchemy as sa

revision = "0001_prefill_logs"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("prefill_logs",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("org_id", sa.Uuid(), nullable=False),
        sa.Column("site_id", sa.Uuid(), nullable=False),
        sa.Column("mini_user_id", sa.Uuid(), nullable=False),
        sa.Column("input_text_sha256", sa.String(64), nullable=False),
        sa.Column("model_name", sa.String(128), nullable=False),
        sa.Column("elapsed_ms", sa.Integer(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("degraded", sa.Boolean(), nullable=False),
        sa.Column("adopted", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_prefill_logs_mini_user_id", "prefill_logs", ["mini_user_id"])

def downgrade():
    op.drop_index("ix_prefill_logs_mini_user_id", table_name="prefill_logs")
    op.drop_table("prefill_logs")
