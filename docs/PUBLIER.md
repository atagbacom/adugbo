# Publier

Tout part d'une **release GitHub**. Le fichier `.github/workflows/publier.yml`
construit les paquets et les envoie, après approbation dans l'onglet Actions
(environnement `pypi` pour le moteur, `pypi-donnees` pour les données). Il n'y a aucun jeton : PyPI fait confiance au dépôt
`atagbacom/adugbo` (« trusted publishing »).

| Release | Ce qui part | Avant |
|---|---|---|
| `v0.2.0` | `atagba-adugbo` 0.2.0 : roues Linux (x86_64, aarch64), macOS, Windows, et les sources | la version de `Cargo.toml` et des `package.json` doit être 0.2.0 |
| `donnees-bj-2027.01.0` | `atagba-adugbo-bj` 2027.01.0 | joindre `adugbo-bj-2027.01.0.tar.gz` (`make archive`) |

Déjà publiés : `atagba-adugbo` 0.1.0 et `atagba-adugbo-bj` 2026.12.0 (25 décembre 2026).

**Toujours le moteur avant les données.** Les données au format X.Y.Z ne se lisent
qu'avec le moteur X.Y ou plus récent ; le paquet de données l'exige
(`Requires-Dist: atagba-adugbo>=X.Y`, `peerDependencies`). Les données 2027.01.0
sont au format 0.2.0 (villages sans position) : publier d'abord `v0.2.0`, sinon
`pip install "atagba-adugbo[bj]"` ne trouve pas de moteur compatible.

Une release de données sert aussi à la CI : les tests des cas partagés
téléchargent la plus récente.

## Comptes

| Registre | Compte | Configuration |
|---|---|---|
| PyPI | `atagba`, plus un compte perso en second propriétaire | publication de confiance : propriétaire `atagbacom`, dépôt `adugbo`, fichier `publier.yml`, environnement `pypi` pour `atagba-adugbo`, `pypi-donnees` pour `atagba-adugbo-bj` (PyPI refuse deux publications en attente identiques) |
| npm | organisation `atagba` (double authentification) | première version publiée à la main (voir plus bas), puis publication de confiance pour chacun des 4 paquets : propriétaire `atagbacom`, dépôt `adugbo`, fichier `publier.yml`, environnement `npm` |
| crates.io | connexion avec `atagbacom` | à faire (`adugbo`) |

Les mêmes releases publient sur npm : `v<version>` envoie `@atagba/adugbo-core`,
`@atagba/adugbo-react` et `@atagba/adugbo` (leur `package.json` doit dire la même
version que le tag), `donnees-bj-<version>` envoie `@atagba/adugbo-bj`. Une version
déjà présente sur npm est sautée.

## Première publication npm

npm ne permet de déclarer la publication de confiance que pour un paquet qui existe.
La toute première version part donc de ta machine :

```sh
make archives-npm                      # data/build/npm/archives/*.tgz
npm login                              # compte avec accès à l'organisation atagba
cd data/build/npm/archives
npm publish atagba-adugbo-core-0.2.0.tgz --access public
npm publish atagba-adugbo-bj-2027.01.0.tgz --access public
npm publish atagba-adugbo-react-0.2.0.tgz --access public
npm publish atagba-adugbo-0.2.0.tgz --access public
```

Ensuite, sur npmjs.com, pour chacun des 4 paquets : Settings → Trusted Publisher →
GitHub Actions, avec `atagbacom`, `adugbo`, `publier.yml`, environnement `npm`. Puis,
toujours dans Settings, « Require two-factor authentication and disallow tokens ».

Python 3.10 minimum : la 3.9 n'est plus maintenue depuis octobre 2025 et
n'existe plus sur les machines Ubuntu récentes de GitHub.

## Nouvelle version

1. Moteur : changer `version` dans `Cargo.toml` et dans les trois `package.json`
   de `bindings/js` (`core`, `react`, `adugbo`), committer, puis créer la release
   `v<version>`. Si le format des données change (`VERSION_FORMAT` dans
   `export.py`, `FORMAT` dans `core/src/lib.rs`), publier ce moteur avant les données.
2. Données : `make donnees` avec la nouvelle `VERSION`, `make archive`, puis
   créer la release `donnees-bj-<version>` avec l'archive jointe.
3. Approuver la publication dans Actions.

Un numéro publié sur PyPI ne peut jamais être réutilisé, même après suppression.
