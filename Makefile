# Monorepo task runner. Run `make` (or `make help`) to list targets.
#
# Everything that needs a language toolchain runs inside a container, so the
# only host requirements are Docker (with Compose v2) and Python 3 (stdlib only,
# for the integration tests).

COMPOSE       := docker compose
EPOCH_DIR     := services/epoch-service
NOW_DIR       := services/now-time-service
PY_IMAGE      := python:3.12-slim
JDK_IMAGE     := eclipse-temurin:21-jdk
PYTHON        ?= python3

.DEFAULT_GOAL := help

.PHONY: help up down build logs ps test test-unit test-epoch test-now \
        test-integration fmt fmt-check clean

help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "} {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Build images and start both services in the background
	$(COMPOSE) up --build -d
	@echo "epoch-service -> http://localhost:8081   now-time-service -> http://localhost:8080"

down: ## Stop and remove containers, networks and volumes
	$(COMPOSE) down -v

build: ## Build both service images
	$(COMPOSE) build

logs: ## Tail logs from both services
	$(COMPOSE) logs -f

ps: ## Show running services
	$(COMPOSE) ps

test: test-unit test-integration ## Run unit tests for both services + integration tests

test-unit: test-epoch test-now ## Run unit tests for both services

test-epoch: ## Run epoch-service (Python) unit tests in a container
	docker run --rm -v "$(CURDIR)/$(EPOCH_DIR)":/w -w /w $(PY_IMAGE) \
		bash -c "pip install -q -r requirements-dev.txt && pytest -q"

test-now: ## Run now-time-service (Java) unit tests via the Gradle wrapper
	docker run --rm -v "$(CURDIR)/$(NOW_DIR)":/src -w /src $(JDK_IMAGE) \
		./gradlew test --no-daemon

test-integration: ## Start the stack and run the cross-service integration tests
	$(COMPOSE) up --build -d
	$(PYTHON) tests/integration/test_integration.py

fmt: ## Auto-format both services
	docker run --rm -v "$(CURDIR)/$(EPOCH_DIR)":/w -w /w $(PY_IMAGE) \
		bash -c "pip install -q ruff==0.8.4 black==24.10.0 && ruff check --fix . && black ."
	docker run --rm -v "$(CURDIR)/$(NOW_DIR)":/src -w /src $(JDK_IMAGE) \
		./gradlew spotlessApply --no-daemon

fmt-check: ## Verify formatting for both services (used in CI)
	docker run --rm -v "$(CURDIR)/$(EPOCH_DIR)":/w -w /w $(PY_IMAGE) \
		bash -c "pip install -q ruff==0.8.4 black==24.10.0 && ruff check . && black --check ."
	docker run --rm -v "$(CURDIR)/$(NOW_DIR)":/src -w /src $(JDK_IMAGE) \
		./gradlew spotlessCheck --no-daemon

clean: ## Remove containers and local build artifacts
	-$(COMPOSE) down -v
	-rm -rf $(NOW_DIR)/build $(NOW_DIR)/.gradle
	-find $(EPOCH_DIR) -type d -name __pycache__ -prune -exec rm -rf {} +
	-rm -rf $(EPOCH_DIR)/.pytest_cache $(EPOCH_DIR)/.ruff_cache
