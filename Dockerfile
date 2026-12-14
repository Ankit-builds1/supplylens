FROM ghcr.io/astral-sh/uv:0.11.12 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /study
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src src
RUN uv sync --frozen --no-dev
COPY fixtures fixtures
COPY configs configs
COPY data/samples data/samples
ENV MPLCONFIGDIR=/tmp/mpl
ENTRYPOINT ["/study/.venv/bin/supplylens","build","--out","/results"]
