.PHONY: install test lint format run docker-up docker-down

install:
	python -m pip install --upgrade pip
	python -m pip install -e .

test:
	pytest -q

lint:
	ruff check .
	black --check .

format:
	isort .
	black .

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

docker-up:
	docker compose up --build

docker-down:
	docker compose down
