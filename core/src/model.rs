//! Structures lues dans les fichiers d'un pays (voir `spec/FORMAT.md`).

use std::collections::BTreeMap;

use serde::{Deserialize, Serialize};

/// Un niveau du découpage administratif : pays, département, commune, arrondissement, village…
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Unit {
    pub code: String,
    pub country: String,
    pub level: u8,
    pub kind: String,
    pub name: String,
    pub parent: Option<String>,
    #[serde(default)]
    pub aliases: Vec<String>,
    #[serde(default)]
    pub names: BTreeMap<String, String>,
    /// [longitude, latitude]. Absent (`null`) pour un village connu par la loi
    /// mais pas encore localisé : il reste trouvable par son nom et son parent,
    /// pas par GPS.
    #[serde(default)]
    pub center: Option<[f64; 2]>,
    pub has_boundary: bool,
    pub active: bool,
    pub replaced_by: Option<String>,
    pub population: Option<u64>,
    pub population_year: Option<i32>,
    pub verified: bool,
    #[serde(default)]
    pub sources: BTreeMap<String, String>,
}

impl Unit {
    /// (latitude, longitude) du point représentatif, s'il est connu.
    pub fn lat_lon(&self) -> Option<(f64, f64)> {
        self.center.map(|[lon, lat]| (lat, lon))
    }
}

/// Un lieu nommé hors découpage officiel (hameau, lieu-dit, agglomération).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Place {
    pub id: String,
    pub country: String,
    pub kind: String,
    pub name: String,
    /// Lieu administratif le plus fin qui le contient.
    pub unit: String,
    #[serde(default)]
    pub aliases: Vec<String>,
    #[serde(default)]
    pub names: BTreeMap<String, String>,
    pub center: [f64; 2],
    #[serde(default)]
    pub sources: BTreeMap<String, String>,
}

/// Configuration d'un pays (`country.json`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CountrySchema {
    pub country: String,
    pub name: String,
    #[serde(default)]
    pub names: BTreeMap<String, String>,
    pub levels: Vec<LevelSchema>,
    pub address: AddressRules,
}

impl CountrySchema {
    pub fn max_level(&self) -> u8 {
        self.levels.iter().map(|l| l.level).max().unwrap_or(0)
    }
    pub fn level(&self, level: u8) -> Option<&LevelSchema> {
        self.levels.iter().find(|l| l.level == level)
    }
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LevelSchema {
    pub level: u8,
    pub kind: String,
    #[serde(default)]
    pub kinds: Vec<String>,
    pub label: String,
    pub label_plural: String,
    pub has_boundary: bool,
    pub code_digits: u8,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct AddressRules {
    pub has_postal_code: bool,
    #[serde(default)]
    pub postal_code_regex: Option<String>,
    pub has_street_numbers: bool,
    pub requires_landmark: bool,
    #[serde(default)]
    pub landmark_placeholder: Option<String>,
    pub phone_prefix: String,
    #[serde(default)]
    pub phone_regex: Option<String>,
}

/// Version et provenance des données (`metadata.json`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct Metadata {
    pub country: String,
    pub data_version: String,
    pub format_version: String,
    pub generated_at: String,
    pub license: String,
    pub attribution: String,
}
