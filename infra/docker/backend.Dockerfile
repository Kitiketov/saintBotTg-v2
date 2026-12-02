FROM ghcr.io/astral-sh/uv:0.13.12 AS uv
FROM python:3.13-slim AS base
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY pyproject.toml uv.lock ./

FROM base AS checks
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
COPY tests ./tests

FROM base AS runtime
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev \
    && groupadd --system santa \
    && useradd --system --gid santa santa
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
ENV PATH="/app/.venv/bin:${PATH}"
USER santa
EXPOSE 8000
CMD ["python", "src/run.py"]
