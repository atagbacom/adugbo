//! # Adugbo
//!
//! Découpage administratif jusqu'au village et au quartier : navigation dans la
//! hiérarchie, recherche tolérante aux fautes, passage d'un point GPS au lieu,
//! rattachement de noms mal écrits, validation d'adresse.
//!
//! Les données d'un pays sont un dossier produit par le pipeline Adugbo
//! (`country.json`, `metadata.json`, `units.json`, `places.json`,
//! `boundaries.geojson`), décrit dans `spec/FORMAT.md`.
//!
//! ```no_run
//! let mut a = adugbo::Adugbo::new();
//! a.load_dir("data/build/bj").unwrap();
//! assert_eq!(a.breadcrumb("BJ030104").unwrap(), "Atlantique > Abomey-Calavi > Godomey");
//! ```

pub mod address;
pub mod api;
pub mod geo;
pub mod matching;
pub mod model;
pub mod search;
pub mod text;

use std::collections::{BTreeMap, HashMap};
use std::fmt;
use std::path::{Path, PathBuf};

pub use address::{Address, AddressLocation, HierarchyEntry, Issue, Severity, Style};
pub use geo::{distance_m, BBox, Coord, Location, Nearby, Shape};
pub use matching::{Confidence, HierarchyMatch, Match};
pub use model::{AddressRules, CountrySchema, LevelSchema, Metadata, Place, Unit};
pub use search::{Hit, SearchOptions};

/// Erreur de chargement des données.
#[derive(Debug)]
pub enum Error {
    Io(PathBuf, std::io::Error),
    Json(String, serde_json::Error),
    Data(String),
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Error::Io(p, e) => write!(f, "lecture de {} : {e}", p.display()),
            Error::Json(n, e) => write!(f, "{n} : JSON invalide : {e}"),
            Error::Data(m) => write!(f, "données incohérentes : {m}"),
        }
    }
}

impl std::error::Error for Error {}

pub type Result<T> = std::result::Result<T, Error>;

/// Ce qu'il faut pour charger un pays sans passer par le disque (WebAssembly, paquets).
pub struct CountryFiles<'a> {
    pub country: &'a str,
    pub metadata: &'a str,
    pub units: &'a str,
    pub places: Option<&'a str>,
    pub boundaries: Option<&'a str>,
}

struct CountryData {
    schema: CountrySchema,
    metadata: Metadata,
}

/// Le moteur : un ou plusieurs pays chargés en mémoire.
#[derive(Default)]
pub struct Adugbo {
    units: Vec<Unit>,
    by_code: HashMap<String, usize>,
    children: HashMap<String, Vec<usize>>,
    places: Vec<Place>,
    countries: BTreeMap<String, CountryData>,
    search_index: Vec<search::Entry>,
    shapes: HashMap<String, geo::Shape>,
}

fn parse<T: serde::de::DeserializeOwned>(nom: &str, texte: &str) -> Result<T> {
    serde_json::from_str(texte).map_err(|e| Error::Json(nom.to_string(), e))
}

/// Format de données le plus récent que ce moteur sait lire (majeur, mineur).
pub const FORMAT: (u32, u32) = (0, 2);

/// Un fichier de format X.Y.Z se lit avec un moteur de version X.Y ou plus.
fn verifier_format(version: &str) -> Result<()> {
    let mut parties = version.split('.').map(|p| p.parse::<u32>());
    let (Some(Ok(majeur)), Some(Ok(mineur))) = (parties.next(), parties.next()) else {
        return Err(Error::Data(format!("format_version illisible : {version}")));
    };
    if (majeur, mineur) > FORMAT {
        return Err(Error::Data(format!(
            "données au format {version}, ce moteur lit jusqu'au format {}.{} : \
             mettez à jour adugbo ({majeur}.{mineur} ou plus)",
            FORMAT.0, FORMAT.1
        )));
    }
    Ok(())
}

fn lire(chemin: &Path) -> Result<String> {
    std::fs::read_to_string(chemin).map_err(|e| Error::Io(chemin.to_path_buf(), e))
}

impl Adugbo {
    pub fn new() -> Self {
        Self::default()
    }

    // ------------------------------------------------------------ chargement

    /// Charge le dossier d'un pays (par exemple `data/build/bj`).
    pub fn load_dir(&mut self, dossier: impl AsRef<Path>) -> Result<()> {
        let d = dossier.as_ref();
        let optionnel = |nom: &str| -> Result<Option<String>> {
            let p = d.join(nom);
            if p.exists() {
                lire(&p).map(Some)
            } else {
                Ok(None)
            }
        };
        let country = lire(&d.join("country.json"))?;
        let metadata = lire(&d.join("metadata.json"))?;
        let units = lire(&d.join("units.json"))?;
        let places = optionnel("places.json")?;
        let boundaries = optionnel("boundaries.geojson")?;
        self.load_files(CountryFiles {
            country: &country,
            metadata: &metadata,
            units: &units,
            places: places.as_deref(),
            boundaries: boundaries.as_deref(),
        })
    }

