# Adugbo et Ona — décisions de cadrage

*Décisions prises le 25 décembre 2026, à partir des notes de `projets/nouveau/readme/readme.txt` (11 décembre 2026).*

## 1. L'idée

Récupérer le découpage administratif complet (départements, communes, arrondissements, villages et quartiers de ville) **avec la position GPS de la plus petite subdivision**, d'abord pour le Bénin, ensuite pour d'autres pays, et construire des outils utiles par-dessus.

Ce qui manque aujourd'hui : aucune source ouverte ne donne la hiérarchie complète du Bénin jusqu'au village, avec des coordonnées et des codes stables, prête à intégrer dans une application. geoBoundaries s'arrête aux arrondissements (546), OCHA aux communes (77), OSM a des villages mais sans rattachement officiel.

## 2. Les 15 outils envisagés

| # | Outil | Palier |
|---|---|---|
| 1 | Base de données de référence (CSV, GeoJSON, SQLite) | Open source |
| 2 | Paquets développeurs (npm, PyPI, Composer) | Open source |
| 3 | Composant de formulaire d'adresse (React, Vue, Flutter) | Open source |
| 4 | Point GPS → adresse administrative | Open source |
| 5 | Nettoyage de listes (noms de villages mal écrits) | Open source |
| 6 | Plateforme de correction collaborative | Libre non commercial |
| 7 | Générateur de cartes depuis Excel | Libre non commercial |
| 8 | Kit de collecte terrain (KoboToolbox, ODK) | Libre non commercial |
| 9 | Tableau de bord par commune | Libre non commercial |
| 10 | API d'adresse de livraison | Payant |
| 11 | Frais et zones de livraison | Payant |
| 12 | Sectorisation commerciale | Payant |
| 13 | Analyse de potentiel par zone | Payant |
| 14 | Mise à jour automatique après décret | Payant |
| 15 | Nettoyage et enrichissement de bases clients | Payant |

## 3. Regroupement : 8 produits distincts

| Groupe | Outils | Palier |
|---|---|---|
| A | 1 + 2 | Open source |
| B | 3 | Open source |
| C | 4 + 5 | Open source |
| D | 6 + 8 | Libre non commercial |
| E | 7 + 9 | Libre non commercial |
| F | 10 + 11 | Payant |
| G | 12 + 13 | Payant |
| H | 14 + 15 | Payant |

## 4. Les noms retenus

- **Adugbo** (yoruba *àdúgbò* : quartier, voisinage) : nom général de **tous les outils open source** (groupes A, B et C).
- **Ona** (yoruba *ọ̀nà* : chemin, la façon de faire) : **une seule plateforme** qui réunit tout le non commercial et tout le payant (groupes D à H).

Avant tout dépôt ou toute communication :
- [ ] faire confirmer le sens des deux mots par des locuteurs yoruba ;
- [ ] vérifier la disponibilité : noms de domaine, npm, PyPI, crates.io, Packagist, GitHub et marques (OAPI).

## 5. Appartenance à ATAGBA et nommage des paquets

Les paquets portent le nom d'ATAGBA. On écrit `atagba` en entier (pas `atg`) et le pays avec son code ISO à deux lettres (`bj`, `tg`, `ci`…).

| Écosystème | Tout | Moteur seul | Un pays | Composant |
|---|---|---|---|---|
| npm | `@atagba/adugbo` | `@atagba/adugbo-core` | `@atagba/adugbo-bj` | `@atagba/adugbo-react` |
| PyPI | `atagba-adugbo[all]` | `atagba-adugbo` | `atagba-adugbo[bj]` | — |
| Composer | `atagba/adugbo` | — | `atagba/adugbo-bj` | — |
| crates.io | `adugbo` | `adugbo` | — | — |
| Django | `django-adugbo` | — | — | — |

Écartés : `atg-adugbo@benin` (npm lit `@benin` comme une version) et `atg-adugbo/data` (sans `@`, npm cherche un dépôt GitHub).

Noms à réserver : l'organisation `@atagba` sur npm, `atagba` sur Packagist, `atagba-adugbo` sur PyPI et `adugbo` sur crates.io. Le dépôt GitHub sera `atagbacom/adugbo`.

## 6. Pourquoi séparer le moteur (core) des données

1. **La taille** : on n'installe que les pays utiles.
2. **Les mises à jour** : un nouveau découpage se publie sans toucher au code, et inversement.
3. **La liberté** : le moteur lit aussi des données venues d'ailleurs (fichier, URL, liste corrigée par une ONG).

## 7. Architecture

- **Un seul moteur, en Rust**, utilisé par toutes les langues, pour avoir les mêmes résultats partout.
  - Python : extension PyO3 (compilée avec maturin).
  - JavaScript : WebAssembly. Fonctionne dans Node et dans le navigateur, hors ligne.
  - PHP : PHP pur pour les fonctions simples ; le passage d'un point GPS à un lieu passe par le serveur HTTP.
- **`spec/`** : la référence commune (format des données et cas de test partagés). Chaque version de chaque langue doit passer les mêmes cas.
- **`data/`** : la fabrication des données, en Python.
- **`server/`** : un serveur HTTP en Rust (axum), en un seul binaire à lancer chez soi.
- **Ona** : un dépôt séparé, en Django avec GeoDjango et PostGIS, qui utilise `atagba-adugbo` comme n'importe quel client.
- **Les codes des lieux** : codes OCHA (P-codes) pour les départements et les communes. Pour les arrondissements et les villages, des codes ATAGBA qui ne changent jamais une fois attribués.

Ordre de développement : spec et données du Bénin → moteur Rust → Python → JavaScript et React → Django, serveur et PHP.

## 8. Ce qu'apporte chaque langue

| Version | Public | Apport propre |
|---|---|---|
| Rust | développeurs Rust, auto-hébergement | le moteur unique, plus `adugbo-server` |
| Python | data, recherche, ONG, pipeline ATAGBA | pandas (`df.adugbo.match`), GeoPandas, commande `adugbo match fichier.xlsx`, Jupyter |
| JavaScript | web, mobile, e-commerce | moteur hors ligne dans le navigateur, `<AdugboAddress />`, Leaflet et MapLibre, React Native |
| PHP | WordPress, WooCommerce, Laravel | plugin WooCommerce (adresse au modèle béninois), règles de validation Laravel, fonctionne sur hébergement mutualisé |
| Django | applications métier, Ona | modèles, `AdugboAddressField`, admin, `manage.py adugbo_load bj`, GeoDjango, DRF |

## 9. Fonctions du moteur

La liste complète, avec ce qui est prévu en version 1 et ce qui vient plus tard, se trouve dans [`spec/FONCTIONS.md`](../spec/FONCTIONS.md).

## 10. Licences

- **Code** : MIT ou Apache-2.0, au choix de l'utilisateur (l'usage habituel en Rust).
- **Données** : **ODbL 1.0**. Ce n'est pas un choix : les villages viennent d'OpenStreetMap, dont la licence ODbL impose que les bases dérivées soient partagées sous la même licence. Les autres sources demandent seulement d'être citées : geoBoundaries (CC BY 4.0) et OCHA (CC BY-IGO). Chacune est citée dans `data/SOURCES.md`.
- **GADM n'est pas utilisé** : sa licence interdit l'usage commercial.
- **Ona** : la licence reste à décider (AGPL pour la partie libre ?).

## 11. Lien avec les autres produits ATAGBA

- **relay** : situer une alerte (« accident à Godomey »).
- **Suite agricole** : rattacher une exploitation à son village.
- **Academy et CodeHub** : un vrai projet open source pour les apprenants (contributions, exercices sur des données réelles).
