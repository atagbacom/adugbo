# Fonctions du moteur Adugbo

C'est la référence commune à toutes les versions (Rust, Python, JavaScript, PHP). Une fonction porte le même nom partout, adapté seulement aux conventions de chaque langue.

Conventions communes :
- **les coordonnées s'écrivent dans l'ordre (latitude, longitude)** dans les appels, alors que les fichiers GeoJSON sont en [longitude, latitude] ;
- **`match` s'appelle `match_name` en Rust**, où `match` est un mot réservé ;
- **en JavaScript, les noms passent en camelCase** (`placesIn`, `matchHierarchy`, `withinRadius`) et les arguments facultatifs vont dans un objet (`search("godome", { level: 3 })`). Les objets renvoyés gardent les clés du format de données (`has_boundary`, `replaced_by`) ;
- **le moteur s'appelle aussi en JSON** (`adugbo::api::call`) : le nom de la fonction ci-dessous et ses arguments nommés (`{"text": "godome", "level": 3}`). C'est ce qu'utilisent le module WebAssembly et le serveur HTTP. Les réponses ont la même forme dans toutes les langues.

État dans le moteur Rust : toutes les fonctions V1 des sections 1 à 9 sont faites. Les statistiques et les exports (sections 10 et 11) suivront avec les paquets.

**V1** = première version publiée. **Plus tard** = prévu ensuite.

## 1. Chargement des données
| Fonction | Rôle | Version |
|---|---|---|
| `load(pays)` | charger un pays installé (`"bj"`) | V1 |
| `load_file(chemin)` / `load_url(url)` | charger des données venant d'ailleurs | V1 |
| `countries()` | pays chargés | V1 |
| `schema(pays)` | niveaux et leurs libellés, code postal ou non, repère obligatoire ou non | V1 |
| `data_version(pays)` | version et date des données | V1 |

## 2. Navigation dans la hiérarchie
| Fonction | Rôle | Version |
|---|---|---|
| `get(code)` | lieu à partir de son code | V1 |
| `children(code)` | subdivisions directes | V1 |
| `parent(code)` | niveau supérieur | V1 |
| `ancestors(code)` | toute la lignée, jusqu'au pays | V1 |
| `descendants(code, niveau)` | tous les lieux d'un niveau dans une zone | V1 |
| `level(pays, niveau)` | liste complète d'un niveau | V1 |
| `breadcrumb(code)` | « Atlantique > Abomey-Calavi > Godomey > Togoudo » | V1 |
| `siblings(code)` | les autres lieux du même parent | Plus tard |

## 3. Recherche
| Fonction | Rôle | Version |
|---|---|---|
| `search(texte, niveau?, dans?)` | recherche tolérante aux fautes, aux accents et aux tirets, avec un score | V1 |
| `autocomplete(texte, limite)` | suggestions pendant la frappe | V1 |
| noms alternatifs | anciens noms, orthographes variées, langues locales | V1 |
| recherche phonétique | « Kotonou » → Cotonou | Plus tard |
| affichage multilingue | résultat dans la langue demandée | Plus tard |

## 4. GPS ↔ lieu
| Fonction | Rôle | Version |
|---|---|---|
| `locate(lat, lon)` | hiérarchie complète, avec le village le plus proche et un niveau de confiance | V1 |
| `contains(code, lat, lon)` | le point est-il dans ce lieu ? | V1 |
| `centroid(code)` | point central | V1 |
| `boundary(code)` | contour (jusqu'à l'arrondissement) | V1 |
| `bbox(code)` | rectangle englobant | V1 |
| `locate_batch(points)` | des milliers de points d'un coup | Plus tard |

## 5. Proximité
| Fonction | Rôle | Version |
|---|---|---|
| `nearest(lat, lon, niveau, n)` | les n lieux les plus proches | V1 |
| `within_radius(lat, lon, km)` | les lieux dans un rayon | V1 |
| `distance(code_a, code_b)` | distance à vol d'oiseau | V1 |
| `neighbors(code)` | les lieux qui ont une frontière commune | Plus tard |

## 6. Nettoyage et rattachement
| Fonction | Rôle | Version |
|---|---|---|
| `normalize(texte)` | nom officiel bien écrit | V1 |
| `phonetic_key(texte)` | clé phonétique : deux orthographes d'un même nom donnent la même (voir plus bas) | V1 |
| `match(texte)` | rattachement au lieu officiel, avec un score et des alternatives | V1 |
| `match_hierarchy(niveaux…)` | rattachement d'une ligne complète, avec contrôle de cohérence | V1 |
| `match_batch(lignes)` | des milliers de lignes d'un coup | V1 |
| ambiguïtés | même nom dans plusieurs communes : signalé | V1 |
| incohérences | arrondissement qui n'appartient pas à la commune indiquée : signalé | V1 |

