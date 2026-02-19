# ──────────────────────────────────────────────
# Multi-stage build for Lambda container image
# ──────────────────────────────────────────────

# Stage 1: Build dependencies
FROM python:3.12-slim AS builder

WORKDIR /build

# Install Poetry
RUN pip install --no-cache-dir poetry==1.8.3 && \
    poetry config virtualenvs.in-project true

COPY pyproject.toml poetry.lock ./
RUN poetry install --only=main --no-interaction --no-ansi

# Stage 2: Lambda runtime image
FROM public.ecr.aws/lambda/python:3.12

# Copy virtual environment from builder
COPY --from=builder /build/.venv/lib/python3.12/site-packages/ ${LAMBDA_TASK_ROOT}/

# Copy application code
COPY app/ ${LAMBDA_TASK_ROOT}/app/

# Lambda handler entrypoint
CMD ["app.main.handler"]

# ──────────────────────────────────────────────
# Build notes:
#   docker build -t serverless-api .
#   docker run -p 9000:8080 serverless-api
#   curl -X POST http://localhost:9000/2015-03-31/functions/function/invocations \
#        -d '{"httpMethod":"GET","path":"/health","headers":{}}'
# ──────────────────────────────────────────────
