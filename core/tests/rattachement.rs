use std::collections::BTreeMap;

use adugbo::{Address, AddressLocation, Adugbo, Confidence, SearchOptions, Style};

fn zz() -> Adugbo {
    let mut a = Adugbo::new();
    a.load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .unwrap();
    a
}

fn ligne(v: &[(u8, &str)]) -> BTreeMap<u8, String> {
    v.iter().map(|(k, t)| (*k, t.to_string())).collect()
}

#[test]
fn normaliser() {
    let a = zz();
    assert_eq!(
        a.normalize("ABOMEY - CALAVI", Some(2)).as_deref(),
        Some("Abomey-Calavi")
    );
    assert_eq!(a.normalize("cadjehoun", None).as_deref(), Some("Cadjèhoun"));
    assert_eq!(a.normalize("introuvable", None), None);
}

#[test]
fn confiance_et_ambiguite() {
    let a = zz();
    let m = a.match_name("Godomey", &Default::default());
    assert_eq!(m.confidence, Confidence::Exact);
    assert!(!m.ambiguous);
    // même prononciation (clé phonétique « godome ») : confiance haute
    let m = a.match_name("godomei", &Default::default());
    assert_eq!(m.confidence, Confidence::High);
    assert_eq!(m.best.unwrap().unit.name, "Godomey");
    // vraie faute de frappe : ressemblance seulement
    let m = a.match_name("gidomey", &Default::default());
    assert_eq!(m.confidence, Confidence::Low);
    // deux Togoudo : ambigu
    let m = a.match_name("Togoudo", &Default::default());
    assert!(m.ambiguous);
    assert_eq!(m.alternatives[0].unit.name, "Togoudo");
    // dans une zone : plus d'ambiguïté
    let o = SearchOptions {
        within: Some("ZZ0102".into()),
        ..Default::default()
    };
    assert!(!a.match_name("Togoudo", &o).ambiguous);
}

#[test]
fn ligne_coherente() {
    let a = zz();
    let m = a.match_hierarchy(
        &ligne(&[
            (1, "Oueme test"),
            (2, "Abomey Calavy"),
            (3, "godome"),
            (4, "togoudo"),
        ]),
        None,
    );
    assert!(m.consistent, "{:?}", m.issues);
    assert_eq!(m.code.as_deref(), Some("ZZ010101001"));
    assert!(m.issues.is_empty());
}

#[test]
fn ligne_incoherente() {
    let a = zz();
    let m = a.match_hierarchy(&ligne(&[(2, "Cotonou"), (3, "Godomey")]), None);
    assert!(!m.consistent);
    assert_eq!(m.code.as_deref(), Some("ZZ010101"));
    assert!(m.issues[0].contains("Godomey"));
}

#[test]
fn le_niveau_superieur_leve_l_ambiguite() {
    let a = zz();
    let m = a.match_hierarchy(&ligne(&[(2, "Cotonou"), (4, "Togoudo")]), None);
    assert!(m.consistent);
    assert_eq!(m.code.as_deref(), Some("ZZ010201001"));
}

#[test]
fn lot() {
    let a = zz();
    let r = a.match_batch(&["godomey", "cotonu", "???"], &Default::default());
    assert_eq!(r.len(), 3);
    assert!(r[2].best.is_none());
}

fn adresse(a: &Adugbo) -> Address {
    let mut x = a.address("ZZ010101001").unwrap();
    x.landmark = Some("2e von à droite après la pharmacie, portail bleu".into());
    x.location = Some(AddressLocation {
        lat: 0.41,
        lon: 0.39,
        accuracy_m: Some(8.0),
    });
    x.phone = Some("+999 01 02 03 04".into());
    x
}

#[test]
fn adresse_construite_et_valide() {
    let a = zz();
    let x = adresse(&a);
    assert_eq!(x.hierarchy.len(), 4);
    assert_eq!(x.hierarchy[0].name, "Ouémé-Test");
    assert!(a.validate(&x).is_empty(), "{:?}", a.validate(&x));
    assert_eq!(a.required_fields("zz"), ["unit", "landmark"]);
}

#[test]
fn problemes_d_adresse() {
    let a = zz();
    let mut x = adresse(&a);
    x.landmark = None;
    x.location = Some(AddressLocation {
        lat: 0.5,
        lon: 1.5,
        accuracy_m: None,
    }); // à Cotonou
    x.hierarchy[1].code = "ZZ0102".into(); // commune qui ne contient pas le lieu
    let codes: Vec<&str> = a.validate(&x).iter().map(|i| i.code).collect();
    assert!(codes.contains(&"landmark_missing"));
    assert!(codes.contains(&"location_mismatch"));
    assert!(codes.contains(&"hierarchy_inconsistent"));

    let mut y = adresse(&a);
    y.unit = "ZZ010101003".into(); // ancien code
    let p = a.validate(&y);
    assert!(p
        .iter()
        .any(|i| i.code == "unit_inactive" && i.message.contains("ZZ010101001")));

    let z = Address {
        country: "xx".into(),
        ..Default::default()
    };
    assert_eq!(a.validate(&z)[0].code, "country_unknown");
}

#[test]
fn mise_en_forme() {
    let a = zz();
    let x = adresse(&a);
    assert_eq!(
        a.format(&x, Style::Short),
        "Togoudo, Godomey, Abomey-Calavi"
    );
    assert_eq!(
        a.format(&x, Style::OneLine),
        "Togoudo, Godomey, Abomey-Calavi, Ouémé-Test, Zédie — 2e von à droite après la pharmacie, portail bleu"
    );
    assert_eq!(
        a.format(&x, Style::Long),
        "2e von à droite après la pharmacie, portail bleu\nTogoudo, Godomey\nAbomey-Calavi, Ouémé-Test\nZédie"
    );
    assert!(a
        .format(&x, Style::Label)
        .ends_with("Tél. +999 01 02 03 04"));
    let j = a.to_json(&x);
    assert_eq!(j["unit"], "ZZ010101001");
    assert!(j.get("postal_code").is_none());
}
