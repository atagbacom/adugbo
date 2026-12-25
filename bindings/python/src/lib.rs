//! Liaison Python du moteur Adugbo. L'API publique est dans `python/adugbo/__init__.py` ;
//! ce module rend des dictionnaires et des listes Python ordinaires.

use std::collections::BTreeMap;

use adugbo::{Address, Adugbo, Confidence, Hit, Match, SearchOptions, Style, Unit};
use pyo3::exceptions::{PyFileNotFoundError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyList, PyString};
use serde_json::{json, Value};

fn erreur(e: adugbo::Error) -> PyErr {
    match e {
        adugbo::Error::Io(..) => PyFileNotFoundError::new_err(e.to_string()),
        _ => PyValueError::new_err(e.to_string()),
    }
}

/// JSON → objets Python.
fn py<'py>(p: Python<'py>, v: &Value) -> PyResult<Bound<'py, PyAny>> {
    Ok(match v {
        Value::Null => p.None().into_bound(p),
        Value::Bool(b) => PyBool::new(p, *b).to_owned().into_any(),
        Value::Number(n) => {
            if let Some(i) = n.as_i64() {
                i.into_pyobject(p)?.into_any()
            } else if let Some(u) = n.as_u64() {
                u.into_pyobject(p)?.into_any()
            } else {
                n.as_f64().unwrap_or(f64::NAN).into_pyobject(p)?.into_any()
            }
        }
        Value::String(s) => PyString::new(p, s).into_any(),
        Value::Array(a) => {
            let l = PyList::empty(p);
            for x in a {
                l.append(py(p, x)?)?;
            }
            l.into_any()
        }
        Value::Object(o) => {
            let d = PyDict::new(p);
            for (k, x) in o {
                d.set_item(k, py(p, x)?)?;
            }
            d.into_any()
        }
    })
}

fn unite(u: &Unit) -> Value {
    serde_json::to_value(u).unwrap_or(Value::Null)
}

fn unites(v: Vec<&Unit>) -> Value {
    Value::Array(v.into_iter().map(unite).collect())
}

fn resultat(h: &Hit<'_>) -> Value {
    let mut v = unite(h.unit);
    if let Value::Object(o) = &mut v {
        o.insert("score".into(), json!(h.score));
        o.insert("matched".into(), json!(h.matched));
        o.insert("exact".into(), json!(h.exact));
    }
    v
}

fn confiance(c: Confidence) -> &'static str {
    match c {
        Confidence::Exact => "exact",
        Confidence::High => "high",
        Confidence::Low => "low",
        Confidence::None => "none",
    }
}

fn rattachement(m: &Match<'_>) -> Value {
    json!({
        "best": m.best.as_ref().map(resultat),
        "alternatives": m.alternatives.iter().map(resultat).collect::<Vec<_>>(),
        "ambiguous": m.ambiguous,
        "confidence": confiance(m.confidence),
    })
}

fn options(
    level: Option<u8>,
    within: Option<String>,
    country: Option<String>,
    limit: usize,
    include_inactive: bool,
) -> SearchOptions {
    SearchOptions {
        level,
        within,
        country,
        limit,
        include_inactive,
    }
}

fn adresse(texte: &str) -> PyResult<Address> {
    serde_json::from_str(texte)
        .map_err(|e| PyValueError::new_err(format!("adresse invalide : {e}")))
}

/// Le moteur Adugbo (couche basse ; utiliser `adugbo.Adugbo`).
#[pyclass(module = "adugbo._adugbo")]
struct Moteur {
    a: Adugbo,
}

#[pymethods]
impl Moteur {
    #[new]
    fn new() -> Self {
        Moteur { a: Adugbo::new() }
    }

    fn load_dir(&mut self, dossier: &str) -> PyResult<()> {
        self.a.load_dir(dossier).map_err(erreur)
    }

    #[pyo3(signature = (country, metadata, units, places=None, boundaries=None))]
    fn load_files(
        &mut self,
        country: &str,
        metadata: &str,
        units: &str,
        places: Option<&str>,
        boundaries: Option<&str>,
    ) -> PyResult<()> {
        self.a
            .load_files(adugbo::CountryFiles {
                country,
                metadata,
                units,
                places,
                boundaries,
            })
            .map_err(erreur)
    }

