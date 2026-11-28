.PHONY: install install-dev check schema test lint format static run docker-up docker-down

PYTHON ?= python

install:
	$(PYTHON) -m pip install -r requirements.txt

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

check:
	$(PYTHON) manage.py check

schema:
	$(PYTHON) manage.py spectacular --validate --fail-on-warn

test:
	$(PYTHON) manage.py test --noinput

lint:
	$(PYTHON) -m ruff check .

format:
	$(PYTHON) -m ruff format .

static:
	$(PYTHON) manage.py collectstatic --noinput

run:
	$(PYTHON) manage.py runserver

docker-up:
	docker compose up --build

docker-down:
	docker compose down
