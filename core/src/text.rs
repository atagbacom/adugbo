//! Comparaison de noms : la même clé que le pipeline (`data/pipeline/adugbo_pipeline/texte.py`).

use unicode_normalization::char::is_combining_mark;
use unicode_normalization::UnicodeNormalization;

/// Clé de comparaison : minuscules, sans accents, tout ce qui n'est ni lettre ni chiffre
/// devient un espace, espaces réduits.
///
/// ```
/// assert_eq!(adugbo::text::key("Akpro-Missérété"), "akpro misserete");
/// assert_eq!(adugbo::text::key("  N’Dali "), "n dali");
/// ```
pub fn key(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    let mut space = true;
    for c in text.nfkd().filter(|c| !is_combining_mark(*c)) {
        let c = c.to_ascii_lowercase();
        if c.is_ascii_alphanumeric() {
            out.push(c);
            space = false;
        } else if !space {
            out.push(' ');
            space = true;
        }
    }
    if out.ends_with(' ') {
        out.pop();
    }
    out
}

/// Distance d'édition de Damerau-Levenshtein restreinte (une inversion de deux lettres compte pour une).
pub fn edit_distance(a: &str, b: &str) -> usize {
    let a: Vec<char> = a.chars().collect();
    let b: Vec<char> = b.chars().collect();
    let (n, m) = (a.len(), b.len());
    if n == 0 {
        return m;
    }
    if m == 0 {
        return n;
    }
    let mut prev2 = vec![0usize; m + 1];
    let mut prev: Vec<usize> = (0..=m).collect();
    let mut cur = vec![0usize; m + 1];
    for i in 1..=n {
        cur[0] = i;
        for j in 1..=m {
            let cost = usize::from(a[i - 1] != b[j - 1]);
            let mut v = (prev[j] + 1).min(cur[j - 1] + 1).min(prev[j - 1] + cost);
            if i > 1 && j > 1 && a[i - 1] == b[j - 2] && a[i - 2] == b[j - 1] {
                v = v.min(prev2[j - 2] + 1);
            }
            cur[j] = v;
        }
        std::mem::swap(&mut prev2, &mut prev);
        std::mem::swap(&mut prev, &mut cur);
    }
    prev[m]
}

/// Ressemblance entre 0 et 1 : 1 − distance / longueur de la plus longue.
pub fn similarity(a: &str, b: &str) -> f64 {
    let longest = a.chars().count().max(b.chars().count());
    if longest == 0 {
        return 1.0;
    }
    1.0 - edit_distance(a, b) as f64 / longest as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cles() {
        assert_eq!(key("ABOMEY - CALAVI"), "abomey calavi");
        assert_eq!(key("Sèmè-Kpodji"), "seme kpodji");
        assert_eq!(key("Ouémé"), "oueme");
        assert_eq!(key("---"), "");
    }

    #[test]
    fn distances() {
        assert_eq!(edit_distance("godome", "godomey"), 1);
        assert_eq!(edit_distance("calavy", "calavi"), 1);
        assert_eq!(edit_distance("kotnou", "kotonu"), 1); // inversion
        assert_eq!(edit_distance("", "abc"), 3);
        assert!(similarity("abomey calavy", "abomey calavi") > 0.9);
    }
}
