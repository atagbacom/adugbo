//! Adresses au format Adugbo (`spec/schemas/address.schema.json`) : construction,
//! validation selon les règles du pays, mise en forme.

use serde::{Deserialize, Serialize};

use crate::Adugbo;

/// Un niveau de la lignée figée dans l'adresse.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct HierarchyEntry {
    pub level: u8,
    pub code: String,
    pub name: String,
}

/// Position GPS d'une adresse.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct AddressLocation {
    pub lat: f64,
    pub lon: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub accuracy_m: Option<f64>,
}

/// Une adresse : ancrage administratif, repère, GPS, contexte de livraison.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Address {
    pub country: String,
    /// Code du lieu le plus fin connu.
    pub unit: String,
    /// Copie de la lignée au moment de la saisie.
    pub hierarchy: Vec<HierarchyEntry>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub street_line: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub postal_code: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub landmark: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub location: Option<AddressLocation>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub place_type: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub phone: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub access_notes: Option<String>,
}

/// Gravité d'un problème d'adresse.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Severity {
    /// L'adresse est inutilisable en l'état.
    Error,
    /// L'adresse est utilisable, mais quelque chose mérite d'être vérifié.
    Warning,
}

/// Un problème trouvé par `validate`.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct Issue {
    pub field: &'static str,
    /// Identifiant stable, à traduire côté interface (`landmark_missing`…).
    pub code: &'static str,
    pub severity: Severity,
    pub message: String,
}

/// Styles de `format`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Style {
    /// « Togoudo, Godomey, Abomey-Calavi »
    Short,
    /// Plusieurs lignes : repère, lieu, commune et département, pays.
    Long,
    /// Une seule ligne, pays compris, repère à la fin.
    OneLine,
    /// Étiquette de colis : comme `Long`, avec le téléphone.
    Label,
}

fn vide(o: &Option<String>) -> bool {
    o.as_deref().map_or(true, |s| s.trim().is_empty())
}

impl Adugbo {
    /// Adresse pré-remplie à partir d'un code : la lignée est copiée depuis les données.
    pub fn address(&self, code: &str) -> Option<Address> {
        let u = self.get(code)?;
        let mut hierarchy: Vec<HierarchyEntry> = self
            .ancestors(code)
            .into_iter()
            .chain(std::iter::once(u))
            .filter(|x| x.level > 0)
            .map(|x| HierarchyEntry {
                level: x.level,
                code: x.code.clone(),
                name: x.name.clone(),
            })
            .collect();
        hierarchy.sort_by_key(|h| h.level);
        Some(Address {
            country: u.country.clone(),
            unit: u.code.clone(),
            hierarchy,
            ..Default::default()
        })
    }

