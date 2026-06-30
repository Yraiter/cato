"""Epoch Service REST API.

Exposes ``POST /epoch`` which accepts an ISO-8601 date and returns the
corresponding Unix epoch (seconds). The endpoint path, port and host are all
driven by configuration (see :mod:`app.config`).
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.requests import Request

from . import __version__
from .config import load_config

config = load_config()

app = FastAPI(
    title="Epoch Service",
    version=__version__,
    description="Converts an ISO-8601 date into Unix epoch seconds.",
)


class EpochRequest(BaseModel):
    """Request body for the epoch endpoint."""

    date: str = Field(
        ...,
        description="ISO-8601 date/time, e.g. '2026-06-15T10:00:00Z'.",
        examples=["2026-06-15T10:00:00Z"],
    )


class EpochResponse(BaseModel):
    """Successful response body."""

    epoch: int = Field(..., description="Unix epoch in seconds.")


class ErrorResponse(BaseModel):
    """Error response body returned for all failures."""

    error: str


def _to_epoch_seconds(date_str: str) -> int:
    """Parse an ISO-8601 string into Unix epoch seconds (UTC).

    A trailing ``Z`` (Zulu/UTC) is accepted. Naive datetimes (without a
    timezone) are assumed to be UTC.

    Raises:
        ValueError: if the string is not a valid ISO-8601 date/time.
    """
    normalized = date_str.strip().replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return int(parsed.timestamp())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, _exc: RequestValidationError
) -> JSONResponse:
    """Return 400 (instead of FastAPI's default 422) with a clear message
    when the request body is missing or malformed."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": "Invalid request body. Expected JSON: "
            '{"date": "2026-06-15T10:00:00Z"}'
        },
    )


@app.post(
    config.epoch_path,
    response_model=EpochResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Convert an ISO-8601 date to Unix epoch seconds",
)
def to_epoch(req: EpochRequest) -> EpochResponse | JSONResponse:
    """Convert the supplied ISO-8601 ``date`` into Unix epoch seconds."""
    try:
        epoch = _to_epoch_seconds(req.date)
    except (ValueError, TypeError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": (
                    f"Invalid date format: '{req.date}'. "
                    "Expected ISO-8601, e.g. '2026-06-15T10:00:00Z'."
                )
            },
        )
    return EpochResponse(epoch=epoch)


@app.get(config.health_path, summary="Liveness/readiness probe")
def health() -> dict[str, str]:
    """Simple health check used by Docker Compose and orchestrators."""
    return {"status": "ok"}
