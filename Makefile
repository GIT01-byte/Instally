.PHONY: test lint format

test:
	poetry run pytest -q

lint:
	poetry run ruff check src/app tests

format:
	poetry run black src/app tests
	poetry run isort src/app tests
