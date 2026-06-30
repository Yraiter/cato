# epoch-service (Service A)

A small REST API that converts an ISO-8601 date into **Unix epoch seconds**.
Built with [FastAPI](https://fastapi.tiangolo.com/). All runtime settings (port,
host, endpoint paths) are driven by a config file and overridable via env vars.

## API

### `POST /epoch`

Request:

```http
POST /epoch
Content-Type: application/json

{ "date": "2026-06-15T10:00:00Z" }
```

Response `200 OK`:

```json
{ "epoch": 1781517600 }
```

Errors return a clear message with an appropriate status code:

| Status | When                                              | Body                                          |
| ------ | ------------------------------------------------- | --------------------------------------------- |
| `400`  | `date` is missing / body isn't valid JSON         | `{ "error": "Invalid request body. ..." }`    |
| `400`  | `date` is present but not a valid ISO-8601 string | `{ "error": "Invalid date format: '...' ..."}`|

Accepted date forms: any ISO-8601 string. A trailing `Z` (UTC) is supported, and
a naive datetime (no timezone) is assumed to be UTC.

### `GET /health`

Returns `{ "status": "ok" }` — used by Docker Compose / orchestrator probes.

## Configuration

Settings live in [`config.yaml`](config.yaml). Each value can be overridden with
an environment variable (resolution order: **env var > YAML > default**):

| YAML key           | Env var             | Default       | Description                  |
| ------------------ | ------------------- | ------------- | ---------------------------- |
| `server.host`      | `EPOCH_HOST`        | `0.0.0.0`     | Bind address                 |
| `server.port`      | `EPOCH_PORT`        | `8081`        | Listen port                  |
| `endpoints.epoch`  | `EPOCH_PATH`        | `/epoch`      | Conversion endpoint path     |
| `endpoints.health` | `EPOCH_HEALTH_PATH` | `/health`     | Health-check path            |

Point the service at a different config file with `EPOCH_CONFIG=/path/to.yaml`.

## Run locally

```bash
cd services/epoch-service
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app
```

Then:

```bash
curl -s -X POST http://localhost:8081/epoch \
  -H 'Content-Type: application/json' \
  -d '{"date":"2026-06-15T10:00:00Z"}'
# {"epoch":1781517600}
```

## Run with Docker

```bash
docker build -t epoch-service:local .
docker run --rm -p 8081:8081 epoch-service:local
```

## Test

```bash
pip install -r requirements-dev.txt
pytest
```

## Lint / format

```bash
ruff check .
black --check .
```
