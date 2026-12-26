# Journal

## 26 décembre 2026 — format 0.2.0 et moteur 0.2.0

Les villages de la loi encore sans position ont `center: null`. Le moteur 0.1.0,
déjà publié, ne sait pas lire ces données : il attend toujours une position.
Pour qu'une installation ne casse jamais :

- le format des données passe à **0.2.0**. Une donnée au format X.Y.Z se lit avec
  le moteur X.Y ou plus récent (spec/FORMAT.md) ;
- le moteur refuse un format plus récent que lui, avec un message clair
  (« mettez à jour adugbo ») au lieu d'une erreur de lecture ;
- le paquet de données exige le bon moteur : `Requires-Dist: atagba-adugbo>=0.2`
  sur PyPI, `peerDependencies` `@atagba/adugbo-core >=0.2.0` sur npm ;
- le moteur et les paquets JavaScript passent en 0.2.0. Ordre de publication :
  `v0.2.0`, puis `donnees-bj-2027.01.0`.

Les README des paquets (PyPI, npm, données) sont maintenant complets par
eux-mêmes : installation, notions, référence de toutes les fonctions, licence.
Ils ne renvoient plus vers des fichiers du dépôt.

## 26 décembre 2026 — la loi fait la liste des villages (données 2027.01.0)

La liste annexée à la loi n° 2013-05 (5 290 villages et quartiers de ville,
`data/sources/bj/loi/`) a montré que nos 4 503 « villages » OSM n'en
contenaient qu'environ 2 700 ; les autres étaient des hameaux, des lieux-dits
ou des variantes. Décision : **la loi est la référence du niveau 4**.

| | 2026.12.0 | 2027.01.0 |
|---|---|---|
| Villages et quartiers actifs | 4 503, OSM, non vérifiés | **5 290**, loi, vérifiés |
| dont localisés | 4 503 | 2 877 : 2 659 par un point OSM, 218 par un lieu marquant |
| Lieux-dits | 8 692 | 10 536 (dont 2 140 anciens « villages » OSM hors loi) |
| Codes inactifs conservés | 0 | 2 418, dont 278 avec leur remplaçant |

- Un village de la loi reprend le code et la position d'un point OSM du même
  arrondissement (ressemblance ≥ 0,88), d'un autre arrondissement de la même
  commune s'il est à moins de 2 km (≥ 0,92), ou d'un hameau OSM (≥ 0,95). Le
  nom est celui de la loi, celui d'OSM passe en alias (167 cas listés « à
  vérifier » dans le rapport). Deux orthographes de même prononciation
  (clé phonétique, voir plus bas) comptent pour 0,96.
- Un village resté sans point prend la position d'un lieu marquant de son
  arrondissement qui porte son nom (« EPP de Bogo-Bogo », « Marché de
  Liboussou ») : 218 villages, chacun listé dans le rapport. Écoles, santé,
  marchés, culte, administrations ; les commerces sont écartés. Plusieurs
  repères à plus de 3 km les uns des autres : position non retenue.
- **Clé phonétique** (`phonetic_key`, spec/FONCTIONS.md) : « Koara-Tédji » =
  « Kouara Tédji », « Hinzoumè » = « Hinzounmè », « Widah » = « Ouidah ».
  Choisie sur les données : 104 des 222 couples loi / OSM rapprochés, une seule
  confusion entre deux villages d'un même arrondissement (Koumagou, Koumaagou).
  La recherche du moteur s'en sert : même prononciation = 0,86 (confiance
  haute), sous le nom exact et le début de nom. Rust et Python donnent la même
  clé sur les 14 511 noms et alias des données. « Godomey-Togoudo » (loi) = « Togoudo » (OSM) :
  le nom de l'arrondissement en préfixe est ignoré.
- Sans point fiable, un village est publié **sans position** (`center: null`) :
  trouvable par son nom et son arrondissement, ignoré par le GPS. Le format, le
  moteur et le registre l'acceptent désormais.
- Arrondissements, d'après la loi : Adohoun passe de Lokossa à Athiémé
  (BJ090601 → BJ090105), Tchoumi-Tchoumi de Boukoumbé à Natitingou
  (BJ020108 → BJ020609) ; « Natitingou IV » (geoBoundaries) est renommé
  Péporiyakou (son contour contient Toroubou, village de Péporiyakou), et
  « Dogbo » devient Tota.
