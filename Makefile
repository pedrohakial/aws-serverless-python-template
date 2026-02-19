.DEFAULT_GOAL := help
SHELL         := /bin/bash
PROJECT       := aws-serverless-python-template

.PHONY: help install dev-install lint format typecheck test test-cov \
        docker-build docker-run clean tf-init tf-plan tf-apply \
        lambda-zip deploy-dev

# ──────────────────────────────────────────────
help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# ──────────────────────────────────────────────
# Dependencies
# ──────────────────────────────────────────────
install: ## Install production dependencies
	poetry install --only=main

dev-install: ## Install all dependencies (including dev)
	poetry install

# ──────────────────────────────────────────────
# Code Quality
# ──────────────────────────────────────────────
lint: ## Run ruff linter
	poetry run ruff check .

format: ## Format code with ruff
	poetry run ruff format .
	poetry run ruff check --fix .

typecheck: ## Run mypy type checker
	poetry run mypy app/

security: ## Run bandit security scanner
	poetry run bandit -r app/ -c pyproject.toml

check: lint typecheck security ## Run all quality checks

# ──────────────────────────────────────────────
# Tests
# ──────────────────────────────────────────────
test: ## Run unit tests
	poetry run pytest tests/unit/ -v

test-cov: ## Run tests with coverage report
	poetry run pytest tests/ \
		--cov=app \
		--cov-report=term-missing \
		--cov-report=html:htmlcov \
		--cov-fail-under=80 \
		-v
	@echo "\nOpen htmlcov/index.html for the full coverage report"

test-integration: ## Run integration tests (requires running services)
	poetry run pytest tests/integration/ -v -m integration

# ──────────────────────────────────────────────
# Docker
# ──────────────────────────────────────────────
docker-build: ## Build Docker image
	docker build -t $(PROJECT):latest .

docker-run: ## Run API locally via Docker (Lambda RIE)
	docker run --rm -p 9000:8080 \
		-e DATABASE_URL=sqlite+aiosqlite:///./test.db \
		-e SECRET_KEY=local-dev-secret \
		-e ENVIRONMENT=development \
		$(PROJECT):latest

docker-test-invoke: ## Test local Lambda invocation
	curl -s -X POST \
		http://localhost:9000/2015-03-31/functions/function/invocations \
		-H "Content-Type: application/json" \
		-d '{"version":"2.0","routeKey":"GET /health","rawPath":"/health","headers":{},"requestContext":{"http":{"method":"GET","path":"/health"}}}' | jq .

# ──────────────────────────────────────────────
# Local Development
# ──────────────────────────────────────────────
dev: ## Run FastAPI with hot reload (requires local Postgres)
	poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-compose: ## Start full stack with docker-compose
	docker-compose up -d

# ──────────────────────────────────────────────
# Terraform
# ──────────────────────────────────────────────
tf-init: ## Initialize Terraform
	cd terraform && terraform init

tf-plan: ## Terraform plan (dev environment)
	cd terraform && terraform plan \
		-var="environment=dev" \
		-var="db_password=$(DB_PASSWORD)" \
		-var="vpc_id=$(VPC_ID)" \
		-var="private_subnet_ids=$(SUBNET_IDS)"

tf-apply: ## Terraform apply (dev environment)
	cd terraform && terraform apply \
		-var="environment=dev" \
		-var="db_password=$(DB_PASSWORD)" \
		-var="vpc_id=$(VPC_ID)" \
		-var="private_subnet_ids=$(SUBNET_IDS)"

tf-destroy: ## Destroy dev infrastructure (CAREFUL!)
	cd terraform && terraform destroy \
		-var="environment=dev" \
		-var="db_password=$(DB_PASSWORD)" \
		-var="vpc_id=$(VPC_ID)" \
		-var="private_subnet_ids=$(SUBNET_IDS)"

# ──────────────────────────────────────────────
# Cleanup
# ──────────────────────────────────────────────
clean: ## Remove build artifacts
	rm -rf .venv dist/ build/ *.egg-info htmlcov/ .coverage .pytest_cache/ .mypy_cache/ .ruff_cache/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
