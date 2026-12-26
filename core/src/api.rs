//! Le moteur en JSON : un nom de fonction, des arguments nommés, une réponse.
//!
//! C'est la forme commune à toutes les liaisons qui ne parlent pas Rust
//! directement (WebAssembly pour JavaScript, serveur HTTP) : les réponses ont
//! la même forme partout, et la même que celle du paquet Python.
//!
//! ```
//! use serde_json::json;
//! let mut a = adugbo::Adugbo::new();
//! let r = adugbo::api::call(&mut a, "countries", &json!({})).unwrap();
//! assert_eq!(r, json!([]));
//! assert!(adugbo::api::call(&mut a, "inconnue", &json!({})).is_err());
//! ```
//!
//! Les fonctions et leurs arguments sont ceux de `spec/FONCTIONS.md` ; les
//! coordonnées s'appellent `lat` et `lon`. `match` est accepté pour `match_name`.

use std::collections::BTreeMap;

use serde_json::{json, Map, Value};

use crate::{
    Address, Adugbo, Confidence, CountryFiles, Hit, Match, Nearby, SearchOptions, Style, Unit,
};

/// Erreur d'appel : fonction inconnue, argument manquant ou invalide, données refusées.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ApiError(pub String);

impl std::fmt::Display for ApiError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for ApiError {}

type R = Result<Value, ApiError>;

fn err(m: impl Into<String>) -> ApiError {
    ApiError(m.into())
}

// ------------------------------------------------------------------ réponses

/// Une unité telle qu'elle est dans `units.json`.
pub fn unit(u: &Unit) -> Value {
    serde_json::to_value(u).unwrap_or(Value::Null)
}

pub fn units(v: Vec<&Unit>) -> Value {
    Value::Array(v.into_iter().map(unit).collect())
}

/// Un résultat de recherche : l'unité, plus `score`, `matched` et `exact`.
pub fn hit(h: &Hit<'_>) -> Value {
    let mut v = unit(h.unit);
    if let Value::Object(o) = &mut v {
        o.insert("score".into(), json!(h.score));
        o.insert("matched".into(), json!(h.matched));
        o.insert("exact".into(), json!(h.exact));
    }
    v
}

pub fn confidence(c: Confidence) -> &'static str {
    match c {
        Confidence::Exact => "exact",
        Confidence::High => "high",
        Confidence::Low => "low",
        Confidence::None => "none",
    }
}

/// Un rattachement : `best`, `alternatives`, `ambiguous`, `confidence`.
pub fn matched(m: &Match<'_>) -> Value {
    json!({
        "best": m.best.as_ref().map(hit),
        "alternatives": m.alternatives.iter().map(hit).collect::<Vec<_>>(),
        "ambiguous": m.ambiguous,
        "confidence": confidence(m.confidence),
    })
}

pub fn nearby(n: &Nearby<'_>) -> Value {
    json!({ "unit": unit(n.unit), "distance_m": n.distance_m })
}

// ------------------------------------------------------------------ arguments

struct Args<'a>(&'a Map<String, Value>);

impl<'a> Args<'a> {
    fn opt(&self, k: &str) -> Option<&'a Value> {
        self.0.get(k).filter(|v| !v.is_null())
    }
    fn str(&self, k: &str) -> Result<&'a str, ApiError> {
        self.opt_str(k)?
            .ok_or_else(|| err(format!("argument manquant : {k}")))
    }
    fn opt_str(&self, k: &str) -> Result<Option<&'a str>, ApiError> {
        self.opt(k)
            .map(|v| {
                v.as_str()
                    .ok_or_else(|| err(format!("{k} : texte attendu")))
            })
            .transpose()
    }
    fn f64(&self, k: &str) -> Result<f64, ApiError> {
        self.opt(k)
            .ok_or_else(|| err(format!("argument manquant : {k}")))?
            .as_f64()
            .ok_or_else(|| err(format!("{k} : nombre attendu")))
    }
    fn opt_u64(&self, k: &str) -> Result<Option<u64>, ApiError> {
        self.opt(k)
            .map(|v| {
                v.as_u64()
                    .ok_or_else(|| err(format!("{k} : entier positif attendu")))
            })
            .transpose()
    }
    fn opt_level(&self, k: &str) -> Result<Option<u8>, ApiError> {
        self.opt_u64(k)?
            .map(|n| u8::try_from(n).map_err(|_| err(format!("{k} : niveau trop grand"))))
            .transpose()
    }
    fn level(&self, k: &str) -> Result<u8, ApiError> {
        self.opt_level(k)?
            .ok_or_else(|| err(format!("argument manquant : {k}")))
    }
    fn usize_or(&self, k: &str, defaut: usize) -> Result<usize, ApiError> {
        Ok(self.opt_u64(k)?.map_or(defaut, |n| n as usize))
    }
    fn bool_or(&self, k: &str, defaut: bool) -> Result<bool, ApiError> {
        self.opt(k).map_or(Ok(defaut), |v| {
            v.as_bool()
                .ok_or_else(|| err(format!("{k} : vrai ou faux attendu")))
        })
    }
    fn options(&self, limite: usize) -> Result<SearchOptions, ApiError> {
        Ok(SearchOptions {
            level: self.opt_level("level")?,
            within: self.opt_str("within")?.map(String::from),
            country: self.opt_str("country")?.map(String::from),
            limit: self.usize_or("limit", limite)?,
            include_inactive: self.bool_or("include_inactive", false)?,
        })
    }
    fn address(&self) -> Result<Address, ApiError> {
        let v = self
            .opt("address")
            .ok_or_else(|| err("argument manquant : address"))?;
        serde_json::from_value(v.clone()).map_err(|e| err(format!("adresse invalide : {e}")))
    }
}

