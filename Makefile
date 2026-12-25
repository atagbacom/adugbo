PAYS ?= bj
VERSION ?= 2026.12.0
PYTHON ?= .venv/bin/python

.PHONY: env donnees essai python paquet-donnees tests archive nettoyer

env:  ## environnement Python du pipeline
	python3 -m venv .venv
	$(PYTHON) -m pip install -r data/pipeline/requirements.txt

donnees:  ## fabriquer data/build/$(PAYS)/ et enregistrer les nouveaux codes
	PYTHONPATH=data/pipeline $(PYTHON) -m adugbo_pipeline construire --pays $(PAYS) --version $(VERSION)

essai:  ## fabriquer sans toucher au registre des codes
	PYTHONPATH=data/pipeline $(PYTHON) -m adugbo_pipeline construire --pays $(PAYS) --version $(VERSION) --sans-registre

python:  ## compiler et installer le paquet atagba-adugbo dans .venv (maturin)
	cd bindings/python && VIRTUAL_ENV=$(CURDIR)/.venv PATH=$(CURDIR)/.venv/bin:$(HOME)/.cargo/bin:$$PATH maturin develop --release

paquet-donnees:  ## data/build/paquets/atagba_adugbo_$(PAYS)-$(VERSION)-py3-none-any.whl
	$(PYTHON) bindings/python/donnees/paquet_donnees.py data/build/$(PAYS)

tests:  ## pipeline (Python), moteur (Rust) et paquet Python
	$(PYTHON) -m pytest
	PATH=$(HOME)/.cargo/bin:$$PATH PYO3_PYTHON=$(CURDIR)/$(PYTHON) cargo test --workspace
	$(PYTHON) -m pytest bindings/python/tests

archive:  ## data/build/adugbo-$(PAYS)-$(VERSION).tar.gz, à joindre à la publication donnees-$(PAYS)-$(VERSION)
	tar -C data/build -czf data/build/adugbo-$(PAYS)-$(VERSION).tar.gz $(PAYS)

nettoyer:
	rm -rf data/build
