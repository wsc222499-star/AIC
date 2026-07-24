.PHONY: dev backend frontend test test-backend build up down

dev:
	docker compose up --build

backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend:
	cd frontend && npm run dev

test: test-backend build

test-backend:
	cd backend && pytest

build:
	cd frontend && npm run build

up:
	docker compose up --build -d

down:
	docker compose down

