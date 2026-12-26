//! Recherche tolérante aux fautes, aux accents, à la casse et aux tirets.
//!
//! Chaque nom et chaque alias est réduit à sa clé (`text::key`). Une saisie est
//! comparée à toutes les clés ; le meilleur score d'un lieu l'emporte :
//!
//! | Correspondance                               | Score          |
//! |----------------------------------------------|----------------|
//! | clé identique                                | 1              |
//! | la clé commence par la saisie                | 0,90 à 0,99    |
//! | un mot de la clé commence par la saisie      | 0,80 à 0,89    |
//! | ressemblance (fautes de frappe)              | jusqu'à 0,70   |
//!
//! Un alias compte un peu moins que le nom officiel (× 0,98). À score égal, le
//! lieu le plus haut dans la hiérarchie passe devant, puis le plus peuplé.

use crate::text::{edit_distance, key, phonetic_key};
use crate::{Adugbo, Unit};

/// Options de recherche ; `SearchOptions::default()` cherche partout, 10 résultats.
#[derive(Debug, Clone)]
pub struct SearchOptions {
    /// Un seul niveau (2 = commune au Bénin).
    pub level: Option<u8>,
    /// Seulement sous ce lieu (code), lui exclu.
    pub within: Option<String>,
    /// Seulement dans ce pays.
    pub country: Option<String>,
    /// Nombre maximal de résultats.
    pub limit: usize,
    /// Inclure les lieux inactifs (anciens noms, lieux fusionnés).
    pub include_inactive: bool,
}

impl Default for SearchOptions {
    fn default() -> Self {
        Self {
            level: None,
            within: None,
            country: None,
            limit: 10,
            include_inactive: false,
        }
    }
}

/// Un résultat de recherche.
#[derive(Debug, Clone, PartialEq)]
pub struct Hit<'a> {
    pub unit: &'a Unit,
    /// Entre 0 et 1.
    pub score: f64,
    /// Le nom ou l'alias qui a correspondu.
    pub matched: &'a str,
    /// Vrai si la clé est identique à celle de la saisie.
    pub exact: bool,
}

pub(crate) struct Entry {
    key: String,
    /// `text::phonetic_key` du même nom.
    phonetic: String,
    unit: usize,
    alias: Option<usize>,
}

const SCORE_FLOU_MAX: f64 = 0.70;
/// Même prononciation (clé phonétique identique ou début de clé) : sous le nom
/// exact et le début de nom, au-dessus de toute ressemblance lettre à lettre.
const POIDS_PHONETIQUE: f64 = 0.86;
/// Une clé phonétique trop courte ne départage rien (« Zè » → « ze »).
const PHONETIQUE_MIN: usize = 4;
const PENALITE_ALIAS: f64 = 0.98;

/// Fautes tolérées selon la longueur de la saisie.
fn fautes_tolerees(longueur: usize) -> usize {
    match longueur {
        0..=3 => 0,
        4..=7 => 1,
        _ => 2,
    }
}

/// Score d'une clé pour une saisie, ou `None` si elle ne correspond pas.
///
/// Les clés sont en ASCII (voir `text::key`) : les comparaisons se font sur les octets.
pub(crate) fn score(saisie: &str, cle: &str) -> Option<(f64, bool)> {
    let (s, c) = (saisie.as_bytes(), cle.as_bytes());
    if s.is_empty() || c.is_empty() {
        return None;
    }
    if s == c {
        return Some((1.0, true));
    }
    let (ls, lc) = (s.len() as f64, c.len() as f64);
    if c.starts_with(s) {
        return Some((0.90 + 0.09 * ls / lc, false));
    }
    if c.windows(s.len() + 1).any(|w| w[0] == b' ' && &w[1..] == s) {
        return Some((0.80 + 0.09 * ls / lc, false));
    }
    let tolerees = fautes_tolerees(s.len());
    if tolerees == 0 {
        return None;
    }
    let mut meilleur: Option<f64> = None;
    // Nom complet mal écrit.
    if s.len().abs_diff(c.len()) <= tolerees {
        let d = distance(s, c);
        if d <= tolerees {
            meilleur = Some(SCORE_FLOU_MAX * (1.0 - d as f64 / ls.max(lc)));
        }
    }
    // Début de nom mal écrit (pendant la frappe).
    if c.len() > s.len() {
        let d = distance(s, &c[..s.len()]);
        if d <= tolerees {
            let v = SCORE_FLOU_MAX * 0.95 * (1.0 - d as f64 / ls);
            meilleur = Some(meilleur.map_or(v, |m| m.max(v)));
        }
    }
    meilleur.map(|v| (v, false))
}

