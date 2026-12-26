# Adugbo

Le découpage administratif complet, **jusqu'au village et au quartier**, avec les positions GPS, des codes stables et les différentes orthographes, prêt à intégrer dans n'importe quelle application.

*Àdúgbò* : le quartier, le voisinage (yoruba). Un projet open source d'[Àtagbà](https://atagba.com).

> **État.** Sur PyPI : `pip install "atagba-adugbo[bj]"`. Le Bénin compte 12 départements, 77 communes et 546 arrondissements, ainsi que les 5 290 villages et quartiers de la loi n° 2013-05. La version 2027.01.0 des données et le moteur 0.2.0 sont prêts à publier. Les paquets npm et le formulaire React sont faits et testés, mais pas encore publiés. Django et PHP suivent.

## Ce que fournit Adugbo

- **Une base de référence** : pays > département > commune > arrondissement > village ou quartier, avec les centres GPS, les contours jusqu'à l'arrondissement, la population et les noms alternatifs.
- **Un moteur unique, écrit en Rust** : navigation dans la hiérarchie, recherche tolérante aux fautes, passage d'un point GPS au lieu correspondant, rattachement de noms mal écrits, validation d'adresse. Voir [spec/FONCTIONS.md](spec/FONCTIONS.md).
- **Des paquets pour chaque écosystème** : Python, JavaScript (WebAssembly, utilisable hors ligne), PHP, Django, et un serveur HTTP à installer chez soi.

## Paquets

| Écosystème | Tout | Moteur seul | Bénin seul |
|---|---|---|---|
| npm | `@atagba/adugbo` | `@atagba/adugbo-core` | `@atagba/adugbo-bj` |
| PyPI | `pip install "atagba-adugbo[all]"` | `pip install atagba-adugbo` | `pip install "atagba-adugbo[bj]"` |
| Composer | `atagba/adugbo` | — | `atagba/adugbo-bj` |
| crates.io | `adugbo` | `adugbo` | — |
| Django | `django-adugbo` | — | — |

## Organisation du dépôt

```
spec/          la référence commune : format des données, fonctions, cas de test partagés
data/          la fabrication des données (Python) : sources → pipeline → build/
core/          le moteur Rust
bindings/      python/ (PyO3), js/ (WebAssembly, React) ; php/      (à venir)
server/        serveur HTTP en Rust (axum)                       (à venir)
integrations/  react/, django/                                   (à venir)
docs/          décisions et journal
```

## Fabriquer les données du Bénin

```bash
python3 -m venv .venv
.venv/bin/pip install -r data/pipeline/requirements.txt
# placer les sources dans data/sources/ (voir data/SOURCES.md)
make donnees PAYS=bj      # → data/build/bj/
make archive              # archive à joindre à la publication donnees-bj-<version>

.venv/bin/pip install maturin pandas openpyxl geopandas
make python               # compile le moteur et installe atagba-adugbo dans .venv
make paquet-donnees       # → data/build/paquets/atagba_adugbo_bj-<version>-py3-none-any.whl
rustup target add wasm32-unknown-unknown
make js                   # → bindings/js/core/adugbo.wasm
make paquet-npm           # → data/build/npm/adugbo-bj/ (paquet @atagba/adugbo-bj)
make demo-react           # formulaire d'adresse sur http://localhost:8765/
make tests                # pipeline, moteur, paquets Python et JavaScript
```

Les paquets sont décrits dans [bindings/python/README.md](bindings/python/README.md), [bindings/js/core/README.md](bindings/js/core/README.md) et [bindings/js/react/README.md](bindings/js/react/README.md).

Le pipeline produit dans `data/build/bj/` les fichiers `country.json`, `units.json`, `places.json`, `boundaries.geojson`, `bj.sqlite`, `metadata.json` et `RAPPORT.md` (le contrôle qualité : ce qui a été réparé, ce qui manque).

## Licences

- **Code** : au choix, [MIT](LICENSE-MIT) ou [Apache-2.0](LICENSE-APACHE).
- **Données** : [ODbL 1.0](data/LICENSE-ODbL.txt), parce qu'elles contiennent des données OpenStreetMap. Les sources et leurs attributions sont listées dans [data/SOURCES.md](data/SOURCES.md).

## Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md). Les décisions de cadrage sont dans [docs/DECISIONS.md](docs/DECISIONS.md).
