use adugbo::Adugbo;

fn zz() -> Adugbo {
    let mut a = Adugbo::new();
    a.load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .unwrap();
    a
}

fn codes(v: Vec<&adugbo::Unit>) -> Vec<&str> {
    v.into_iter().map(|u| u.code.as_str()).collect()
}

#[test]
fn chargement() {
    let a = zz();
    assert_eq!(a.countries(), vec!["zz"]);
    assert_eq!(a.schema("zz").unwrap().max_level(), 4);
    assert_eq!(a.data_version("zz").unwrap().data_version, "test");
    assert!(a.schema("bj").is_none());
}

#[test]
fn pays_charge_deux_fois_refuse() {
    let mut a = zz();
    assert!(a
        .load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .is_err());
}

#[test]
fn hierarchie() {
    let a = zz();
    assert_eq!(codes(a.children("ZZ01")), ["ZZ0101", "ZZ0102"]);
    // les lieux inactifs ne sont pas des enfants
    assert_eq!(
        codes(a.children("ZZ010101")),
        ["ZZ010101001", "ZZ010101002"]
    );
    assert_eq!(a.parent("ZZ010101").unwrap().code, "ZZ0101");
    assert!(a.parent("ZZ").is_none());
    assert_eq!(
        codes(a.ancestors("ZZ010101001")),
        ["ZZ010101", "ZZ0101", "ZZ01", "ZZ"]
    );
    assert_eq!(codes(a.siblings("ZZ0101")), ["ZZ0102"]);
    assert!(a.children("INCONNU").is_empty());
}

#[test]
fn descendants_et_niveaux() {
    let a = zz();
    assert_eq!(
        codes(a.descendants("ZZ01", Some(3))),
        ["ZZ010101", "ZZ010201"]
    );
    assert_eq!(a.descendants("ZZ", None).len(), 8);
    assert_eq!(a.level("zz", 4).len(), 3);
    assert_eq!(a.level("bj", 4).len(), 0);
}

#[test]
fn fil_d_ariane() {
    let a = zz();
    assert_eq!(
        a.breadcrumb("ZZ010101001").unwrap(),
        "Ouémé-Test > Abomey-Calavi > Godomey > Togoudo"
    );
    assert_eq!(a.breadcrumb("ZZ").unwrap(), "");
    assert!(a.breadcrumb("INCONNU").is_none());
}

#[test]
fn ancien_code_resolu() {
    let a = zz();
    assert_eq!(a.resolve("ZZ010101003").unwrap().code, "ZZ010101001");
    assert_eq!(a.resolve("ZZ0101").unwrap().code, "ZZ0101");
    assert!(a.get("ZZ010101003").is_some());
}

#[test]
fn lieux_dits() {
    let a = zz();
    assert_eq!(a.places_in("ZZ010101").len(), 1);
}
