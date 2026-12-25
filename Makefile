PAYS ?= bj
VERSION ?= 2026.12.0
PYTHON ?= .venv/bin/python

.PHONY: env donnees essai python paquet-donnees js paquet-npm archives-npm demo-react tests archive nettoyer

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

js:  ## compiler le moteur en WebAssembly → bindings/js/core/adugbo.wasm
	PATH=$(HOME)/.cargo/bin:$$PATH cargo build --profile wasm --target wasm32-unknown-unknown -p adugbo-wasm
	cp target/wasm32-unknown-unknown/wasm/adugbo_wasm.wasm bindings/js/core/adugbo.wasm

paquet-npm:  ## data/build/npm/adugbo-$(PAYS)/ (paquet @atagba/adugbo-$(PAYS))
	node bindings/js/donnees/paquet_donnees.mjs data/build/$(PAYS)

archives-npm: js paquet-npm  ## data/build/npm/archives/*.tgz : les 4 paquets npm, prêts pour npm publish
	rm -rf data/build/npm/archives && mkdir -p data/build/npm/archives
	for p in core react adugbo; do (cd bindings/js/$$p && npm pack --pack-destination ../../../data/build/npm/archives); done
	cd data/build/npm/adugbo-$(PAYS) && npm pack --pack-destination ../archives
	ls -l data/build/npm/archives

demo-react:  ## démonstration du formulaire sur http://localhost:8765/ (après make js et make donnees)
	cd bindings/js && npm install --no-audit --no-fund && node react/demo/construire.mjs --servir

tests:  ## pipeline (Python), moteur (Rust), paquets Python et JavaScript
	$(PYTHON) -m pytest
	PATH=$(HOME)/.cargo/bin:$$PATH PYO3_PYTHON=$(CURDIR)/$(PYTHON) cargo test --workspace
	$(PYTHON) -m pytest bindings/python/tests
	cd bindings/js && npm install --no-audit --no-fund --prefer-offline && node --test test/*.test.mjs

archive:  ## data/build/adugbo-$(PAYS)-$(VERSION).tar.gz, à joindre à la publication donnees-$(PAYS)-$(VERSION)
	tar -C data/build -czf data/build/adugbo-$(PAYS)-$(VERSION).tar.gz $(PAYS)

nettoyer:
	rm -rf data/build
