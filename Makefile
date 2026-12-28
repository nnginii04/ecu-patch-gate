# macOS 기본 make(3.81)와 Apple clang, Linux gcc/clang에서 같이 쓴다.
PYTHON ?= python3
CC     ?= cc
CFLAGS ?= -O1 -g

VENV := .venv
PY   := $(VENV)/bin/python
LIB  := build/libecu.so
SRCS := $(wildcard firmware/src/app/*.c) sim/host_hal.c
HDRS := $(wildcard firmware/hal/*.h firmware/src/app/*.h)

.PHONY: build test trace clean

build: $(LIB)

$(LIB): $(SRCS) $(HDRS) Makefile
	mkdir -p build
	$(CC) -std=c11 -Wall -Wextra -Werror $(CFLAGS) -fPIC -shared \
		-Ifirmware/hal -Ifirmware/src/app $(SRCS) -o $@

$(VENV)/.installed: pyproject.toml
	@$(PYTHON) -c 'import sys; sys.exit(sys.version_info < (3, 11))' || \
		{ echo "Python 3.11 이상이 필요합니다. 예: make test PYTHON=python3.13"; exit 1; }
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -q -e .
	touch $@

test: build $(VENV)/.installed
	$(PY) -m pytest

# 첫 시나리오의 트레이스를 JSONL로 출력한다.
trace: build $(VENV)/.installed
	@$(PY) -m sim.runner scenarios/public/SCN-TS-001.yaml

clean:
	rm -rf build
