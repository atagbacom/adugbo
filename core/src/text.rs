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

/// Clé phonétique : deux orthographes d'un même nom béninois donnent la même clé.
///
/// Elle part de [`key`] et applique, mot par mot, les règles décrites dans
/// `spec/FONCTIONS.md` (« Clé phonétique ») : tch/ch → x, dj → j, c/q → k ou s,
/// h muet, ou/w → u, è/ey/ai → e, y → i, n ou m nasal devant une consonne
/// ignoré, lettres doublées simplifiées. « Centre » est ignoré, les chiffres
/// romains deviennent des chiffres, et les mots sont accolés.
///
/// ```
/// use adugbo::text::phonetic_key;
/// assert_eq!(phonetic_key("Koara-Tédji"), phonetic_key("Kouara Tédji"));
/// assert_eq!(phonetic_key("Hinzoumè"), phonetic_key("Hinzounmè"));
/// assert_eq!(phonetic_key("Kandi 1"), phonetic_key("Kandi I"));
/// assert_ne!(phonetic_key("Péhunco I"), phonetic_key("Péhunco II"));
/// ```
pub fn phonetic_key(text: &str) -> String {
    let k = key(text);
    let mut out = String::with_capacity(k.len());
    for mot in k.split(' ') {
        if mot.is_empty() || mot == "centre" || mot == "center" {
            continue;
        }
        if let Some(n) = romain(mot) {
            out.push_str(&n.to_string());
        } else if mot.bytes().all(|b| b.is_ascii_digit()) {
            out.push_str(mot);
        } else {
            out.push_str(&mot_phonetique(mot));
        }
    }
    if out.is_empty() {
        k.replace(' ', "")
    } else {
        out
    }
}

const ROMAINS: [&str; 10] = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"];

fn romain(mot: &str) -> Option<usize> {
    ROMAINS.iter().position(|r| *r == mot).map(|i| i + 1)
}

fn voyelle(c: u8) -> bool {
    matches!(c, b'a' | b'e' | b'i' | b'o' | b'u')
}

/// Un mot de [`key`] (lettres ASCII minuscules et chiffres).
fn mot_phonetique(mot: &str) -> String {
    let mut s = mot.to_string();
    for (de, vers) in [
        ("tch", "x"),
        ("ch", "x"),
        ("dj", "j"),
        ("dy", "j"),
        ("ph", "f"),
        ("qu", "k"),
        ("ck", "k"),
        ("q", "k"),
    ] {
        s = s.replace(de, vers);
    }
    // c → s devant e, i, y ; k ailleurs. gu → g devant e, i, y.
    let b = s.into_bytes();
    let mut v = Vec::with_capacity(b.len());
    let mut i = 0;
    while i < b.len() {
        let suivant = b.get(i + 1).copied();
        match b[i] {
            b'c' => v.push(if matches!(suivant, Some(b'e' | b'i' | b'y')) {
                b's'
            } else {
                b'k'
            }),
            b'g' if suivant == Some(b'u') && matches!(b.get(i + 2), Some(b'e' | b'i' | b'y')) => {
                v.push(b'g');
                i += 1;
            }
            c => v.push(c),
        }
        i += 1;
    }
    let mut s = String::from_utf8(v).unwrap_or_default();
    s = s.replace("gh", "g").replace('h', "");
    s = s.replace("ou", "u").replace('w', "u");
    // o devant une voyelle : « Koara » = « Kwara ».
    let b = s.into_bytes();
    let v: Vec<u8> = b
        .iter()
        .enumerate()
        .map(|(i, &c)| {
            if c == b'o' && b.get(i + 1).is_some_and(|&n| voyelle(n) && n != b'o') {
                b'u'
            } else {
                c
            }
        })
        .collect();
    let mut s = String::from_utf8(v).unwrap_or_default();
    if s.ends_with("ey") || s.ends_with("ei") {
        s.truncate(s.len() - 2);
        s.push('e');
    }
    s = s.replace("ai", "e").replace("ei", "e").replace('y', "i");
    // n ou m nasal (après une voyelle, devant une consonne) ignoré, puis lettres doublées simplifiées.
    let b = s.into_bytes();
    let mut v: Vec<u8> = Vec::with_capacity(b.len());
    for (i, &c) in b.iter().enumerate() {
        let nasal = matches!(c, b'n' | b'm')
            && i > 0
            && voyelle(b[i - 1])
            && b.get(i + 1)
                .is_some_and(|&n| n.is_ascii_lowercase() && !voyelle(n));
        if nasal || v.last() == Some(&c) {
            continue;
        }
        v.push(c);
    }
    String::from_utf8(v).unwrap_or_default()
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
