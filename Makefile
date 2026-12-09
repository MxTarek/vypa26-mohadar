# VYPa26 compiler. `make` prepares vypcomp. Tests use the local vypint jar.

ifeq ($(OS),Windows_NT)
PYTHON ?= python
else
PYTHON ?= python3
endif

MAIN_TARGET = vypcomp
JAR = vypint-1.0.jar

.PHONY: all test clean distclean help test-%

all: $(MAIN_TARGET)

$(MAIN_TARGET):
	chmod +x vypcomp

test: $(MAIN_TARGET)
	$(PYTHON) -m unittest discover compiler/tests
	$(PYTHON) tests/run_examples.py

test-%: $(MAIN_TARGET)
	$(PYTHON) tests/run_examples.py $*

clean:
	rm -rf build out.vc
	rm -rf compiler/__pycache__ compiler/tests/__pycache__

distclean: clean

help:
	@echo "Targets:"
	@echo "  all / make     - prepare vypcomp"
	@echo "  test           - unit tests, then official examples through vypcomp and vypint"
	@echo "  test-<name>    - one official example, such as test-example1"
	@echo "  clean          - remove out.vc and cached bytecode"