    fn countries(&self) -> Vec<String> {
        self.a.countries().into_iter().map(String::from).collect()
    }

    fn schema<'py>(&self, p: Python<'py>, country: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &serde_json::to_value(self.a.schema(country)).unwrap_or(Value::Null),
        )
    }

    fn data_version<'py>(&self, p: Python<'py>, country: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &serde_json::to_value(self.a.data_version(country)).unwrap_or(Value::Null),
        )
    }

    // ---------------------------------------------------------------- navigation

    fn get<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &self.a.get(code).map_or(Value::Null, unite))
    }

    fn children<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &unites(self.a.children(code)))
    }

    fn parent<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &self.a.parent(code).map_or(Value::Null, unite))
    }

    fn ancestors<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &unites(self.a.ancestors(code)))
    }

    #[pyo3(signature = (code, level=None))]
    fn descendants<'py>(
        &self,
        p: Python<'py>,
        code: &str,
        level: Option<u8>,
    ) -> PyResult<Bound<'py, PyAny>> {
        py(p, &unites(self.a.descendants(code, level)))
    }

    fn level<'py>(&self, p: Python<'py>, country: &str, level: u8) -> PyResult<Bound<'py, PyAny>> {
        py(p, &unites(self.a.level(country, level)))
    }

    fn siblings<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &unites(self.a.siblings(code)))
    }

    fn breadcrumb(&self, code: &str) -> Option<String> {
        self.a.breadcrumb(code)
    }

    fn resolve<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(p, &self.a.resolve(code).map_or(Value::Null, unite))
    }

    fn places_in<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &serde_json::to_value(self.a.places_in(code)).unwrap_or(Value::Null),
        )
    }

    // ---------------------------------------------------------------- recherche

    #[pyo3(signature = (text, level=None, within=None, country=None, limit=10, include_inactive=false))]
    // Chaque argument est un paramètre nommé côté Python : search(text, level=..., within=...).
    #[allow(clippy::too_many_arguments)]
    fn search<'py>(
        &self,
        p: Python<'py>,
        text: &str,
        level: Option<u8>,
        within: Option<String>,
        country: Option<String>,
        limit: usize,
        include_inactive: bool,
    ) -> PyResult<Bound<'py, PyAny>> {
        let o = options(level, within, country, limit, include_inactive);
        py(
            p,
            &Value::Array(self.a.search(text, &o).iter().map(resultat).collect()),
        )
    }

    #[pyo3(signature = (text, limit=10))]
    fn autocomplete<'py>(
        &self,
        p: Python<'py>,
        text: &str,
        limit: usize,
    ) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &Value::Array(
                self.a
                    .autocomplete(text, limit)
                    .iter()
                    .map(resultat)
                    .collect(),
            ),
        )
    }

    // ---------------------------------------------------------------- GPS

    fn locate<'py>(&self, p: Python<'py>, lat: f64, lon: f64) -> PyResult<Bound<'py, PyAny>> {
        let v = match self.a.locate(lat, lon) {
            None => Value::Null,
            Some(l) => json!({
                "country": l.country,
                "units": l.units.iter().map(|u| unite(u)).collect::<Vec<_>>(),
                "nearest": l.nearest.as_ref().map(|n| json!({ "unit": unite(n.unit), "distance_m": n.distance_m })),
                "inside": l.inside,
            }),
        };
        py(p, &v)
    }

    fn contains(&self, code: &str, lat: f64, lon: f64) -> Option<bool> {
        self.a.contains(code, lat, lon)
    }

    fn boundary<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &self
                .a
                .boundary(code)
                .map_or(Value::Null, |s| s.to_geojson()),
        )
    }

    fn bbox<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &serde_json::to_value(self.a.bbox(code)).unwrap_or(Value::Null),
        )
    }

    fn centroid<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &serde_json::to_value(self.a.centroid(code)).unwrap_or(Value::Null),
        )
    }

    #[pyo3(signature = (lat, lon, level, n=5))]
    fn nearest<'py>(
        &self,
        p: Python<'py>,
        lat: f64,
        lon: f64,
        level: u8,
        n: usize,
    ) -> PyResult<Bound<'py, PyAny>> {
        let v = self.a.nearest(lat, lon, level, n);
        py(
            p,
            &Value::Array(
                v.iter()
                    .map(|x| json!({ "unit": unite(x.unit), "distance_m": x.distance_m }))
                    .collect(),
            ),
        )
    }

    #[pyo3(signature = (lat, lon, km, level=None))]
    fn within_radius<'py>(
        &self,
        p: Python<'py>,
        lat: f64,
        lon: f64,
        km: f64,
        level: Option<u8>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let v = self.a.within_radius(lat, lon, km, level);
        py(
            p,
            &Value::Array(
                v.iter()
                    .map(|x| json!({ "unit": unite(x.unit), "distance_m": x.distance_m }))
                    .collect(),
            ),
        )
    }

    fn distance(&self, a: &str, b: &str) -> Option<f64> {
        self.a.distance(a, b)
    }

    // ---------------------------------------------------------------- rattachement

    #[pyo3(signature = (text, level=None))]
    fn normalize(&self, text: &str, level: Option<u8>) -> Option<String> {
        self.a.normalize(text, level)
    }

    #[pyo3(signature = (text, level=None, within=None, country=None))]
    fn match_name<'py>(
        &self,
        p: Python<'py>,
        text: &str,
        level: Option<u8>,
        within: Option<String>,
        country: Option<String>,
    ) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &rattachement(
                &self
                    .a
                    .match_name(text, &options(level, within, country, 10, false)),
            ),
        )
    }

    #[pyo3(signature = (levels, country=None))]
    fn match_hierarchy<'py>(
        &self,
        p: Python<'py>,
        levels: BTreeMap<u8, String>,
        country: Option<&str>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let m = self.a.match_hierarchy(&levels, country);
        let v = json!({
            "code": m.code,
            "consistent": m.consistent,
            "levels": m.levels.iter().map(|(n, x)| {
                let mut r = rattachement(x);
                r["level"] = json!(n);
                r
            }).collect::<Vec<_>>(),
            "issues": m.issues,
        });
        py(p, &v)
    }

    #[pyo3(signature = (texts, level=None, within=None, country=None))]
    fn match_batch<'py>(
        &self,
        p: Python<'py>,
        texts: Vec<String>,
        level: Option<u8>,
        within: Option<String>,
        country: Option<String>,
    ) -> PyResult<Bound<'py, PyAny>> {
        let r = self
            .a
            .match_batch(&texts, &options(level, within, country, 10, false));
        py(p, &Value::Array(r.iter().map(rattachement).collect()))
    }

    // ---------------------------------------------------------------- adresses

    fn address<'py>(&self, p: Python<'py>, code: &str) -> PyResult<Bound<'py, PyAny>> {
        py(
            p,
            &self
                .a
                .address(code)
                .map_or(Value::Null, |x| self.a.to_json(&x)),
        )
    }

    fn required_fields(&self, country: &str) -> Vec<String> {
        self.a
            .required_fields(country)
            .into_iter()
            .map(String::from)
            .collect()
    }

    fn validate<'py>(&self, p: Python<'py>, address_json: &str) -> PyResult<Bound<'py, PyAny>> {
        let a = adresse(address_json)?;
        py(
            p,
            &serde_json::to_value(self.a.validate(&a)).unwrap_or(Value::Null),
        )
    }

    #[pyo3(signature = (address_json, style="short"))]
    fn format(&self, address_json: &str, style: &str) -> PyResult<String> {
        let s = match style {
            "short" => Style::Short,
            "long" => Style::Long,
            "one_line" => Style::OneLine,
            "label" => Style::Label,
            autre => {
                return Err(PyValueError::new_err(format!(
                    "style inconnu : {autre} (short, long, one_line, label)"
                )))
            }
        };
        Ok(self.a.format(&adresse(address_json)?, s))
    }
}

#[pymodule]
fn _adugbo(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<Moteur>()?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    Ok(())
}