/// Niveaux d'une ligne : `{"1": "Atlantique", "2": "Abomey-Calavi"}` ou
/// `["Atlantique", "Abomey-Calavi"]` (à partir du niveau 1). Les cases vides sont ignorées.
fn niveaux(v: &Value) -> Result<BTreeMap<u8, String>, ApiError> {
    let paires: Vec<(u8, &Value)> = match v {
        Value::Object(o) => o
            .iter()
            .map(|(k, x)| {
                k.parse::<u8>()
                    .map(|n| (n, x))
                    .map_err(|_| err(format!("niveau invalide : {k}")))
            })
            .collect::<Result<_, _>>()?,
        Value::Array(a) => a
            .iter()
            .enumerate()
            .map(|(i, x)| (i as u8 + 1, x))
            .collect(),
        _ => return Err(err("levels : objet {niveau: nom} ou liste de noms attendu")),
    };
    Ok(paires
        .into_iter()
        .filter_map(|(n, x)| match x {
            Value::String(s) if !s.trim().is_empty() => Some((n, s.trim().to_string())),
            Value::Number(x) => Some((n, x.to_string())),
            _ => None,
        })
        .collect())
}

fn style(s: Option<&str>) -> Result<Style, ApiError> {
    Ok(match s.unwrap_or("short") {
        "short" => Style::Short,
        "long" => Style::Long,
        "one_line" => Style::OneLine,
        "label" => Style::Label,
        autre => {
            return Err(err(format!(
                "style inconnu : {autre} (short, long, one_line, label)"
            )))
        }
    })
}

// ------------------------------------------------------------------ appel