/// Score sur les clés phonétiques : identique ou début de clé seulement, pondéré.
fn score_phonetique(saisie: &str, cle: &str) -> Option<f64> {
    if cle.is_empty() {
        return None;
    }
    if saisie == cle {
        return Some(POIDS_PHONETIQUE);
    }
    if cle.starts_with(saisie) {
        let part = saisie.len() as f64 / cle.len() as f64;
        return Some(POIDS_PHONETIQUE * (0.90 + 0.09 * part));
    }
    None
}

/// Distance de Damerau-Levenshtein restreinte sur des octets, sans allocation pour les noms courts.
fn distance(a: &[u8], b: &[u8]) -> usize {
    const MAX: usize = 64;
    if a.len() >= MAX || b.len() >= MAX {
        return edit_distance(
            std::str::from_utf8(a).unwrap_or(""),
            std::str::from_utf8(b).unwrap_or(""),
        );
    }
    let m = b.len();
    let mut l2 = [0usize; MAX + 1];
    let mut l1 = [0usize; MAX + 1];
    let mut l0 = [0usize; MAX + 1];
    for (j, v) in l1.iter_mut().enumerate().take(m + 1) {
        *v = j;
    }
    for i in 1..=a.len() {
        l0[0] = i;
        for j in 1..=m {
            let cout = usize::from(a[i - 1] != b[j - 1]);
            let mut v = (l1[j] + 1).min(l0[j - 1] + 1).min(l1[j - 1] + cout);
            if i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1] {
                v = v.min(l2[j - 2] + 1);
            }
            l0[j] = v;
        }
        l2 = l1;
        l1 = l0;
    }
    l1[m]
}

impl Adugbo {
    pub(crate) fn rebuild_search_index(&mut self) {
        self.search_index.clear();
        for (i, u) in self.units.iter().enumerate() {
            self.search_index.push(Entry {
                key: key(&u.name),
                phonetic: phonetic_key(&u.name),
                unit: i,
                alias: None,
            });
            for (j, a) in u.aliases.iter().chain(u.names.values()).enumerate() {
                let k = key(a);
                if !k.is_empty() && k != key(&u.name) {
                    self.search_index.push(Entry {
                        key: k,
                        phonetic: phonetic_key(a),
                        unit: i,
                        alias: Some(j),
                    });
                }
            }
        }
    }

    fn texte_alias<'a>(&'a self, u: &'a Unit, j: usize) -> &'a str {
        u.aliases
            .iter()
            .chain(u.names.values())
            .nth(j)
            .map_or(&u.name, String::as_str)
    }

    fn est_sous(&self, u: &Unit, ancetre: &str) -> bool {
        let mut p = u.parent.as_deref();
        while let Some(code) = p {
            if code == ancetre {
                return true;
            }
            p = self.get(code).and_then(|x| x.parent.as_deref());
        }
        false
    }

