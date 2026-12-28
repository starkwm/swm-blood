BLOOD ?= blood

build:
	@$(BLOOD) build -o swm

check:
	@$(BLOOD) check

lint:
	@$(BLOOD) lint

test:
	@$(BLOOD) test

parity: build
	@BLOOD=$(BLOOD) python3 tools/compare.py

.DEFAULT_GOAL := build
.PHONY: build check lint test parity
