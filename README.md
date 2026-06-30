# Epoch + Now-Time Monorepo

A small two-service monorepo with a single-command local environment and a
GitHub Actions CI pipeline.

| Service | Tech | Endpoint | Port | Description |
| ------- | ---- | -------- | ---- | ----------- |
| **epoch-service** (Service A) | Python · FastAPI | `POST /epoch` | `8081` | Converts an ISO-8601 date to Unix epoch seconds |
| **now-time-service** (Service B) | Java 21 · Spring Boot | `GET /now` | `8080` | Returns the current time, fetching the epoch from Service A |

`now-time-service` calls `epoch-service` for the conversion, so the two
demonstrate real service-to-service communication.

```
GET /now  ──▶  now-time-service ──POST /epoch──▶  epoch-service
                     │                                  │
              {"message":"now is 1781517600"}     {"epoch":1781517600}
```

---

## Repository structure

```
.
├── docker-compose.yml          # Runs both services together (single command)
├── Makefile                    # Convenience targets (make help)
├── .github/workflows/ci.yml    # CI: format, test, build, simulated publish
├── services/
│   ├── epoch-service/          # Service A — Python / FastAPI
│   │   ├── app/                #   main.py, config.py, __main__.py
│   │   ├── config.yaml         #   port / host / endpoint paths
│   │   ├── tests/              #   pytest unit/contract tests
│   │   ├── requirements*.txt
│   │   ├── pyproject.toml       #   ruff / black / pytest config
│   │   ├── Dockerfile
│   │   └── README.md
│   └── now-time-service/       # Service B — Java 21 / Spring Boot (+ Gradle wrapper)
│       ├── src/                #   application + test sources
│       ├── build.gradle        #   Spring Boot + Spotless formatting
│       ├── gradlew             #   committed wrapper (no local Gradle needed)
│       ├── Dockerfile
│       └── README.md
└── tests/
    └── integration/            # Cross-service integration tests (stdlib only)
        └── test_integration.py
```

---

## Prerequisites

- **Docker** with **Compose v2** (`docker compose ...`) — the only thing needed
  to build and run everything.
- **Python 3** — only to launch the integration tests from the host (they use
  the standard library, no packages to install).
- **GNU Make** *(optional)* — for the convenience targets below.

No local Java, Gradle, or Python package installs are required: each language
toolchain runs inside a container (and Service B ships a Gradle wrapper).

---

## How to run the services

### Single command (recommended)

```bash
make up           # builds both images and starts the stack in the background
# ...or without make:
docker compose up --build
```

Then:

```bash
curl http://localhost:8080/now
# {"message":"now is 1781517600"}

curl -X POST http://localhost:8081/epoch \
  -H 'Content-Type: application/json' \
  -d '{"date":"2026-06-15T10:00:00Z"}'
# {"epoch":1781517600}
```

Stop everything:

```bash
make down         # or: docker compose down -v
```

Service-to-service wiring works out of the box: Compose injects
`EPOCH_BASEURL=http://epoch-service:8081` into now-time-service, and
now-time-service waits for epoch-service's healthcheck before starting.

Each service can also be run on its own — see
[services/epoch-service/README.md](services/epoch-service/README.md) and
[services/now-time-service/README.md](services/now-time-service/README.md).

---

## How to run the tests

| Command | What it does |
| ------- | ------------ |
| `make test` | Unit tests for both services **+** integration tests |
| `make test-unit` | Unit tests for both services |
| `make test-epoch` | epoch-service unit tests (pytest, in a container) |
| `make test-now` | now-time-service unit tests (`./gradlew test`, in a container) |
| `make test-integration` | Brings the stack up and runs the cross-service tests |

The **integration tests** ([tests/integration/test_integration.py](tests/integration/test_integration.py))
validate that `GET /now` on Service B genuinely round-trips through Service A.
With the stack already running you can invoke them directly:

```bash
python3 tests/integration/test_integration.py
```

They honor `NOW_URL` / `EPOCH_URL` env vars if you need non-default hosts/ports.

---

## How to run the CI pipeline locally

The CI steps map directly onto Make targets, so you can reproduce them locally:

| CI step | Local equivalent |
| ------- | ---------------- |
| Verify formatting | `make fmt-check` (auto-fix with `make fmt`) |
| Run tests | `make test-unit` |
| Build affected services | `make build` |
| Integration tests | `make test-integration` |

The pipeline itself ([.github/workflows/ci.yml](.github/workflows/ci.yml)) is
described next.

---

## CI pipeline

GitHub Actions, triggered on **pull requests** and **pushes to `main`**.

1. **`changes`** — uses [`dorny/paths-filter`](https://github.com/dorny/paths-filter)
   to detect which services are *affected*. Changes under `services/epoch-service/**`
   affect Service A, `services/now-time-service/**` affect Service B, and changes
   to shared files (CI, `docker-compose.yml`, integration tests) affect both.

**On every pull request** (only for affected services):

2. **`epoch-service`** — verify formatting (`ruff` + `black`), run `pytest`,
   build the image with [`docker/build-push-action`](https://github.com/docker/build-push-action) (`push: false`).
3. **`now-time-service`** — verify formatting (`./gradlew spotlessCheck`), run
   `./gradlew test`, build the image with `docker/build-push-action` (`push: false`).
4. **`integration`** — `docker compose up --build` and run the integration tests.

**On every push to `main`** (only for affected services):

5. **`publish`** — **generate tags** with
   [`docker/metadata-action`](https://github.com/docker/metadata-action)
   (`:latest`, `:<short-sha>`, `:<date>-<short-sha>`), build with
   `docker/build-push-action`, and **simulate publishing** to a registry:
   `push: false`, and the `docker push` commands are printed (not executed) since
   no real registry is required per the assignment. Flipping `push: true` and
   adding a `docker/login-action` step is all that's needed for a real publish.

---

## Assumptions & design decisions

- **Language for Service A:** Python + FastAPI — minimal boilerplate, easy to
  containerize, and clear request validation. Service B is the provided Java /
  Spring Boot app, kept intact.
- **Config-driven Service A:** host, port and endpoint paths come from
  [`config.yaml`](services/epoch-service/config.yaml), each overridable by an
  environment variable (env > YAML > default) — convenient for containers/CI.
- **Default ports:** epoch-service defaults to **8081** to match Service B's
  default `EPOCH_BASEURL`, so the two line up with zero extra wiring.
- **Error handling:** invalid/missing dates return **HTTP 400** with a clear
  `{"error": "..."}` message (FastAPI's default 422 is converted to 400 for a
  consistent contract).
- **Orchestration:** Docker Compose, with a healthcheck on epoch-service and a
  `depends_on: condition: service_healthy` gate so `/now` works on first call.
- **Toolchain-free host:** all builds/tests run in containers and Service B
  carries a committed **Gradle wrapper**, so the repo is self-contained — no
  local Java/Gradle/PyPI setup needed.
- **Formatting is enforced**, not just suggested: `ruff`/`black` for Python and
  Spotless (google-java-format, AOSP profile) for Java, checked in CI.
- **Affected-only CI:** PRs and publishes only touch services that actually
  changed — the monorepo scales without rebuilding everything every time.
- **Simulated publish:** image tags are generated and the push is echoed rather
  than executed, as the assignment does not require a real registry.
