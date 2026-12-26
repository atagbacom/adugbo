//! Clé phonétique : les exemples de référence communs à toutes les implémentations.

use adugbo::text::phonetic_key;
use serde_json::Value;

#[test]
fn exemples_de_reference() {
    let chemin = concat!(env!("CARGO_MANIFEST_DIR"), "/../spec/tests/phonetique.json");
    let d: Value = serde_json::from_str(&std::fs::read_to_string(chemin).unwrap()).unwrap();
    for c in d["cles"].as_array().unwrap() {
        let nom = c["nom"].as_str().unwrap();
        assert_eq!(phonetic_key(nom), c["cle"].as_str().unwrap(), "{nom}");
    }
    for p in d["egales"].as_array().unwrap() {
        let (a, b) = (p[0].as_str().unwrap(), p[1].as_str().unwrap());
        assert_eq!(phonetic_key(a), phonetic_key(b), "{a} / {b}");
    }
    for p in d["differentes"].as_array().unwrap() {
        let (a, b) = (p[0].as_str().unwrap(), p[1].as_str().unwrap());
        assert_ne!(phonetic_key(a), phonetic_key(b), "{a} / {b}");
    }
}
