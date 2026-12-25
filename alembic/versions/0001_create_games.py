"""Create the games table."""

from alembic import op
import sqlalchemy as sa

revision = "0001_create_games"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "games",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dedup_key", sa.String(length=96), nullable=False),
        sa.Column("chesscom_game_id", sa.String(length=32), nullable=True),
        sa.Column("played_on", sa.Date(), nullable=False),
        sa.Column("moves", sa.JSON(), nullable=False),
        sa.Column("player_color", sa.String(length=5), nullable=False),
        sa.Column("player_result", sa.String(length=4), nullable=False),
        sa.Column("time_control", sa.String(length=32), nullable=True),
        sa.Column("player_rating", sa.Integer(), nullable=True),
        sa.UniqueConstraint("dedup_key", name="uq_games_dedup_key"),
    )
    op.create_index("ix_games_played_on", "games", ["played_on"])
    op.create_index("ix_games_player_color", "games", ["player_color"])


def downgrade() -> None:
    op.drop_index("ix_games_player_color", table_name="games")
    op.drop_index("ix_games_played_on", table_name="games")
    op.drop_table("games")
