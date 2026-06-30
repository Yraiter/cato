"""Configuration loading for the Epoch Service.

Configuration is read from a YAML file (``config.yaml`` by default) and can be
overridden per-setting with environment variables, which is convenient for
containers and CI. Resolution order for each value: env var > YAML > built-in
default.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

# Default location of the YAML config, relative to the service root.
DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.yaml"


@dataclass(frozen=True)
class Config:
    """Runtime configuration for the service."""

    host: str
    port: int
    epoch_path: str
    health_path: str


def load_config(path: str | os.PathLike[str] | None = None) -> Config:
    """Load configuration from YAML, applying environment-variable overrides.

    Args:
        path: Optional explicit path to the YAML config. Falls back to the
            ``EPOCH_CONFIG`` env var, then to :data:`DEFAULT_CONFIG_PATH`.

    Returns:
        A fully-resolved, immutable :class:`Config`.
    """
    cfg_path = Path(path or os.environ.get("EPOCH_CONFIG", DEFAULT_CONFIG_PATH))

    data: dict = {}
    if cfg_path.is_file():
        data = yaml.safe_load(cfg_path.read_text()) or {}

    server = data.get("server", {})
    endpoints = data.get("endpoints", {})

    return Config(
        host=os.environ.get("EPOCH_HOST", server.get("host", "0.0.0.0")),
        port=int(os.environ.get("EPOCH_PORT", server.get("port", 8081))),
        epoch_path=os.environ.get("EPOCH_PATH", endpoints.get("epoch", "/epoch")),
        health_path=os.environ.get(
            "EPOCH_HEALTH_PATH", endpoints.get("health", "/health")
        ),
    )
