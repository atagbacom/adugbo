# Publier

Tout part d'une **release GitHub**. Le fichier `.github/workflows/publier.yml`
construit les paquets et les envoie, après approbation dans l'onglet Actions
(environnement `pypi` pour le moteur, `pypi-donnees` pour les données). Il n'y a aucun jeton : PyPI fait confiance au dépôt
`atagbacom/adugbo` (« trusted publishing »).

| Release | Ce qui part | Avant |
|---|---|---|
| `v0.1.0` | `atagba-adugbo` 0.1.0 : roues Linux (x86_64, aarch64), macOS (universel), Windows, et les sources | la version de `Cargo.toml` doit être 0.1.0 |
| `donnees-bj-2026.12.0` | `atagba-adugbo-bj` 2026.12.0 | joindre `adugbo-bj-2026.12.0.tar.gz` (`make archive`) |

Une release de données sert aussi à la CI : les tests des cas partagés
téléchargent la plus récente.

## Comptes

| Registre | Compte | Configuration |
|---|---|---|
| PyPI | `atagba`, plus un compte perso en second propriétaire | publication de confiance : propriétaire `atagbacom`, dépôt `adugbo`, fichier `publier.yml`, environnement `pypi` pour `atagba-adugbo`, `pypi-donnees` pour `atagba-adugbo-bj` (PyPI refuse deux publications en attente identiques) |
| npm | organisation `atagba` | à faire (`@atagba/adugbo-core`, `-bj`, `-react`, `adugbo`) |
| crates.io | connexion avec `atagbacom` | à faire (`adugbo`) |

Python 3.10 minimum : la 3.9 n'est plus maintenue depuis octobre 2025 et
n'existe plus sur les machines Ubuntu récentes de GitHub.

## Nouvelle version

1. Moteur : changer `version` dans `Cargo.toml`, committer, puis créer la release `v<version>`.
2. Données : `make donnees` avec la nouvelle `VERSION`, `make archive`, puis
   créer la release `donnees-bj-<version>` avec l'archive jointe.
3. Approuver la publication dans Actions.

Un numéro publié sur PyPI ne peut jamais être réutilisé, même après suppression.