- Le registre n'a reçu que des ajouts (3 205 codes, par rapport au registre
  publié avec 2026.12.0) ; une seconde fabrication donne les mêmes
  fichiers et aucun nouveau code.
- Cas partagés mis à jour : « Godomey-Togoudo », et le Togoudo de Gbéko (hors
  loi) remplacé par celui de Hékanmè (BJ030805013).

## 25 décembre 2026 — démarrage

- Projet sorti de `projets/nouveau` (notes du 11 décembre) vers `produits/adugbo`.
- Cadrage écrit dans [DECISIONS.md](DECISIONS.md), fonctions du moteur dans [../spec/FONCTIONS.md](../spec/FONCTIONS.md).
- Constats sur les sources :
  - geoBoundaries ADM3 : 546 arrondissements, mais **250 noms ont perdu leurs accents**, remplacés par « ? » (« Tangbo-Dj?vi? »).
  - OCHA : départements et communes avec P-codes, **sans accents** (« Oueme », « Akpo-Misserete »). Rien en dessous de la commune.
  - Wikidata : 554 arrondissements, dont 517 avec des coordonnées, et des noms accentués.
  - OSM (Geofabrik) : 3 384 `village`, 1 584 `quarter`/`neighbourhood`/`suburb`, 9 448 `hamlet`. Presque aucun contour d'arrondissement. L'extrait déborde sur le Togo, le Burkina Faso et le Nigeria.
  - `arrondissements_osm.json` (ancienne requête Overpass) contenait en réalité des communes (`admin_level=6`). Non utilisé.

## 25 décembre 2026 — première fabrication du Bénin (données 2026.12.0)

