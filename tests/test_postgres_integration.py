"""Optional integration coverage against an explicitly configured test database."""

import os
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.db import Base
from app.importer import import_pgn
from app.models import Game
from app.openings import opening_tree

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.integration


@pytest.mark.skipif(not TEST_DATABASE_URL, reason="set TEST_DATABASE_URL to run PostgreSQL integration tests")
def test_postgresql_import_and_opening_aggregation():
    engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.execute(text("DELETE FROM games"))
        summary = import_pgn(session, Path("tests/fixtures/synthetic_games.pgn"), date(2026, 10, 1), date(2026, 10, 8), "syntheticcoach")
        assert summary == {"imported": 4, "duplicates": 0, "skipped": 4}
        repeated = import_pgn(session, Path("tests/fixtures/synthetic_games.pgn"), date(2026, 10, 1), date(2026, 10, 8), "syntheticcoach")
        assert repeated == {"imported": 0, "duplicates": 4, "skipped": 4}
        assert opening_tree(session, ["e2e4"], "black")["games"] == 2
        session.query(Game).delete()
        session.commit()
    Base.metadata.drop_all(engine)
