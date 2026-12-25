"""Import dated games from a local PGN file."""

import argparse
import hashlib
import json
import logging
import re
from contextlib import contextmanager
from calendar import monthrange
from datetime import date
from pathlib import Path

import chess.pgn
import chess
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.models import Game

logger = logging.getLogger(__name__)
VALID_RESULTS = {"1-0", "0-1", "1/2-1/2"}
CHESSCOM_GAME_URL = re.compile(
    r"^\s*(?:https?://)?(?:www\.)?chess\.com/game/(?P<kind>live|daily)/(?P<id>\d+)(?:[/?#].*)?\s*$",
    re.IGNORECASE,
)


def three_months_ago(today: date | None = None) -> date:
    today = today or date.today()
    month_index = today.year * 12 + today.month - 1 - 3
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    return date(year, month, min(today.day, monthrange(year, month)[1]))


def chesscom_game_id(headers: chess.pgn.Headers) -> str | None:
    match = CHESSCOM_GAME_URL.search(headers.get("Link", ""))
    if not match:
        return None
    return f"{match.group('kind').lower()}:{match.group('id')}"


@contextmanager
def _suppress_chess_parser_details():
    """Prevent python-chess from logging PGN lines and headers on parse errors."""
    parser_logger = logging.getLogger("chess.pgn")
    was_disabled = parser_logger.disabled
    parser_logger.disabled = True
    try:
        yield
    finally:
        parser_logger.disabled = was_disabled


def import_pgn(
    session: Session,
    path: Path,
    start_date: date,
    end_date: date,
    username: str | None = None,
) -> dict[str, int]:
    if start_date > end_date:
        raise ValueError("start date must be on or before end date")
    username = settings.chess_username if username is None else username.strip()
    if not username:
        raise ValueError("CHESS_USERNAME must be configured")
    imported = duplicates = skipped = 0
    with path.open("r", encoding="utf-8") as source, _suppress_chess_parser_details():
        while game := chess.pgn.read_game(source):
            if game.errors:
                logger.warning("pgn_game_skipped_malformed error_count=%d", len(game.errors))
                skipped += 1
                continue
            if not _is_standard_game(game):
                skipped += 1
                continue
            white = game.headers.get("White", "").strip().casefold() == username.casefold()
            black = game.headers.get("Black", "").strip().casefold() == username.casefold()
            if white == black:
                skipped += 1
                continue
            date_text = game.headers.get("UTCDate") or game.headers.get("Date", "")
            try:
                played_on = date.fromisoformat(date_text.replace(".", "-"))
            except ValueError:
                skipped += 1
                continue
            pgn_result = game.headers.get("Result", "*")
            if not start_date <= played_on <= end_date or pgn_result not in VALID_RESULTS:
                skipped += 1
                continue
            player_color = "white" if white else "black"
            player_result = _perspective_result(pgn_result, player_color)
            board = chess.Board()
            try:
                moves = []
                for move in game.mainline_moves():
                    if move not in board.legal_moves:
                        raise ValueError("illegal standard-chess move")
                    moves.append(move.uci())
                    board.push(move)
            except ValueError:
                skipped += 1
                continue

            stable_id = chesscom_game_id(game.headers)
            fingerprint = _fingerprint(game.headers, played_on, moves, player_color, player_result)
            dedup_key = f"chesscom:{stable_id}" if stable_id else f"fingerprint:{fingerprint}"
            rating_header = game.headers.get("WhiteElo" if white else "BlackElo", "")
            try:
                player_rating = int(rating_header) if rating_header.isdigit() else None
            except ValueError:
                player_rating = None
            time_control = game.headers.get("TimeControl", "").strip() or None
            values = {
                "dedup_key": dedup_key,
                "chesscom_game_id": stable_id,
                "played_on": played_on,
                "moves": moves,
                "player_color": player_color,
                "player_result": player_result,
                "time_control": time_control,
                "player_rating": player_rating,
            }
            if session.bind.dialect.name == "postgresql":
                statement = (
                    pg_insert(Game)
                    .values(**values)
                    .on_conflict_do_nothing(index_elements=["dedup_key"])
                    .returning(Game.id)
                )
                inserted_id = session.execute(statement).scalar_one_or_none()
                if inserted_id is not None:
                    imported += 1
                else:
                    duplicates += 1
            elif session.scalar(select(Game.id).where(Game.dedup_key == dedup_key)) is not None:
                duplicates += 1
            else:
                session.add(Game(**values))
                imported += 1
    session.commit()
    logger.info("pgn_import_completed")
    return {"imported": imported, "duplicates": duplicates, "skipped": skipped}


def _is_standard_game(game: chess.pgn.Game) -> bool:
    variant = game.headers.get("Variant", "Standard").strip().casefold()
    if variant not in {"", "standard", "chess"}:
        return False
    try:
        board = game.board()
    except (TypeError, ValueError):
        return False
    if type(board) is not chess.Board or board.chess960:
        return False
    headers = game.headers
    fen = headers.get("FEN")
    if headers.get("SetUp") == "1" and not fen:
        return False
    if fen:
        try:
            return board.fen() == chess.Board().fen()
        except ValueError:
            return False
    return True


def _perspective_result(result: str, player_color: str) -> str:
    if result == "1/2-1/2":
        return "draw"
    player_won = (result == "1-0") == (player_color == "white")
    return "win" if player_won else "loss"


def _fingerprint(
    headers: chess.pgn.Headers, played_on: date, moves: list[str], player_color: str, player_result: str
) -> str:
    identity = {
        "date": played_on.isoformat(),
        "moves": moves,
        "player_color": player_color,
        "player_result": player_result,
        "time_control": headers.get("TimeControl", ""),
    }
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Import games from a local PGN file")
    parser.add_argument("--pgn", type=Path, default=Path(settings.pgn_default_path))
    parser.add_argument("--from-date", type=date.fromisoformat, default=three_months_ago())
    parser.add_argument("--to-date", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    if not args.pgn.is_file():
        parser.error("PGN path must refer to a local file")
    with SessionLocal() as session:
        summary = import_pgn(session, args.pgn, args.from_date, args.to_date)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
