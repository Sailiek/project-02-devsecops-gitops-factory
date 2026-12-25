"""FastAPI application entry point."""

import logging
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import engine, get_session
from app.logging_config import configure_logging
from app.openings import opening_tree, parse_prefix

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
app = FastAPI(title="Chess Opening API", version=settings.app_version)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [{"field": ".".join(str(part) for part in error["loc"]), "type": error["type"]} for error in exc.errors()]
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message": "Invalid request", "details": details}})


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    code = "validation_error" if exc.status_code == 422 else "request_error"
    return JSONResponse(status_code=exc.status_code, content={"error": {"code": code, "message": str(exc.detail)}})


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("internal_request_failed")
    return JSONResponse(status_code=500, content={"error": {"code": "internal_error", "message": "Request failed"}})


@app.get("/health/live")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def readiness(session: Session = Depends(get_session)) -> dict[str, str]:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning("database_readiness_failed")
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok"}


@app.get("/version")
def version() -> dict[str, str]:
    return {"version": settings.app_version}


@app.get("/openings")
def get_openings(
    moves: str = Query(default="", description="Comma-separated legal UCI moves"),
    color: Literal["white", "black"] | None = Query(default=None, description="Filter by configured player's color"),
    session: Session = Depends(get_session),
) -> dict:
    try:
        prefix = parse_prefix(moves)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return opening_tree(session, prefix, color)
