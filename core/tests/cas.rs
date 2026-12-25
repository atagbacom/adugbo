//! Cas partagés `spec/tests/cas.json`, exécutés sur `data/build/bj`.
//!
//! Ignorés si les données ne sont pas fabriquées (`make donnees`).
//! Avec ADUGBO_CAS_COMPLETS=1 (CI), un appel non pris en charge fait échouer le test.

use std::collections::BTreeMap;
use std::path::PathBuf;

use adugbo::{Adugbo, SearchOptions};
use serde_json::{json, Value};

fn racine() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..")
}

fn codes(v: Vec<&adugbo::Unit>) -> Value {
    json!({ "codes": v.iter().map(|u| u.code.as_str()).collect::<Vec<_>>() })
}

fn options_recherche(o: &Value) -> SearchOptions {
    SearchOptions {
        level: o.get("level").and_then(Value::as_u64).map(|l| l as u8),
        within: o.get("within").and_then(Value::as_str).map(String::from),
        limit: 20,
        ..Default::default()
    }
}

/// Exécute un cas ; `None` si l'appel n'est pas encore pris en charge.
/// `expect` sert à choisir la forme de la réponse (premier résultat, ou présence d'une liste).
fn executer(
    a: &Adugbo,
    call: &str,
    args: &[Value],
    options: &Value,
    expect: &Value,
) -> Option<Value> {
    let s = |i: usize| args[i].as_str().unwrap();
    Some(match call {
        "get" => match a.get(s(0)) {
            Some(u) => json!({ "name": u.name, "level": u.level, "parent": u.parent }),
            None => Value::Null,
        },
        "children" => codes(a.children(s(0))),
        "parent" => json!({ "code": a.parent(s(0)).map(|u| u.code.as_str()) }),
        "ancestors" => codes(a.ancestors(s(0))),
        "breadcrumb" => json!(a.breadcrumb(s(0))),
        "level" => json!({ "count": a.level(s(0), args[1].as_u64().unwrap() as u8).len() }),
        "contains" => json!(a.contains(s(0), args[1].as_f64().unwrap(), args[2].as_f64().unwrap())),
        "locate" => match a.locate(args[0].as_f64().unwrap(), args[1].as_f64().unwrap()) {
            None => Value::Null,
            Some(l) => {
                let niveaux: serde_json::Map<String, Value> = l
                    .units
                    .iter()
                    .map(|u| (u.level.to_string(), json!(u.code)))
                    .collect();
                json!({ "codes": niveaux, "nearest": l.nearest.map(|n| n.unit.code.as_str()) })
            }
        },
        "normalize" => json!(a.normalize(
            s(0),
            options
                .get("level")
                .and_then(Value::as_u64)
                .map(|l| l as u8)
        )),
        "match_hierarchy" => {
            let niveaux: BTreeMap<u8, String> = args[0]
                .as_object()
                .unwrap()
                .iter()
                .map(|(k, v)| (k.parse().unwrap(), v.as_str().unwrap().to_string()))
                .collect();
            let m = a.match_hierarchy(&niveaux, None);
            let mut r = serde_json::Map::new();
            if expect.get("code").is_some() {
                r.insert("code".into(), json!(m.code));
            }
            r.insert("consistent".into(), json!(m.consistent));
            Value::Object(r)
        }
        "search" => {
            let hits = a.search(s(0), &options_recherche(options));
            let trouves: Vec<&str> = hits.iter().map(|h| h.unit.code.as_str()).collect();
            let mut r = serde_json::Map::new();
            if expect.get("first").is_some() {
                r.insert("first".into(), json!(trouves.first()));
            }
            if let Some(liste) = expect.get("contains").and_then(Value::as_array) {
                let presents: Vec<&Value> = liste
                    .iter()
                    .filter(|c| trouves.contains(&c.as_str().unwrap()))
                    .collect();
                r.insert("contains".into(), json!(presents));
            }
            Value::Object(r)
        }
        _ => return None,
    })
}

#[test]
fn cas_partages() {
    let donnees = racine().join("data/build/bj");
    if !donnees.join("units.json").exists() {
        eprintln!("données du Bénin non fabriquées : cas ignorés");
        return;
    }
    let mut a = Adugbo::new();
    a.load_dir(&donnees)
        .expect("chargement des données du Bénin");
    let texte = std::fs::read_to_string(racine().join("spec/tests/cas.json")).unwrap();
    let cas: Value = serde_json::from_str(&texte).unwrap();

    let mut echecs = Vec::new();
    let mut non_pris = Vec::new();
    for c in cas["cases"].as_array().unwrap() {
        let id = c["id"].as_str().unwrap();
        let args = c["args"].as_array().unwrap();
        let options = c.get("options").cloned().unwrap_or(Value::Null);
        match executer(
            &a,
            c["call"].as_str().unwrap(),
            args,
            &options,
            &c["expect"],
        ) {
            None => non_pris.push(id.to_string()),
            Some(obtenu) => {
                if obtenu != c["expect"] {
                    echecs.push(format!("{id} : attendu {}, obtenu {obtenu}", c["expect"]));
                }
            }
        }
    }
    if !non_pris.is_empty() {
        eprintln!("cas non encore pris en charge : {}", non_pris.join(", "));
    }
    assert!(echecs.is_empty(), "cas en échec :\n{}", echecs.join("\n"));
    if std::env::var("ADUGBO_CAS_COMPLETS").is_ok() {
        assert!(
            non_pris.is_empty(),
            "cas non pris en charge : {}",
            non_pris.join(", ")
        );
    }
}