## 7. Validation
| Fonction | Rôle | Version |
|---|---|---|
| `validate(adresse)` | adresse complète et cohérente selon les règles du pays | V1 |
| `is_valid_code(code)` | le code existe et il est actif | V1 |
| contrôle GPS / adresse déclarée | incohérence signalée | V1 |
| `required_fields(pays)` | champs obligatoires | V1 |

## 8. Mise en forme
| Fonction | Rôle | Version |
|---|---|---|
| `format(adresse, style)` | texte court, long, sur une ligne, étiquette de colis | V1 |
| `to_json(adresse)` | format Adugbo standard (voir `address.schema.json`) | V1 |
| `share_link(adresse)` | lien carte pour WhatsApp | Plus tard |
| code court d'adresse | `BJ-GODO-7K4P` | Plus tard |

## 9. Historique des découpages
| Fonction | Rôle | Version |
|---|---|---|
| lieux inactifs | conservés et marqués inactifs, avec leur remplaçant | V1 |
| `resolve(ancien_code)` | code actuel correspondant | V1 |
| `changes(depuis_version)` | créations, fusions, renommages | Plus tard |
| `as_of(date)` | découpage à une date donnée | Plus tard |

## 10. Statistiques
| Fonction | Rôle | Version |
|---|---|---|
| `population(code)` | OCHA 2024 jusqu'à la commune, estimation WorldPop en dessous | V1 |
| `stats(code)` | nombre de subdivisions, superficie, densité | V1 |
| `category(code)` | catégorie de la commune (statut particulier, intermédiaire, ordinaire) | V1 |
| `chef_lieu(code)` | chef-lieu | V1 |

## 11. Export
| Fonction | Rôle | Version |
|---|---|---|
| `export(code, format)` | CSV, GeoJSON, SQLite, JSON | V1 |
| `export_kobo(code)` / `export_odk(code)` | listes en cascade prêtes à importer | V1 |
| `export_subset(codes)` | fichier allégé pour le mobile | Plus tard |

## Clé phonétique

Les noms béninois s'écrivent de plusieurs façons (« Koara-Tédji », « Kouara
Tédji » ; « Hinzoumè », « Hinzounmè »). La clé phonétique les ramène à une même
forme. La recherche et le rattachement s'en servent en plus de la clé
ordinaire. Toute implémentation doit donner exactement les clés de
[`tests/phonetique.json`](tests/phonetique.json).

1. Partir de la clé ordinaire : minuscules, sans accents, tout ce qui n'est ni
   lettre ni chiffre devient un espace.
2. Mot par mot : ignorer `centre` et `center` ; un chiffre romain de `i` à `x`
   devient son nombre (`ii` → `2`) ; un nombre reste tel quel.
3. Pour les autres mots, dans cet ordre :
   1. `tch` → `x`, `ch` → `x`, `dj` → `j`, `dy` → `j`, `ph` → `f`, `qu` → `k`,
      `ck` → `k`, `q` → `k` ;
   2. `c` → `s` devant `e`, `i` ou `y`, sinon `k` ; `gu` → `g` devant `e`, `i`
      ou `y` ;
   3. `gh` → `g`, puis supprimer tous les `h` ;
   4. `ou` → `u`, `w` → `u`, puis `o` → `u` devant `a`, `e`, `i` ou `u` ;
   5. `ey` ou `ei` en fin de mot → `e`, puis `ai` → `e`, `ei` → `e`, `y` → `i` ;
   6. supprimer un `n` ou un `m` placé après une voyelle et devant une
      consonne ; réduire les lettres doublées à une seule.
4. Accoler les mots, sans espace. Si rien ne reste, la clé ordinaire sans
   espaces.

Règles retenues sur les données du Bénin : elles rapprochent 104 des 222
couples « orthographe de la loi / orthographe OpenStreetMap » sans confondre
deux villages différents d'un même arrondissement, à une exception près
(Koumagou, Koumaagou). La fusion de `o` et `u` a été écartée : elle confondait
Sondo et Soundou.

## Les 6 questions auxquelles répond le moteur
1. Qu'y a-t-il dans cette zone ? (navigation)
2. Où se trouve ce nom ? (recherche, rattachement)
3. Où suis-je ? (GPS → lieu)
4. Qu'y a-t-il autour ? (proximité)
5. Cette adresse est-elle correcte ? (validation)
6. Qu'est-ce qui a changé ? (historique)