/// Appelle la fonction `method` avec des arguments nommés (`args` est un objet JSON).
pub fn call(a: &mut Adugbo, method: &str, args: &Value) -> R {
    let vide = Map::new();
    let o = match args {
        Value::Object(o) => o,
        Value::Null => &vide,
        _ => return Err(err("les arguments doivent être un objet JSON")),
    };
    let x = Args(o);
    if method == "load_files" {
        let f = CountryFiles {
            country: x.str("country")?,
            metadata: x.str("metadata")?,
            units: x.str("units")?,
            places: x.opt_str("places")?,
            boundaries: x.opt_str("boundaries")?,
        };
        a.load_files(f).map_err(|e| err(e.to_string()))?;
        return Ok(Value::Null);
    }
    let a: &Adugbo = a;
    Ok(match method {
        // données
        "countries" => json!(a.countries()),
        "schema" => serde_json::to_value(a.schema(x.str("country")?)).unwrap_or(Value::Null),
        "data_version" => {
            serde_json::to_value(a.data_version(x.str("country")?)).unwrap_or(Value::Null)
        }

        // navigation
        "get" => a.get(x.str("code")?).map_or(Value::Null, unit),
        "children" => units(a.children(x.str("code")?)),
        "parent" => a.parent(x.str("code")?).map_or(Value::Null, unit),
        "ancestors" => units(a.ancestors(x.str("code")?)),
        "descendants" => units(a.descendants(x.str("code")?, x.opt_level("level")?)),
        "level" => units(a.level(x.str("country")?, x.level("level")?)),
        "siblings" => units(a.siblings(x.str("code")?)),
        "breadcrumb" => json!(a.breadcrumb(x.str("code")?)),
        "resolve" => a.resolve(x.str("code")?).map_or(Value::Null, unit),
        "places_in" => serde_json::to_value(a.places_in(x.str("code")?)).unwrap_or(Value::Null),

        // recherche
        "search" => Value::Array(
            a.search(x.str("text")?, &x.options(10)?)
                .iter()
                .map(hit)
                .collect(),
        ),
        "autocomplete" => Value::Array(
            a.autocomplete(x.str("text")?, x.usize_or("limit", 10)?)
                .iter()
                .map(hit)
                .collect(),
        ),

        // GPS
        "locate" => match a.locate(x.f64("lat")?, x.f64("lon")?) {
            None => Value::Null,
            Some(l) => json!({
                "country": l.country,
                "units": l.units.iter().map(|u| unit(u)).collect::<Vec<_>>(),
                "nearest": l.nearest.as_ref().map(nearby),
                "inside": l.inside,
            }),
        },
        "contains" => json!(a.contains(x.str("code")?, x.f64("lat")?, x.f64("lon")?)),
        "boundary" => a
            .boundary(x.str("code")?)
            .map_or(Value::Null, |s| s.to_geojson()),
        "bbox" => serde_json::to_value(a.bbox(x.str("code")?)).unwrap_or(Value::Null),
        "centroid" => serde_json::to_value(a.centroid(x.str("code")?)).unwrap_or(Value::Null),
        "nearest" => Value::Array(
            a.nearest(
                x.f64("lat")?,
                x.f64("lon")?,
                x.level("level")?,
                x.usize_or("n", 5)?,
            )
            .iter()
            .map(nearby)
            .collect(),
        ),
        "within_radius" => Value::Array(
            a.within_radius(
                x.f64("lat")?,
                x.f64("lon")?,
                x.f64("km")?,
                x.opt_level("level")?,
            )
            .iter()
            .map(nearby)
            .collect(),
        ),
        "distance" => json!(a.distance(x.str("a")?, x.str("b")?)),

        // rattachement
        "normalize" => json!(a.normalize(x.str("text")?, x.opt_level("level")?)),
        "phonetic_key" => json!(crate::text::phonetic_key(x.str("text")?)),
        "match" | "match_name" => matched(&a.match_name(x.str("text")?, &x.options(10)?)),
        "match_hierarchy" => {
            let n = niveaux(
                x.opt("levels")
                    .ok_or_else(|| err("argument manquant : levels"))?,
            )?;
            let m = a.match_hierarchy(&n, x.opt_str("country")?);
            json!({
                "code": m.code,
                "consistent": m.consistent,
                "levels": m.levels.iter().map(|(n, v)| {
                    let mut r = matched(v);
                    r["level"] = json!(n);
                    r
                }).collect::<Vec<_>>(),
                "issues": m.issues,
            })
        }
        "match_batch" => {
            let textes: Vec<String> = match x.opt("texts") {
                Some(Value::Array(t)) => t
                    .iter()
                    .map(|v| v.as_str().unwrap_or_default().to_string())
                    .collect(),
                _ => return Err(err("texts : liste de textes attendue")),
            };
            Value::Array(
                a.match_batch(&textes, &x.options(10)?)
                    .iter()
                    .map(matched)
                    .collect(),
            )
        }

        // adresses
        "address" => a
            .address(x.str("code")?)
            .map_or(Value::Null, |v| a.to_json(&v)),
        "required_fields" => json!(a.required_fields(x.str("country")?)),
        "validate" => serde_json::to_value(a.validate(&x.address()?)).unwrap_or(Value::Null),
        "format" => json!(a.format(&x.address()?, style(x.opt_str("style")?)?)),

        autre => return Err(err(format!("fonction inconnue : {autre}"))),
    })
}

/// [`call`] de bout en bout en texte : `{"ok": réponse}` ou `{"error": "message"}`.
/// C'est ce que renvoie le module WebAssembly.
pub fn call_json(a: &mut Adugbo, method: &str, args: &str) -> String {
    let r = if args.trim().is_empty() {
        call(a, method, &Value::Null)
    } else {
        match serde_json::from_str::<Value>(args) {
            Ok(v) => call(a, method, &v),
            Err(e) => Err(err(format!("arguments : JSON invalide : {e}"))),
        }
    };
    match r {
        Ok(v) => json!({ "ok": v }).to_string(),
        Err(e) => json!({ "error": e.0 }).to_string(),
    }
}
