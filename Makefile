PYTHON ?= python3

.PHONY: install test lint build clean

install:
	$(PYTHON) -m pip install -e '.[dev]'

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check src tests

build: clean
	$(PYTHON) -m build

clean:
	rm -rf dist build src/*.egg-info .pytest_cache .ruff_cache
