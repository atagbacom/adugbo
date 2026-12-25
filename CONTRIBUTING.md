# Contribuer à Adugbo

## Méthode de travail

**Une tâche = une issue = une branche = une PR.**

1. Ouvrir (ou reprendre) une issue qui décrit le problème et le résultat attendu.
2. Créer une branche depuis `main`, nommée d'après la nature du travail :
   - `feat/…` : nouvelle fonctionnalité (`feat/pipeline-bj`, `feat/core-recherche`)
   - `fix/…` : correction
   - `data/…` : correction ou ajout de données (`data/bj-noms-arrondissements`)
   - `docs/…` : documentation
   - `ci/…` : intégration continue
3. Faire des commits petits et cohérents.
4. Ouvrir une PR vers `main`. Elle est fusionnée une fois les tests verts et la relecture faite.

## Messages de commit

En français. Un titre court qui dit ce que fait le commit, sans préfixe. Un corps qui explique **pourquoi**. Puis la référence de l'issue.

```
Réparer les noms d'arrondissements aux accents perdus

geoBoundaries remplace les lettres accentuées par « ? » (250 noms sur
546). Chaque nom abîmé est rapproché du libellé Wikidata de la même
commune ; les cas sans correspondance vont dans le rapport.

Closes #4
```

- `Closes #N` : le commit termine l'issue.
- `Refs #N` : le commit avance l'issue sans la terminer.

## Données

- **Aucune source dont la licence interdit l'usage commercial** (GADM, par exemple). Toute nouvelle source est ajoutée à `data/SOURCES.md` avec sa licence.
- **Corrections à la main** : dans `data/corrections/<pays>/`, jamais directement dans les fichiers produits. Chaque ligne indique sa source ou sa justification.
- **Les codes sont stables.** Un code inscrit dans `data/registre/<pays>.csv` n'est jamais réattribué ni modifié. Un lieu qui disparaît est marqué inactif, avec son remplaçant.

## Tests

```bash
make tests
```

Toute version du moteur, quelle que soit la langue, doit passer les cas partagés de `spec/tests/cas.json`.
