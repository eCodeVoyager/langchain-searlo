.PHONY: all format lint test tests integration_test integration_tests check_imports build

all: help

TEST_FILE ?= tests/unit_tests/

# Unit tests must not reach the network. On Windows asyncio needs a localhost
# socket pair, so allow only localhost there.
ifeq ($(OS),Windows_NT)
SOCKET_FLAGS = --allow-hosts=127.0.0.1,::1
else
SOCKET_FLAGS = --disable-socket --allow-unix-socket
endif
integration_test integration_tests: TEST_FILE = tests/integration_tests/

test tests:
	uv run --group test pytest $(SOCKET_FLAGS) $(TEST_FILE)

integration_test integration_tests:
	uv run --group test --group test_integration pytest $(TEST_FILE)

lint:
	uv run --all-groups ruff check .
	uv run --all-groups ruff format . --diff
	uv run --all-groups mypy langchain_searlo

format:
	uv run --all-groups ruff format .
	uv run --all-groups ruff check --fix .

check_imports:
	uv run python -c "import langchain_searlo"

build:
	uv build

help:
	@echo "make test | integration_tests | lint | format | check_imports | build"
