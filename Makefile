.PHONY: dev db migrate test api-only web
db:
	docker compose up -d --wait db
migrate: db
	cd backend && uv run alembic upgrade head
api-only:
	cd backend && uv run uvicorn app.main:app --reload --port 8000
web:
	cd frontend && npm run dev
dev: migrate
	$(MAKE) -j2 api-only web
test: migrate
	cd backend && uv run pytest -q