    /// Recherche des lieux par leur nom.
    ///
    /// ```no_run
    /// # let mut a = adugbo::Adugbo::new();
    /// # a.load_dir("data/build/bj").unwrap();
    /// let r = a.search("godome", &adugbo::SearchOptions { level: Some(3), ..Default::default() });
    /// assert_eq!(r[0].unit.name, "Godomey");
    /// ```
    pub fn search(&self, texte: &str, options: &SearchOptions) -> Vec<Hit<'_>> {
        let saisie = key(texte);
        let saisie_phon = phonetic_key(texte);
        let mut meilleurs: std::collections::HashMap<usize, Hit<'_>> = Default::default();
        for e in &self.search_index {
            let u = &self.units[e.unit];
            if (!u.active && !options.include_inactive)
                || options.level.is_some_and(|l| u.level != l)
                || options.country.as_deref().is_some_and(|c| u.country != c)
            {
                continue;
            }
            let ordinaire = score(&saisie, &e.key);
            // La prononciation compte aussi : « Kwara Tégui » trouve « Koara-Tédji ».
            let phonetique = (saisie_phon.len() >= PHONETIQUE_MIN)
                .then(|| score_phonetique(&saisie_phon, &e.phonetic))
                .flatten();
            let Some((mut s, exact)) = (match (ordinaire, phonetique) {
                (Some(o), Some(p)) if p > o.0 => Some((p, false)),
                (Some(o), _) => Some(o),
                (None, Some(p)) => Some((p, false)),
                (None, None) => None,
            }) else {
                continue;
            };
            if e.alias.is_some() {
                s *= PENALITE_ALIAS;
            }
            let matched = match e.alias {
                Some(j) => self.texte_alias(u, j),
                None => u.name.as_str(),
            };
            let h = Hit {
                unit: u,
                score: s,
                matched,
                exact,
            };
            meilleurs
                .entry(e.unit)
                .and_modify(|m| {
                    if h.score > m.score {
                        *m = h.clone();
                    }
                })
                .or_insert(h);
        }
        let mut hits: Vec<Hit<'_>> = meilleurs
            .into_values()
            .filter(|h| {
                options
                    .within
                    .as_deref()
                    .map_or(true, |w| self.est_sous(h.unit, w))
            })
            .collect();
        hits.sort_by(|a, b| {
            b.score
                .total_cmp(&a.score)
                .then(a.unit.level.cmp(&b.unit.level))
                .then(
                    b.unit
                        .population
                        .unwrap_or(0)
                        .cmp(&a.unit.population.unwrap_or(0)),
                )
                .then(a.unit.code.cmp(&b.unit.code))
        });
        hits.truncate(options.limit);
        hits
    }

    /// Suggestions pendant la frappe.
    pub fn autocomplete(&self, texte: &str, limit: usize) -> Vec<Hit<'_>> {
        self.search(
            texte,
            &SearchOptions {
                limit,
                ..Default::default()
            },
        )
    }
}

#[cfg(test)]
mod tests {
    use super::score;

    #[test]
    fn ordre_des_scores() {
        let exact = score("godomey", "godomey").unwrap().0;
        let debut = score("godome", "godomey").unwrap().0;
        let mot = score("calavi", "abomey calavi").unwrap().0;
        let flou = score("godomei", "godomey").unwrap().0;
        assert!(exact > debut && debut > mot && mot > flou);
    }

    #[test]
    fn saisies_courtes_sans_faute_toleree() {
        assert!(score("zo", "ze").is_none());
        assert!(score("ze", "ze").is_some());
    }

    #[test]
    fn distance_octets_identique_a_la_distance_generale() {
        for (a, b) in [
            ("godome", "godomey"),
            ("kotnou", "kotonu"),
            ("abc", ""),
            ("calavy", "calavi"),
        ] {
            assert_eq!(
                super::distance(a.as_bytes(), b.as_bytes()),
                crate::text::edit_distance(a, b)
            );
        }
    }

    #[test]
    fn faute_pendant_la_frappe() {
        // « godo » mal tapé « gido » : début de nom à une faute près
        assert!(score("gido", "godomey").is_some());
        assert!(score("xyzt", "godomey").is_none());
    }
}
