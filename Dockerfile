# Stage 1: build wheel
FROM python:3.12-slim AS builder
WORKDIR /build
RUN pip install --no-cache-dir hatchling
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip wheel --no-cache-dir --wheel-dir /wheels .

# Stage 2: runtime
FROM python:3.12-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/bash appuser
WORKDIR /app
COPY --from=builder /wheels /wheels
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir /wheels/*.whl \
    && mkdir -p /data && chown appuser:appuser /data
USER appuser
ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/data
EXPOSE 8000
VOLUME ["/data"]
ENTRYPOINT ["scrapper-agent"]
CMD ["mcp", "--transport", "sse", "--host", "0.0.0.0", "--port", "8000"]
