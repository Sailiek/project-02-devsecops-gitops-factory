"""Opening tree aggregation."""

from collections import defaultdict

import chess
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Game


def parse_prefix(value: str) -> list[str]:
    if not value:
        return []
    tokens = value.split(",")
    if len(tokens) > 30 or any(not token for token in tokens):
        raise ValueError("moves must contain at most 30 comma-separated UCI moves")
    board = chess.Board()
    try:
        for token in tokens:
            board.push_uci(token)
    except ValueError as exc:
        raise ValueError("moves must be a legal UCI move sequence") from exc
    return tokens


def opening_tree(session: Session, prefix: list[str], color: str | None = None) -> dict:
    games = session.scalars(select(Game)).all()
    matching = [game for game in games if game.moves[: len(prefix)] == prefix]
    if color is not None:
        matching = [game for game in matching if game.player_color == color]
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"games": 0, "wins": 0, "draws": 0, "losses": 0})
    for game in matching:
        if len(game.moves) <= len(prefix):
            continue
        item = counts[game.moves[len(prefix)]]
        item["games"] += 1
        item[{"win": "wins", "draw": "draws", "loss": "losses"}[game.player_result]] += 1
    return {
        "prefix": prefix,
        "color": color,
        "games": len(matching),
        "next_moves": [
            {"uci": move, **counts[move]}
            for move in sorted(counts, key=lambda move: (-counts[move]["games"], move))
        ],
    }
