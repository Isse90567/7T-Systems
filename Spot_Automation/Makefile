UP := docker compose up -d --build
DOWN := docker compose down
PS := docker compose ps
MIGRATE := docker compose run --rm api alembic upgrade head
TEST := cd backend && pytest -q
LINT := cd backend && ruff check . && cd ../frontend && npm run lint
TYPECHECK := cd backend && mypy app && cd ../frontend && npm run typecheck

.PHONY: up down ps migrate test lint typecheck check
up:
	$(UP)
down:
	$(DOWN)
ps:
	$(PS)
migrate:
	$(MIGRATE)
test:
	$(TEST)
lint:
	$(LINT)
typecheck:
	$(TYPECHECK)
check: test lint typecheck
