"""Entry point: ``python -m app``.

Reads host/port from configuration and launches the ASGI server.
"""

import uvicorn

from .config import load_config


def main() -> None:
    config = load_config()
    uvicorn.run("app.main:app", host=config.host, port=config.port, log_level="info")


if __name__ == "__main__":
    main()
