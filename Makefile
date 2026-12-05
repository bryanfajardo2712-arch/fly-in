
PYTHON = python3
MAP ?= maps/mapa1.txt

.PHONY: install run debug clean lint lint-strict test 

virtual:
	$(PYTHON) -m venv .venvfly
	@echo "Entorno creado. Actívalo ejecutando: source .venvfly/bin/activate"
install:
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) main.py $(MAP)

debug:
	$(PYTHON) -m pdb main.py $(MAP)

clean:
	find . -type d -name "__pycache__" -not -path "./.envfly/*" -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

test:
	$(PYTHON) - m pytest
