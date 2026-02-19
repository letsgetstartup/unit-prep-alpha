.PHONY: dev test lint format typecheck setup clean docker-build docker-up docker-down

setup:
	cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

dev:
	cd backend && ./scripts/dev.sh

test:
	cd backend && python -m pytest -q --tb=short

lint:
	cd backend && python -m ruff check app/ tests/

format:
	cd backend && python -m ruff format app/ tests/

typecheck:
	cd backend && python -m mypy app/ --ignore-missing-imports

smoke:
	cd backend && ./scripts/smoke_test.sh

docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete 2>/dev/null || true
	rm -f backend/app/unit_prep_alpha.db