    /// Charge un pays à partir du contenu de ses fichiers.
    pub fn load_files(&mut self, f: CountryFiles<'_>) -> Result<()> {
        let schema: CountrySchema = parse("country.json", f.country)?;
        let metadata: Metadata = parse("metadata.json", f.metadata)?;
        verifier_format(&metadata.format_version)?;
        let units: Vec<Unit> = parse("units.json", f.units)?;
        let places: Vec<Place> = match f.places {
            Some(t) => parse("places.json", t)?,
            None => Vec::new(),
        };
        if schema.country != metadata.country {
            return Err(Error::Data(format!(
                "country.json ({}) et metadata.json ({}) ne parlent pas du même pays",
                schema.country, metadata.country
            )));
        }
        let pays = schema.country.clone();
        if self.countries.contains_key(&pays) {
            return Err(Error::Data(format!("pays déjà chargé : {pays}")));
        }
        for u in units {
            if u.country != pays {
                return Err(Error::Data(format!(
                    "{} n'appartient pas au pays {pays}",
                    u.code
                )));
            }
            if self.by_code.contains_key(&u.code) {
                return Err(Error::Data(format!("code en double : {}", u.code)));
            }
            self.by_code.insert(u.code.clone(), self.units.len());
            self.units.push(u);
        }
        self.places.extend(places);
        self.countries
            .insert(pays, CountryData { schema, metadata });
        if let Some(b) = f.boundaries {
            self.load_boundaries(b)?;
        }
        self.reindex()
    }

    fn reindex(&mut self) -> Result<()> {
        self.children.clear();
        for (i, u) in self.units.iter().enumerate() {
            if let Some(p) = &u.parent {
                if !self.by_code.contains_key(p) {
                    return Err(Error::Data(format!("{} : parent inconnu {p}", u.code)));
                }
                self.children.entry(p.clone()).or_default().push(i);
            }
        }
        let units = &self.units;
        for v in self.children.values_mut() {
            v.sort_by(|a, b| units[*a].code.cmp(&units[*b].code));
        }
        self.rebuild_search_index();
        Ok(())
    }

    /// Pays chargés (codes ISO à deux lettres, en minuscules).
    pub fn countries(&self) -> Vec<&str> {
        self.countries.keys().map(String::as_str).collect()
    }

    /// Configuration d'un pays : niveaux, libellés, règles d'adresse.
    pub fn schema(&self, country: &str) -> Option<&CountrySchema> {
        self.countries.get(country).map(|c| &c.schema)
    }

    /// Version et provenance des données d'un pays.
    pub fn data_version(&self, country: &str) -> Option<&Metadata> {
        self.countries.get(country).map(|c| &c.metadata)
    }

    // ------------------------------------------------------------ navigation

    /// Le lieu qui porte ce code, actif ou non.
    pub fn get(&self, code: &str) -> Option<&Unit> {
        self.by_code.get(code).map(|i| &self.units[*i])
    }

    /// Subdivisions directes actives, dans l'ordre des codes.
    pub fn children(&self, code: &str) -> Vec<&Unit> {
        self.children
            .get(code)
            .map(|v| {
                v.iter()
                    .map(|i| &self.units[*i])
                    .filter(|u| u.active)
                    .collect()
            })
            .unwrap_or_default()
    }

    /// Niveau supérieur.
    pub fn parent(&self, code: &str) -> Option<&Unit> {
        self.get(code)?.parent.as_deref().and_then(|p| self.get(p))
    }

    /// Toute la lignée, du parent direct jusqu'au pays.
    pub fn ancestors(&self, code: &str) -> Vec<&Unit> {
        let mut sortie = Vec::new();
        let mut courant = self.parent(code);
        while let Some(u) = courant {
            sortie.push(u);
            courant = self.parent(&u.code);
        }
        sortie
    }

    /// Lieux actifs situés sous `code`, à tous les niveaux ou à un niveau donné.
    pub fn descendants(&self, code: &str, level: Option<u8>) -> Vec<&Unit> {
        let mut sortie = Vec::new();
        let mut pile: Vec<&Unit> = self.children(code).into_iter().rev().collect();
        while let Some(u) = pile.pop() {
            if level.map_or(true, |l| u.level == l) {
                sortie.push(u);
            }
            if level.map_or(true, |l| u.level < l) {
                pile.extend(self.children(&u.code).into_iter().rev());
            }
        }
        sortie
    }

    /// Tous les lieux actifs d'un niveau, dans l'ordre des codes.
    pub fn level(&self, country: &str, level: u8) -> Vec<&Unit> {
        let mut v: Vec<&Unit> = self
            .units
            .iter()
            .filter(|u| u.active && u.country == country && u.level == level)
            .collect();
        v.sort_by(|a, b| a.code.cmp(&b.code));
        v
    }

    /// Les autres lieux actifs du même parent.
    pub fn siblings(&self, code: &str) -> Vec<&Unit> {
        match self.get(code).and_then(|u| u.parent.as_deref()) {
            Some(p) => self
                .children(p)
                .into_iter()
                .filter(|u| u.code != code)
                .collect(),
            None => Vec::new(),
        }
    }

    /// Fil d'Ariane sans le pays : « Atlantique > Abomey-Calavi > Godomey > Togoudo ».
    pub fn breadcrumb(&self, code: &str) -> Option<String> {
        let u = self.get(code)?;
        let mut noms: Vec<&str> = self
            .ancestors(code)
            .into_iter()
            .filter(|a| a.level > 0)
            .map(|a| a.name.as_str())
            .collect();
        noms.reverse();
        if u.level > 0 {
            noms.push(&u.name);
        }
        Some(noms.join(" > "))
    }

    /// Code actuel d'un lieu : suit `replaced_by` tant que le lieu est inactif.
    pub fn resolve(&self, code: &str) -> Option<&Unit> {
        let mut u = self.get(code)?;
        let mut sauts = 0;
        while !u.active {
            u = self.get(u.replaced_by.as_deref()?)?;
            sauts += 1;
            if sauts > 32 {
                return None;
            }
        }
        Some(u)
    }

    /// Lieux-dits rattachés à un lieu administratif.
    pub fn places_in(&self, code: &str) -> Vec<&Place> {
        self.places.iter().filter(|p| p.unit == code).collect()
    }

    /// Tous les lieux, actifs ou non (pour les exports et les paquets).
    pub fn units(&self) -> &[Unit] {
        &self.units
    }

    pub fn places(&self) -> &[Place] {
        &self.places
    }
}
