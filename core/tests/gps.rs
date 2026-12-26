use adugbo::Adugbo;

fn zz() -> Adugbo {
    let mut a = Adugbo::new();
    a.load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .unwrap();
    a
}

#[test]
fn point_dans_un_contour() {
    let a = zz();
    assert_eq!(a.contains("ZZ0101", 0.2, 0.2), Some(true));
    assert_eq!(a.contains("ZZ0101", 0.2, 1.5), Some(false));
    // multipolygone
    assert_eq!(a.contains("ZZ010201", 0.5, 1.5), Some(true));
    // un village n'a pas de contour
    assert_eq!(a.contains("ZZ010101001", 0.4, 0.4), None);
}

#[test]
fn trou_dans_un_contour() {
    let a = zz();
    // Godomey est troué en son centre (0,45–0,55)
    assert_eq!(a.contains("ZZ010101", 0.5, 0.5), Some(false));
    assert_eq!(a.contains("ZZ010101", 0.2, 0.2), Some(true));
}

#[test]
fn localiser() {
    let a = zz();
    let l = a.locate(0.38, 0.38).unwrap();
    assert_eq!(l.country, "zz");
    let codes: Vec<&str> = l.units.iter().map(|u| u.code.as_str()).collect();
    assert_eq!(codes, ["ZZ01", "ZZ0101", "ZZ010101"]);
    assert_eq!(l.nearest.as_ref().unwrap().unit.code, "ZZ010101001");
    assert!(l.inside);
    assert_eq!(l.code_at(2), Some("ZZ0101"));
    assert_eq!(l.unit().unwrap().code, "ZZ010101001");
}

#[test]
fn point_dans_un_trou_rattache_au_contour_le_plus_proche() {
    let a = zz();
    // dans le trou de Godomey, à 1,1 km de son bord (0,01°)
    let l = a.locate(0.5, 0.46).unwrap();
    assert_eq!(l.code_at(3), Some("ZZ010101"));
    assert!(!l.inside);
}

#[test]
fn hors_du_pays() {
    let a = zz();
    assert!(a.locate(5.0, 5.0).is_none());
    assert!(a.locate(-0.5, 0.5).is_none());
}

#[test]
fn proximite_et_distances() {
    let a = zz();
    let n = a.nearest(0.61, 0.61, 4, 2);
    assert_eq!(n[0].unit.code, "ZZ010101002");
    assert_eq!(n.len(), 2);
    assert!(n[0].distance_m < n[1].distance_m);
    let r = a.within_radius(0.4, 0.4, 5.0, Some(4));
    assert_eq!(r.len(), 1); // l'ancien Togoudo, inactif, n'est pas compté
    let d = a.distance("ZZ010101001", "ZZ010201001").unwrap();
    // 1,1° de longitude et 0,1° de latitude près de l'équateur : environ 122,8 km
    assert!((d - 122_800.0).abs() < 1_000.0, "{d}");
}

#[test]
fn contours_et_rectangles() {
    let a = zz();
    let b = a.bbox("ZZ0102").unwrap();
    assert_eq!(
        (b.min_lon, b.max_lon, b.min_lat, b.max_lat),
        (1.0, 2.0, 0.0, 1.0)
    );
    assert_eq!(
        a.boundary("ZZ010201").unwrap().to_geojson()["type"],
        "Polygon"
    );
    assert_eq!(a.centroid("ZZ0102").unwrap().lon, 1.5);
    assert!(a.bbox("ZZ010101001").is_none());
}

/// Un village connu par la loi mais pas encore localisé (`center: null`) :
/// trouvable par son nom et son parent, ignoré par tout ce qui est GPS.
#[test]
fn village_sans_position() {
    let d = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz/");
    let lire = |f: &str| std::fs::read_to_string(format!("{d}{f}")).unwrap();
    let mut units: serde_json::Value = serde_json::from_str(&lire("units.json")).unwrap();
    let mut nouveau = units
        .as_array()
        .unwrap()
        .iter()
        .find(|u| u["code"] == "ZZ010101001")
        .unwrap()
        .clone();
    nouveau["code"] = "ZZ010101009".into();
    nouveau["name"] = "Hounsa".into();
    nouveau["center"] = serde_json::Value::Null;
    units.as_array_mut().unwrap().push(nouveau);
    let units = units.to_string();
    let (country, metadata, places, boundaries) = (
        lire("country.json"),
        lire("metadata.json"),
        lire("places.json"),
        lire("boundaries.geojson"),
    );
    let mut a = Adugbo::new();
    a.load_files(adugbo::CountryFiles {
        country: &country,
        metadata: &metadata,
        units: &units,
        places: Some(&places),
        boundaries: Some(&boundaries),
    })
    .unwrap();

    assert_eq!(a.get("ZZ010101009").unwrap().center, None);
    assert!(a
        .children("ZZ010101")
        .iter()
        .any(|u| u.code == "ZZ010101009"));
    assert_eq!(a.centroid("ZZ010101009"), None);
    assert_eq!(a.distance("ZZ010101009", "ZZ010101001"), None);
    // Même tout près de là où on l'aurait placé, il n'est jamais « le plus proche ».
    let l = a.locate(0.38, 0.38).unwrap();
    assert_eq!(l.nearest.unwrap().unit.code, "ZZ010101001");
    assert!(a
        .nearest(0.38, 0.38, 4, 10)
        .iter()
        .all(|n| n.unit.code != "ZZ010101009"));
    assert!(a
        .within_radius(0.38, 0.38, 10_000.0, None)
        .iter()
        .all(|n| n.unit.code != "ZZ010101009"));
}