    /// Champs obligatoires dans un pays.
    pub fn required_fields(&self, country: &str) -> Vec<&'static str> {
        let Some(s) = self.schema(country) else {
            return Vec::new();
        };
        let mut v = vec!["unit"];
        if s.address.requires_landmark {
            v.push("landmark");
        }
        if s.address.has_postal_code {
            v.push("postal_code");
        }
        if s.address.has_street_numbers {
            v.push("street_line");
        }
        v
    }

    /// Vérifie une adresse selon les règles de son pays. Une liste vide : l'adresse est bonne.
    pub fn validate(&self, a: &Address) -> Vec<Issue> {
        let mut v = Vec::new();
        let mut erreur = |field, code, severity, message: String| {
            v.push(Issue {
                field,
                code,
                severity,
                message,
            })
        };
        let Some(schema) = self.schema(&a.country) else {
            erreur(
                "country",
                "country_unknown",
                Severity::Error,
                format!("pays non chargé : {}", a.country),
            );
            return v;
        };
        let regles = &schema.address;

        match self.get(&a.unit) {
            None => erreur(
                "unit",
                "unit_unknown",
                Severity::Error,
                format!("lieu inconnu : {}", a.unit),
            ),
            Some(u) if u.country != a.country => erreur(
                "unit",
                "unit_wrong_country",
                Severity::Error,
                format!("{} n'est pas dans ce pays", u.code),
            ),
            Some(u) => {
                if !u.active {
                    let remplace = self.resolve(&u.code).map(|r| r.code.clone());
                    erreur(
                        "unit",
                        "unit_inactive",
                        Severity::Warning,
                        match remplace {
                            Some(r) => {
                                format!("{} n'existe plus ; il est remplacé par {r}", u.code)
                            }
                            None => format!("{} n'existe plus", u.code),
                        },
                    );
                }
                let lignee: Vec<&str> = self
                    .ancestors(&u.code)
                    .into_iter()
                    .map(|x| x.code.as_str())
                    .chain(std::iter::once(u.code.as_str()))
                    .collect();
                for h in &a.hierarchy {
                    if !lignee.contains(&h.code.as_str()) {
                        erreur(
                            "hierarchy",
                            "hierarchy_inconsistent",
                            Severity::Error,
                            format!("{} ({}) ne contient pas {}", h.code, h.name, u.code),
                        );
                    } else if self.get(&h.code).is_some_and(|x| x.name != h.name) {
                        erreur(
                            "hierarchy",
                            "hierarchy_renamed",
                            Severity::Warning,
                            format!(
                                "{} s'appelle maintenant {}",
                                h.name,
                                self.get(&h.code).unwrap().name
                            ),
                        );
                    }
                }
                if let Some(p) = a.location {
                    match self.locate(p.lat, p.lon) {
                        None => erreur(
                            "location",
                            "location_outside",
                            Severity::Warning,
                            "la position GPS est hors des pays chargés".into(),
                        ),
                        Some(l) => {
                            // Comparaison au niveau le plus fin qui a un contour.
                            if let Some(fin) = l.units.last() {
                                if u.level >= fin.level && !lignee.contains(&fin.code.as_str()) {
                                    erreur(
                                        "location",
                                        "location_mismatch",
                                        Severity::Warning,
                                        format!(
                                            "la position GPS est à {}, pas dans le lieu déclaré",
                                            self.breadcrumb(&fin.code).unwrap_or_default()
                                        ),
                                    );
                                }
                            }
                        }
                    }
                }
            }
        }

        if regles.requires_landmark && vide(&a.landmark) {
            erreur(
                "landmark",
                "landmark_missing",
                Severity::Error,
                "un point de repère est obligatoire".into(),
            );
        }
        if regles.has_postal_code {
            match a.postal_code.as_deref().map(str::trim) {
                None | Some("") => erreur(
                    "postal_code",
                    "postal_code_missing",
                    Severity::Error,
                    "code postal manquant".into(),
                ),
                Some(cp) => {
                    if let Some(motif) = regles.postal_code_regex.as_deref() {
                        if regex_lite::Regex::new(motif).is_ok_and(|r| !r.is_match(cp)) {
                            erreur(
                                "postal_code",
                                "postal_code_invalid",
                                Severity::Error,
                                format!("code postal invalide : {cp}"),
                            );
                        }
                    }
                }
            }
        }
        if regles.has_street_numbers && vide(&a.street_line) {
            erreur(
                "street_line",
                "street_line_missing",
                Severity::Error,
                "rue et numéro manquants".into(),
            );
        }
        if let (Some(tel), Some(motif)) = (a.phone.as_deref(), regles.phone_regex.as_deref()) {
            if !tel.trim().is_empty()
                && regex_lite::Regex::new(motif).is_ok_and(|r| !r.is_match(tel.trim()))
            {
                erreur(
                    "phone",
                    "phone_invalid",
                    Severity::Error,
                    format!("numéro invalide : {tel}"),
                );
            }
        }
        v
    }

    /// Adresse en texte. Les noms viennent des données actuelles quand le lieu existe,
    /// sinon de la lignée figée dans l'adresse.
    pub fn format(&self, a: &Address, style: Style) -> String {
        let mut noms: Vec<String> = match self.address(&a.unit) {
            Some(x) => x.hierarchy.into_iter().map(|h| h.name).collect(),
            None => {
                let mut h = a.hierarchy.clone();
                h.sort_by_key(|x| x.level);
                h.into_iter().map(|x| x.name).collect()
            }
        };
        noms.reverse(); // du plus fin au plus large
        let pays = self
            .schema(&a.country)
            .map(|s| s.name.clone())
            .unwrap_or_else(|| a.country.to_uppercase());
        let repere = a.landmark.as_deref().filter(|s| !s.trim().is_empty());
        let rue = a.street_line.as_deref().filter(|s| !s.trim().is_empty());
        match style {
            Style::Short => noms.iter().take(3).cloned().collect::<Vec<_>>().join(", "),
            Style::OneLine => {
                let mut parties: Vec<String> = rue.into_iter().map(String::from).collect();
                parties.extend(noms.iter().cloned());
                parties.push(pays);
                let mut s = parties.join(", ");
                if let Some(r) = repere {
                    s.push_str(" — ");
                    s.push_str(r);
                }
                s
            }
            Style::Long | Style::Label => {
                let mut lignes: Vec<String> = Vec::new();
                if let Some(r) = rue {
                    lignes.push(r.to_string());
                }
                if let Some(r) = repere {
                    lignes.push(r.to_string());
                }
                let (fins, larges) = noms.split_at(noms.len().min(2));
                if !fins.is_empty() {
                    lignes.push(fins.join(", "));
                }
                if !larges.is_empty() {
                    let mut l = larges.join(", ");
                    if let Some(cp) = a.postal_code.as_deref() {
                        l = format!("{cp} {l}");
                    }
                    lignes.push(l);
                }
                lignes.push(pays);
                if style == Style::Label {
                    if let Some(t) = a.phone.as_deref() {
                        lignes.push(format!("Tél. {t}"));
                    }
                }
                lignes.join("\n")
            }
        }
    }

    /// Adresse au format JSON Adugbo.
    pub fn to_json(&self, a: &Address) -> serde_json::Value {
        serde_json::to_value(a).unwrap_or(serde_json::Value::Null)
    }
}
