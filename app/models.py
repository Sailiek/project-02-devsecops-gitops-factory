"""Persistent game records used to build opening statistics."""

from datetime import date

from sqlalchemy import Date, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Game(Base):
    __tablename__ = "games"
    __table_args__ = (UniqueConstraint("dedup_key", name="uq_games_dedup_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    dedup_key: Mapped[str] = mapped_column(String(96), nullable=False)
    chesscom_game_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    played_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    moves: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    player_color: Mapped[str] = mapped_column(String(5), nullable=False, index=True)
    player_result: Mapped[str] = mapped_column(String(4), nullable=False)
    time_control: Mapped[str | None] = mapped_column(String(32), nullable=True)
    player_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
