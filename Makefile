PYTHON ?= python3
INPUT ?= examples/server.conf
OUTPUT ?= out.yaml

.PHONY: install test run

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

run:
	PYTHONPATH=src $(PYTHON) -m confconv --output $(OUTPUT) < $(INPUT)
