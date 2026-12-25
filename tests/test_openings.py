from datetime import date
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.importer import import_pgn, three_months_ago
from app.models import Game
from app.openings import opening_tree, parse_prefix

FIXTURE = Path("tests/fixtures/synthetic_games.pgn")
USERNAME = "syntheticcoach"


def make_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_three_month_default_clamps_end_of_month():
    assert three_months_ago(date(2026, 5, 31)) == date(2026, 2, 28)


def test_import_filters_player_and_reports_duplicate_and_skipped_games(caplog):
    engine, session = make_session()
    try:
        first = import_pgn(session, FIXTURE, date(2026, 10, 1), date(2026, 10, 8), USERNAME)
        again = import_pgn(session, FIXTURE, date(2026, 10, 1), date(2026, 10, 8), USERNAME)
        assert first == {"imported": 4, "duplicates": 0, "skipped": 4}
        assert again == {"imported": 0, "duplicates": 4, "skipped": 4}
        games = session.query(Game).order_by(Game.played_on).all()
        assert len(games) == 4
        assert [game.played_on for game in games] == [date(2026, 10, day) for day in range(1, 5)]
        assert (games[0].player_color, games[0].player_result) == ("white", "win")
        assert (games[1].player_color, games[1].player_result) == ("black", "win")
        assert (games[2].player_color, games[2].player_result) == ("black", "draw")
        assert (games[3].player_color, games[3].player_result) == ("white", "loss")
        assert games[0].time_control == "600+5"
        assert games[0].player_rating == 1400
        assert games[1].player_rating == 1420
        assert games[2].time_control is None
        assert all(not hasattr(game, "white") and not hasattr(game, "black") for game in games)
        assert "pgn_game_skipped_malformed error_count=" in caplog.text
        assert "SyntheticOpponentG" not in caplog.text
        assert "Ke3" not in caplog.text
    finally:
        session.close()
        engine.dispose()


def test_opening_tree_filters_color_and_aggregates_player_results():
    engine, session = make_session()
    try:
        import_pgn(session, FIXTURE, date(2026, 10, 1), date(2026, 10, 8), USERNAME)
        tree = opening_tree(session, parse_prefix("e2e4,e7e5"))
        white_tree = opening_tree(session, parse_prefix("e2e4,e7e5"), "white")
        black_tree = opening_tree(session, parse_prefix("e2e4,e7e5"), "black")
        assert tree["games"] == 4
        assert tree["next_moves"] == [
            {"uci": "g1f3", "games": 4, "wins": 2, "draws": 1, "losses": 1}
        ]
        assert white_tree["games"] == 2
        assert white_tree["next_moves"][0]["wins"] == 1
        assert white_tree["next_moves"][0]["losses"] == 1
        assert black_tree["games"] == 2
        assert black_tree["next_moves"][0]["wins"] == 1
        assert black_tree["next_moves"][0]["draws"] == 1
    finally:
        session.close()
        engine.dispose()


def test_fingerprint_fallback_deduplicates_without_storing_headers(tmp_path):
    pgn = tmp_path / "fallback.pgn"
    pgn.write_text(
        '[Event "Live Chess"]\n[Date "2026.10.07"]\n[White "SyntheticCoach"]\n'
        '[Black "SyntheticOpponent"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n',
        encoding="utf-8",
    )
    engine, session = make_session()
    try:
        first = import_pgn(session, pgn, date(2026, 10, 7), date(2026, 10, 7), USERNAME)
        second = import_pgn(session, pgn, date(2026, 10, 7), date(2026, 10, 7), USERNAME)
        assert first == {"imported": 1, "duplicates": 0, "skipped": 0}
        assert second == {"imported": 0, "duplicates": 1, "skipped": 0}
        game = session.query(Game).one()
        assert game.chesscom_game_id is None
        assert game.dedup_key.startswith("fingerprint:")
    finally:
        session.close()
        engine.dispose()


def test_rejects_illegal_prefix():
    try:
        parse_prefix("e2e5")
        assert False, "expected invalid move to fail"
    except ValueError:
        pass