| Niveau | Effectif | Source |
|---|---|---|
| Départements | 12 | OCHA (accents repris d'OSM : Ouémé) |
| Communes | 77 | OCHA, noms accentués de Wikidata (Boukoumbé, Cobly, Akpro-Missérété…) |
| Arrondissements | 546 | geoBoundaries, rattachés aux communes par recouvrement |
| Villages et quartiers | 4 503 | OSM, non vérifiés (`verified: false`) |
| Lieux-dits | 8 692 | OSM (hameaux, agglomérations…) |

- **Noms abîmés : les 250 sont réparés.** 223 par correspondance exacte avec Wikidata (motif où « ? » = une ou deux lettres, ou numéro d'arrondissement), 19 par d'autres sources, signalés « à vérifier » dans le rapport (nom de la commune, Wikidata d'une autre commune, lieu OSM situé dans le contour, ressemblance confirmée par la position), et 8 à la main, chacun avec sa justification, dans `data/corrections/bj/noms.csv`.
- **Arrondissements numérotés** : noms Wikidata (« 2e arrondissement de Cotonou », « Natitingou I »). Les contours OCHA et geoBoundaries ne coïncident pas à l'est de Cotonou : le 2e arrondissement tombait dans Sèmè-Kpodji. Il est maintenant rattaché à la commune qui a ce numéro.
- **Fautes de geoBoundaries** (Tchaorou, Toucoutouna…) : le nom Wikidata est retenu, celui de geoBoundaries reste en alias. 16 cas listés dans le rapport.
- **Codes stables** : 5 049 codes inscrits au registre. Une deuxième fabrication n'en crée aucun nouveau.
- **Manques connus** :
  - 4 503 villages et quartiers contre 5 290 annoncés (issue #13) ;
  - seulement 77 quartiers à Cotonou ;
  - pas de population sous la commune (#11) ;
  - pas de catégories de communes ni de chefs-lieux (#12).

## 25 décembre 2026 — moteur Rust

- Crate `adugbo` (`core/`) : chargement, navigation, recherche, GPS, rattachement, adresses. Dépendances : `serde`, `serde_json`, `unicode-normalization`, `regex-lite`. Le point dans le polygone et la distance de Levenshtein sont écrits à la main.
- Sur le Bénin : chargement en environ 0,2 s, recherche en environ 2 ms (15 ms avant le calcul sur les octets), `locate` en moins de 0,3 ms.
- Les **23 cas partagés** passent. En CI, ils tourneront sur les données publiées (`donnees-bj-*`, archive `make archive`). Tant qu'il n'y a pas de publication, ils sont ignorés avec un avertissement.
- Essais de rattachement de lignes « façon Excel » : majuscules, absence d'accents, niveaux manquants, « Porto Novo » sans tiret, tous rattachés. Une ligne incohérente (Godomey placé dans Cotonou) est signalée et expliquée.

## 25 décembre 2026 — paquet Python

- `atagba-adugbo` (`bindings/python/`) : le moteur Rust compilé avec PyO3, en **une seule roue pour Python 3.10 et plus** (abi3, 0,7 Mo). Toutes les fonctions renvoient des dictionnaires et des listes. S'y ajoutent `Adugbo("bj")` (chargement depuis le paquet de données), `match_hierarchy` sur une liste ou un dictionnaire, l'export GeoJSON / GeoPandas, la commande `adugbo` (`search`, `locate`, `match` sur CSV ou XLSX) et l'accesseur pandas `df.adugbo`.
- `atagba-adugbo-bj` : les données en paquet séparé, versionné comme elles (`2026.12.0`), **0,5 Mo** compressé. La roue est écrite par un script sans dépendance (`bindings/python/donnees/paquet_donnees.py`), donc reproductible et sans téléchargement.
- 45 tests : le pays fictif Zédie, les 23 cas partagés sur le Bénin (mêmes réponses que le moteur Rust), la commande sur CSV à point-virgule et sur Excel, pandas et GeoPandas.
- À faire avant la publication sur PyPI : des roues `manylinux` (la roue construite ici exige glibc 2.34), macOS et Windows, construites en CI avec `maturin-action`.

## 25 décembre 2026 — paquets JavaScript

- **Le moteur en JSON** (`core/src/api.rs`) : un nom de fonction, des arguments nommés, une réponse. Le binding Python s'en sert pour mettre en forme ses réponses, le module WebAssembly pour tout, et le serveur HTTP (#24) le reprendra. Les trois langues ne peuvent donc pas diverger.
- **WebAssembly sans wasm-bindgen** : le module exporte six fonctions sur des entiers, et les textes passent par sa mémoire. Rien à installer à part la cible `wasm32-unknown-unknown` (environ 20 Mo, une fois). Le module fait **567 Ko, 213 Ko compressé**, et se compile en 15 s.
- Sur le Bénin, dans Node 20 : chargement en 0,2 s, `search` en 0,4 ms, `locate` en 0,14 ms.
- Trois paquets : `@atagba/adugbo-core` (moteur, types TypeScript), `@atagba/adugbo-bj` (données, 4,8 Mo, fabriqué par `make paquet-npm`), `@atagba/adugbo` (les deux, `await adugbo()`).
- 35 tests avec `node:test`, sans aucune dépendance : le pays fictif, les 23 cas partagés, le chargement par HTTP (comme dans un navigateur), et les trois paquets assemblés comme après `npm install`.
- Pas encore essayé dans un vrai navigateur ni avec un bundler (Vite, webpack). Ce sera fait avec le formulaire React (#22).

## 25 décembre 2026 — formulaire d'adresse React

- `@atagba/adugbo-react` : `<AdugboAddress />`, avec la recherche libre (homonymes distingués par leur chemin), les listes en cascade jusqu'au village, le bouton GPS, le point de repère et le téléphone vérifiés selon les règles du pays, et les erreurs en français. S'y ajoutent `useAdugbo(bj)` pour charger le moteur, `AdugboProvider`, et `useAdugboAddress` pour construire son propre affichage.
- Écrit sans JSX : rien à compiler. La logique (`etat.js`) ne dépend pas de React.
- **Niveau exigé par défaut : l'arrondissement**, pas le village. Il manque encore environ 800 villages et quartiers (#13), et un client ne doit pas rester bloqué parce que son village n'est pas dans la liste.
- Tests : 12 de plus (logique seule, puis composant dans happy-dom avec de vrais événements : listes, clavier, GPS accepté, refusé ou hors du pays, valeur contrôlée). React ne signale aucun avertissement.
- **Essai dans un vrai navigateur** : page de démonstration assemblée par esbuild et ouverte dans Firefox (sans fenêtre, capture d'écran). Le moteur, les données du Bénin et le formulaire fonctionnent.
- Corrigé en route : la lecture des fichiers dans Node (`node:fs/promises`) aurait été refusée par webpack 5. Le nom du module est maintenant caché aux bundlers.
- Dépendances de développement seulement (react, react-dom, happy-dom, esbuild : environ 8 Mo téléchargés). Node 20 au minimum, comme happy-dom ; Node 18 n'est plus maintenu.

