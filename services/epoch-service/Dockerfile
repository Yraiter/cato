FROM python:3.12-slim AS base

# Don't write .pyc files; flush stdout/stderr immediately (better container logs).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so this layer is cached unless requirements change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code and configuration.
COPY app ./app
COPY config.yaml .

# Run as a non-root user.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8081

CMD ["python", "-m", "app"]
