"""Environment-based application settings."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql+psycopg://chess:chess@localhost:5432/chess_openings"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    pgn_default_path: str = "tests/fixtures/synthetic_games.pgn"
    chess_username: str = ""

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.getenv("DATABASE_URL", cls.database_url),
            app_version=os.getenv("APP_VERSION", cls.app_version),
            log_level=os.getenv("LOG_LEVEL", cls.log_level).upper(),
            pgn_default_path=os.getenv("PGN_DEFAULT_PATH", cls.pgn_default_path),
            chess_username=os.getenv("CHESS_USERNAME", cls.chess_username).strip(),
        )


settings = Settings.from_env()
