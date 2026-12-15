.DEFAULT_GOAL := check
PYTHON ?= $(shell command -v python3.13 || command -v python3.11 || command -v python3)
export PYTHONPATH := $(CURDIR)/src
export PYTHONDONTWRITEBYTECODE := 1
DIST_DIR ?= $(HOME)/construction_side/calendar-slot-sync/dist
.PHONY: install check test build run version release release-push package-release
install:
	uv sync --frozen
check:
	$(PYTHON) scripts/check.py
	$(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) -m calendar_slot_sync demo --json
	git diff --check
	git diff --cached --check
test:
	$(PYTHON) -m unittest discover -s tests -v
build:
	uv build --out-dir "$(DIST_DIR)"
package-release: build
	$(PYTHON) scripts/package.py "$(DIST_DIR)"
run:
	$(PYTHON) -m calendar_slot_sync $(ARGS)
version:
	$(PYTHON) -m calendar_slot_sync --version
release:
	$(PYTHON) scripts/release.py
release-push:
	$(PYTHON) scripts/release.py --push
