PAYS ?= bj
VERSION ?= 2026.12.0
PYTHON ?= .venv/bin/python

.PHONY: env donnees essai tests archive nettoyer

env:  ## environnement Python du pipeline
	python3 -m venv .venv
	$(PYTHON) -m pip install -r data/pipeline/requirements.txt

donnees:  ## fabriquer data/build/$(PAYS)/ et enregistrer les nouveaux codes
	PYTHONPATH=data/pipeline $(PYTHON) -m adugbo_pipeline construire --pays $(PAYS) --version $(VERSION)

essai:  ## fabriquer sans toucher au registre des codes
	PYTHONPATH=data/pipeline $(PYTHON) -m adugbo_pipeline construire --pays $(PAYS) --version $(VERSION) --sans-registre

tests:  ## pipeline (Python) et moteur (Rust)
	$(PYTHON) -m pytest
	cargo test

archive:  ## data/build/adugbo-$(PAYS)-$(VERSION).tar.gz, à joindre à la publication donnees-$(PAYS)-$(VERSION)
	tar -C data/build -czf data/build/adugbo-$(PAYS)-$(VERSION).tar.gz $(PAYS)

nettoyer:
	rm -rf data/build
