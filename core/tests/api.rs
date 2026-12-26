//! Le moteur en JSON (`adugbo::api`), sur le pays fictif Zédie.

use adugbo::{api, Adugbo};
use serde_json::{json, Value};

fn zz() -> Adugbo {
    let mut a = Adugbo::new();
    a.load_dir(concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz"))
        .unwrap();
    a
}

fn appel(a: &mut Adugbo, f: &str, args: Value) -> Value {
    api::call(a, f, &args).unwrap_or_else(|e| panic!("{f} : {e}"))
}

#[test]
fn chargement_depuis_des_textes() {
    let d = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz/");
    let lire = |f: &str| std::fs::read_to_string(format!("{d}{f}")).unwrap();
    let mut a = Adugbo::new();
    let args = json!({
        "country": lire("country.json"),
        "metadata": lire("metadata.json"),
        "units": lire("units.json"),
        "places": lire("places.json"),
        "boundaries": lire("boundaries.geojson"),
    });
    assert_eq!(appel(&mut a, "load_files", args), Value::Null);
    assert_eq!(appel(&mut a, "countries", json!({})), json!(["zz"]));
    assert_eq!(
        appel(
            &mut a,
            "contains",
            json!({"code": "ZZ0101", "lat": 0.2, "lon": 0.2})
        ),
        json!(true)
    );
}

#[test]
fn memes_reponses_que_le_moteur() {
    let mut a = zz();
    assert_eq!(
        appel(&mut a, "get", json!({"code": "ZZ0101"}))["name"],
        "Abomey-Calavi"
    );
    assert_eq!(appel(&mut a, "get", json!({"code": "ZZ9"})), Value::Null);
    assert_eq!(
        appel(&mut a, "breadcrumb", json!({"code": "ZZ010101001"})),
        json!("Ouémé-Test > Abomey-Calavi > Godomey > Togoudo")
    );
    let r = appel(&mut a, "search", json!({"text": "godome", "level": 3}));
    assert_eq!(r[0]["code"], "ZZ010101");
    assert!(r[0]["score"].as_f64().unwrap() < 1.0);
    let l = appel(&mut a, "locate", json!({"lat": 0.38, "lon": 0.38}));
    assert_eq!(l["units"][2]["code"], "ZZ010101");
    assert_eq!(l["nearest"]["unit"]["code"], "ZZ010101001");
    assert_eq!(
        appel(&mut a, "locate", json!({"lat": 5, "lon": 5})),
        Value::Null
    );
    let m = appel(&mut a, "match", json!({"text": "Togoudo"}));
    assert_eq!(m["ambiguous"], true);
    assert_eq!(m["confidence"], "exact");
}

#[test]
fn ligne_en_liste_ou_en_objet() {
    let mut a = zz();
    let liste = appel(
        &mut a,
        "match_hierarchy",
        json!({"levels": ["Oueme test", "Abomey Calavy", "godome", "togoudo"]}),
    );
    let objet = appel(
        &mut a,
        "match_hierarchy",
        json!({"levels": {"2": "Cotonou", "3": "", "4": "Togoudo"}}),
    );
    assert_eq!(liste["code"], "ZZ010101001");
    assert_eq!(liste["levels"][3]["level"], 4);
    assert_eq!(objet["code"], "ZZ010201001");
}

#[test]
fn adresse() {
    let mut a = zz();
    let mut x = appel(&mut a, "address", json!({"code": "ZZ010101001"}));
    let pb = appel(&mut a, "validate", json!({"address": x.clone()}));
    assert_eq!(pb[0]["code"], "landmark_missing");
    x["landmark"] = json!("Après la pharmacie");
    assert_eq!(
        appel(&mut a, "validate", json!({"address": x.clone()})),
        json!([])
    );
    let t = appel(&mut a, "format", json!({"address": x, "style": "one_line"}));
    assert!(t.as_str().unwrap().contains("Togoudo"));
}

#[test]
fn erreurs_lisibles() {
    let mut a = zz();
    let e = |f: &str, v: Value| api::call(&mut zz(), f, &v).unwrap_err().0;
    assert_eq!(e("get", json!({})), "argument manquant : code");
    assert_eq!(
        e("locate", json!({"lat": "6", "lon": 2})),
        "lat : nombre attendu"
    );
    assert_eq!(e("bidule", json!({})), "fonction inconnue : bidule");
    assert!(e("format", json!({"address": {}})).starts_with("adresse invalide"));
    assert_eq!(
        api::call_json(&mut a, "get", "{\"code\": \"ZZ01\"}")[..6].to_string(),
        "{\"ok\":"
    );
    assert!(api::call_json(&mut a, "get", "{pas du json").starts_with("{\"error\":"));
}

#[test]
fn format_trop_recent_refuse() {
    let d = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/zz/");
    let lire = |f: &str| std::fs::read_to_string(format!("{d}{f}")).unwrap();
    let mut meta: Value = serde_json::from_str(&lire("metadata.json")).unwrap();
    meta["format_version"] = "9.0.0".into();
    let mut a = Adugbo::new();
    let e = api::call(
        &mut a,
        "load_files",
        &json!({"country": lire("country.json"), "metadata": meta.to_string(), "units": lire("units.json")}),
    )
    .unwrap_err();
    assert!(e.to_string().contains("mettez à jour adugbo"), "{e}");
}
