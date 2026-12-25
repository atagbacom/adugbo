use adugbo::{Adugbo, SearchOptions};

fn zz() -> Adugbo {
    let mut a = Adugbo::new();
    a.load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .unwrap();
    a
}

fn premiers(a: &Adugbo, q: &str, o: SearchOptions) -> Vec<String> {
    a.search(q, &o)
        .into_iter()
        .map(|h| h.unit.code.clone())
        .collect()
}

#[test]
fn accents_casse_tirets() {
    let a = zz();
    assert_eq!(
        premiers(&a, "ABOMEY CALAVI", Default::default())[0],
        "ZZ0101"
    );
    assert_eq!(
        premiers(&a, "cadjehoun", Default::default())[0],
        "ZZ010101002"
    );
    let h = &a.search("Ouémé Test", &Default::default())[0];
    assert!(h.exact);
}

#[test]
fn fautes_de_frappe() {
    let a = zz();
    assert_eq!(premiers(&a, "godomei", Default::default())[0], "ZZ010101");
    assert_eq!(premiers(&a, "cotonu", Default::default())[0], "ZZ0102");
    assert!(a.search("xyzxyz", &Default::default()).is_empty());
}

#[test]
fn alias_signale_le_nom_trouve() {
    let a = zz();
    let h = &a.search(
        "oueme-test",
        &SearchOptions {
            level: Some(1),
            ..Default::default()
        },
    )[0];
    assert_eq!(h.unit.code, "ZZ01");
    assert_eq!(h.matched, "Ouémé-Test");
}

#[test]
fn filtres() {
    let a = zz();
    // deux Togoudo : un dans Godomey, un à Cotonou
    assert_eq!(a.search("togoudo", &Default::default()).len(), 2);
    let dans = SearchOptions {
        within: Some("ZZ0102".into()),
        ..Default::default()
    };
    assert_eq!(premiers(&a, "togoudo", dans), ["ZZ010201001"]);
    let niveau = SearchOptions {
        level: Some(3),
        ..Default::default()
    };
    assert!(premiers(&a, "togoudo", niveau).is_empty());
}

#[test]
fn inactifs_seulement_sur_demande() {
    let a = zz();
    assert!(premiers(&a, "ancien togoudo", Default::default())
        .iter()
        .all(|c| c != "ZZ010101003"));
    let o = SearchOptions {
        include_inactive: true,
        ..Default::default()
    };
    assert_eq!(premiers(&a, "ancien togoudo", o)[0], "ZZ010101003");
}

#[test]
fn autocompletion_limitee_et_ordonnee() {
    let a = zz();
    let r = a.autocomplete("to", 1);
    assert_eq!(r.len(), 1);
    let r = a.autocomplete("1er", 5);
    assert_eq!(r[0].unit.code, "ZZ010201");
    // à score égal, le plus haut dans la hiérarchie passe devant
    let r = a.autocomplete("cotonou", 5);
    assert_eq!(r[0].unit.code, "ZZ0102");
}
