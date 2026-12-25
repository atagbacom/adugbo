//! Rattachement de noms mal écrits au lieu officiel (listes Excel, saisies libres).

use std::collections::BTreeMap;

use crate::search::{Hit, SearchOptions};
use crate::Adugbo;

/// Score minimal pour accepter un rattachement.
pub const SEUIL_RATTACHEMENT: f64 = 0.5;
/// Deux résultats plus proches que cet écart sont jugés ambigus.
const ECART_AMBIGU: f64 = 0.02;

/// Degré de confiance d'un rattachement.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Confidence {
    /// Aucun lieu ne correspond.
    None,
    /// Ressemblance seulement : à vérifier.
    Low,
    /// Début de nom, ou nom presque identique.
    High,
    /// Même nom (aux accents, à la casse et aux tirets près).
    Exact,
}

/// Résultat de `match_name`.
#[derive(Debug, Clone, PartialEq)]
pub struct Match<'a> {
    pub best: Option<Hit<'a>>,
    /// Les autres candidats, du meilleur au moins bon.
    pub alternatives: Vec<Hit<'a>>,
    /// Plusieurs lieux correspondent aussi bien (homonymes) : préciser la zone.
    pub ambiguous: bool,
    pub confidence: Confidence,
}

/// Résultat de `match_hierarchy`.
#[derive(Debug, Clone, PartialEq)]
pub struct HierarchyMatch<'a> {
    /// Code du lieu le plus fin rattaché.
    pub code: Option<String>,
    /// Faux si un niveau n'a été trouvé qu'en dehors du niveau supérieur indiqué
    /// (par exemple un arrondissement qui n'appartient pas à la commune donnée).
    pub consistent: bool,
    /// Rattachement niveau par niveau.
    pub levels: BTreeMap<u8, Match<'a>>,
    /// Explications lisibles des problèmes rencontrés.
    pub issues: Vec<String>,
}

fn confiance(h: &Hit<'_>) -> Confidence {
    if h.exact {
        Confidence::Exact
    } else if h.score >= 0.8 {
        Confidence::High
    } else if h.score >= SEUIL_RATTACHEMENT {
        Confidence::Low
    } else {
        Confidence::None
    }
}

impl Adugbo {
    /// Rattache un nom au lieu officiel, avec les alternatives et un signal d'ambiguïté.
    pub fn match_name(&self, texte: &str, options: &SearchOptions) -> Match<'_> {
        let mut o = options.clone();
        o.limit = o.limit.max(5);
        let mut hits: Vec<Hit<'_>> = self
            .search(texte, &o)
            .into_iter()
            .filter(|h| h.score >= SEUIL_RATTACHEMENT)
            .collect();
        if hits.is_empty() {
            return Match {
                best: None,
                alternatives: Vec::new(),
                ambiguous: false,
                confidence: Confidence::None,
            };
        }
        let best = hits.remove(0);
        let ambiguous = hits
            .first()
            .is_some_and(|h| best.score - h.score <= ECART_AMBIGU);
        let confidence = confiance(&best);
        Match {
            best: Some(best),
            alternatives: hits,
            ambiguous,
            confidence,
        }
    }

    /// Nom officiel correspondant à une saisie : « ABOMEY - CALAVI » → « Abomey-Calavi ».
    pub fn normalize(&self, texte: &str, level: Option<u8>) -> Option<String> {
        let m = self.match_name(
            texte,
            &SearchOptions {
                level,
                ..Default::default()
            },
        );
        m.best.map(|h| h.unit.name.clone())
    }

    /// Rattache une ligne entière (un nom par niveau) en vérifiant que les niveaux
    /// s'emboîtent : chaque niveau est d'abord cherché dans le niveau supérieur trouvé.
    pub fn match_hierarchy(
        &self,
        niveaux: &BTreeMap<u8, String>,
        country: Option<&str>,
    ) -> HierarchyMatch<'_> {
        let mut r = HierarchyMatch {
            code: None,
            consistent: true,
            levels: BTreeMap::new(),
            issues: Vec::new(),
        };
        let mut dans: Option<String> = None;
        for (niveau, texte) in niveaux {
            if texte.trim().is_empty() {
                continue;
            }
            let base = SearchOptions {
                level: Some(*niveau),
                country: country.map(String::from),
                ..Default::default()
            };
            let mut m = self.match_name(
                texte,
                &SearchOptions {
                    within: dans.clone(),
                    ..base.clone()
                },
            );
            if m.best.is_none() && dans.is_some() {
                let ailleurs = self.match_name(texte, &base);
                if let Some(h) = &ailleurs.best {
                    r.consistent = false;
                    r.issues.push(format!(
                        "« {texte} » (niveau {niveau}) trouvé : {} ({}), mais pas dans {}",
                        h.unit.name,
                        self.breadcrumb(&h.unit.code).unwrap_or_default(),
                        dans.as_deref()
                            .and_then(|c| self.get(c))
                            .map_or("?", |u| u.name.as_str()),
                    ));
                }
                m = ailleurs;
            }
            match &m.best {
                Some(h) => {
                    if m.ambiguous {
                        r.issues.push(format!(
                            "« {texte} » (niveau {niveau}) : plusieurs lieux possibles"
                        ));
                    }
                    dans = Some(h.unit.code.clone());
                    r.code = Some(h.unit.code.clone());
                }
                None => r
                    .issues
                    .push(format!("« {texte} » (niveau {niveau}) : introuvable")),
            }
            r.levels.insert(*niveau, m);
        }
        r
    }

    /// `match_name` sur une liste.
    pub fn match_batch<'a, S: AsRef<str>>(
        &'a self,
        textes: &[S],
        options: &SearchOptions,
    ) -> Vec<Match<'a>> {
        textes
            .iter()
            .map(|t| self.match_name(t.as_ref(), options))
            .collect()
    }
}
