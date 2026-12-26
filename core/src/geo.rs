//! GPS ↔ lieu : point dans un polygone, lieu le plus proche, distances.
//!
//! Les fonctions publiques prennent les coordonnées dans l'ordre courant
//! (latitude, longitude) ; les fichiers GeoJSON, eux, sont en [longitude, latitude].

use serde::Serialize;
use serde_json::Value;

use crate::{Adugbo, Error, Result, Unit};

const RAYON_TERRE_M: f64 = 6_371_008.8;
/// Un point hors de tout contour du niveau le plus fin (contours simplifiés, côte) est
/// rattaché au contour le plus proche s'il est à moins de cette distance.
pub const RATTACHEMENT_MAX_M: f64 = 2_000.0;

/// Une position WGS 84.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct Coord {
    pub lat: f64,
    pub lon: f64,
}

/// Rectangle englobant.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct BBox {
    pub min_lat: f64,
    pub min_lon: f64,
    pub max_lat: f64,
    pub max_lon: f64,
}

impl BBox {
    fn contient(&self, lat: f64, lon: f64) -> bool {
        lat >= self.min_lat && lat <= self.max_lat && lon >= self.min_lon && lon <= self.max_lon
    }
}

/// Un contour : un ou plusieurs polygones, chacun avec son anneau extérieur et ses trous.
/// Les points sont en [longitude, latitude].
#[derive(Debug, Clone)]
pub struct Shape {
    polygons: Vec<Vec<Vec<[f64; 2]>>>,
    bbox: BBox,
}

impl Shape {
    fn depuis_geojson(g: &Value) -> Option<Shape> {
        let anneaux = |v: &Value| -> Option<Vec<Vec<[f64; 2]>>> {
            v.as_array()?
                .iter()
                .map(|anneau| {
                    anneau
                        .as_array()?
                        .iter()
                        .map(|p| Some([p.get(0)?.as_f64()?, p.get(1)?.as_f64()?]))
                        .collect()
                })
                .collect()
        };
        let polygons = match g.get("type")?.as_str()? {
            "Polygon" => vec![anneaux(g.get("coordinates")?)?],
            "MultiPolygon" => g
                .get("coordinates")?
                .as_array()?
                .iter()
                .map(anneaux)
                .collect::<Option<_>>()?,
            _ => return None,
        };
        let mut b = BBox {
            min_lat: f64::MAX,
            min_lon: f64::MAX,
            max_lat: f64::MIN,
            max_lon: f64::MIN,
        };
        for p in polygons.iter().filter_map(|p| p.first()).flatten() {
            b.min_lon = b.min_lon.min(p[0]);
            b.max_lon = b.max_lon.max(p[0]);
            b.min_lat = b.min_lat.min(p[1]);
            b.max_lat = b.max_lat.max(p[1]);
        }
        Some(Shape { polygons, bbox: b })
    }

    pub fn bbox(&self) -> BBox {
        self.bbox
    }

    /// Le point est-il à l'intérieur (hors des trous) ?
    pub fn contains(&self, lat: f64, lon: f64) -> bool {
        self.bbox.contient(lat, lon)
            && self
                .polygons
                .iter()
                .any(|anneaux| match anneaux.split_first() {
                    Some((exterieur, trous)) => {
                        dans_anneau(exterieur, lon, lat)
                            && !trous.iter().any(|t| dans_anneau(t, lon, lat))
                    }
                    None => false,
                })
    }

    /// Distance approximative (en mètres) du point au bord le plus proche.
    pub fn distance_to_edge_m(&self, lat: f64, lon: f64) -> f64 {
        let kx = lat.to_radians().cos();
        let mut min = f64::MAX;
        for anneau in self.polygons.iter().flatten() {
            for s in anneau.windows(2) {
                let (ax, ay) = ((s[0][0] - lon) * kx, s[0][1] - lat);
                let (bx, by) = ((s[1][0] - lon) * kx, s[1][1] - lat);
                let (dx, dy) = (bx - ax, by - ay);
                let l2 = dx * dx + dy * dy;
                let t = if l2 > 0.0 {
                    (-(ax * dx + ay * dy) / l2).clamp(0.0, 1.0)
                } else {
                    0.0
                };
                let (px, py) = (ax + t * dx, ay + t * dy);
                min = min.min((px * px + py * py).sqrt());
            }
        }
        min.to_radians() * RAYON_TERRE_M
    }

    /// Le contour au format GeoJSON.
    pub fn to_geojson(&self) -> Value {
        if self.polygons.len() == 1 {
            serde_json::json!({ "type": "Polygon", "coordinates": self.polygons[0] })
        } else {
            serde_json::json!({ "type": "MultiPolygon", "coordinates": self.polygons })
        }
    }
}

/// Règle pair-impair (lancer de rayon).
fn dans_anneau(anneau: &[[f64; 2]], x: f64, y: f64) -> bool {
    let mut dedans = false;
    let n = anneau.len();
    if n < 3 {
        return false;
    }
    let mut j = n - 1;
    for i in 0..n {
        let (xi, yi) = (anneau[i][0], anneau[i][1]);
        let (xj, yj) = (anneau[j][0], anneau[j][1]);
        if (yi > y) != (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi {
            dedans = !dedans;
        }
        j = i;
    }
    dedans
}

/// Distance à vol d'oiseau, en mètres (haversine).
pub fn distance_m(lat1: f64, lon1: f64, lat2: f64, lon2: f64) -> f64 {
    let (p1, p2) = (lat1.to_radians(), lat2.to_radians());
    let (dp, dl) = (p2 - p1, (lon2 - lon1).to_radians());
    let a = (dp / 2.0).sin().powi(2) + p1.cos() * p2.cos() * (dl / 2.0).sin().powi(2);
    2.0 * RAYON_TERRE_M * a.sqrt().asin()
}

/// Un lieu et sa distance à un point.
#[derive(Debug, Clone, PartialEq)]
pub struct Nearby<'a> {
    pub unit: &'a Unit,
    pub distance_m: f64,
}

/// Réponse de `locate`.
#[derive(Debug, Clone, PartialEq)]
pub struct Location<'a> {
    pub country: &'a str,
    /// Les lieux qui contiennent le point, du niveau 1 au niveau le plus fin qui a un contour.
    pub units: Vec<&'a Unit>,
    /// Le lieu du niveau suivant (village, quartier) le plus proche, dans le lieu le plus fin.
    pub nearest: Option<Nearby<'a>>,
    /// Faux si le point était hors de tout contour du niveau le plus fin et a été
    /// rattaché au plus proche (moins de `RATTACHEMENT_MAX_M`).
    pub inside: bool,
}

impl Location<'_> {
    /// Le lieu le plus fin trouvé (village ou quartier le plus proche, sinon le contour le plus fin).
    pub fn unit(&self) -> Option<&Unit> {
        self.nearest
            .as_ref()
            .map(|n| n.unit)
            .or_else(|| self.units.last().copied())
    }

    /// Code au niveau demandé.
    pub fn code_at(&self, level: u8) -> Option<&str> {
        self.units
            .iter()
            .find(|u| u.level == level)
            .map(|u| u.code.as_str())
    }
}

impl Adugbo {
    pub(crate) fn load_boundaries(&mut self, geojson: &str) -> Result<()> {
        let fc: Value = serde_json::from_str(geojson)
            .map_err(|e| Error::Json("boundaries.geojson".into(), e))?;
        for f in fc
            .get("features")
            .and_then(Value::as_array)
            .into_iter()
            .flatten()
        {
            let code = f
                .pointer("/properties/code")
                .and_then(Value::as_str)
                .ok_or_else(|| Error::Data("contour sans code".into()))?;
            let shape = f
                .get("geometry")
                .and_then(Shape::depuis_geojson)
                .ok_or_else(|| Error::Data(format!("contour illisible : {code}")))?;
            self.shapes.insert(code.to_string(), shape);
        }
        Ok(())
    }

    fn avec_contour<'a>(
        &'a self,
        country: &'a str,
        level: u8,
    ) -> impl Iterator<Item = (&'a Unit, &'a Shape)> + 'a {
        self.units
            .iter()
            .filter(move |u| u.active && u.country == country && u.level == level)
            .filter_map(|u| self.shapes.get(&u.code).map(|s| (u, s)))
    }

    /// Contour d'un lieu (jusqu'à l'arrondissement au Bénin).
    pub fn boundary(&self, code: &str) -> Option<&Shape> {
        self.shapes.get(code)
    }

    /// Rectangle englobant d'un lieu qui a un contour.
    pub fn bbox(&self, code: &str) -> Option<BBox> {
        self.shapes.get(code).map(Shape::bbox)
    }

    /// Point représentatif d'un lieu (toujours à l'intérieur de son contour).
    /// `None` aussi pour un lieu qui n'est pas encore localisé.
    pub fn centroid(&self, code: &str) -> Option<Coord> {
        let (lat, lon) = self.get(code)?.lat_lon()?;
        Some(Coord { lat, lon })
    }

    /// Le point est-il dans ce lieu ? `None` si le lieu n'a pas de contour.
    pub fn contains(&self, code: &str, lat: f64, lon: f64) -> Option<bool> {
        self.shapes.get(code).map(|s| s.contains(lat, lon))
    }

    /// Hiérarchie complète d'un point GPS, et le village ou quartier le plus proche.
    /// `None` si le point n'est dans aucun pays chargé.
    pub fn locate(&self, lat: f64, lon: f64) -> Option<Location<'_>> {
        for (pays, donnees) in &self.countries {
            let dans_pays = self
                .shapes
                .get(&pays.to_uppercase())
                .map(|s| s.contains(lat, lon));
            if dans_pays != Some(true) {
                continue;
            }
            let niveaux: Vec<u8> = {
                let mut v: Vec<u8> = donnees
                    .schema
                    .levels
                    .iter()
                    .filter(|l| l.has_boundary)
                    .map(|l| l.level)
                    .collect();
                v.sort_unstable_by(|a, b| b.cmp(a));
                v
            };
            for niveau in niveaux {
                let mut trouve = self
                    .avec_contour(pays, niveau)
                    .find(|(_, s)| s.contains(lat, lon));
                let mut inside = true;
                if trouve.is_none() {
                    trouve = self
                        .avec_contour(pays, niveau)
                        .map(|(u, s)| (u, s, s.distance_to_edge_m(lat, lon)))
                        .filter(|(_, _, d)| *d <= RATTACHEMENT_MAX_M)
                        .min_by(|a, b| a.2.total_cmp(&b.2))
                        .map(|(u, s, _)| (u, s));
                    inside = false;
                }
                let Some((u, _)) = trouve else { continue };
                // La hiérarchie vient du lieu le plus fin, pas d'un contour par niveau :
                // elle reste cohérente même là où les contours des sources diffèrent.
                let mut units: Vec<&Unit> = self
                    .ancestors(&u.code)
                    .into_iter()
                    .filter(|a| a.level > 0)
                    .collect();
                units.reverse();
                units.push(u);
                let nearest = self
                    .children(&u.code)
                    .into_iter()
                    .filter_map(|v| {
                        let (vlat, vlon) = v.lat_lon()?;
                        Some(Nearby {
                            unit: v,
                            distance_m: distance_m(lat, lon, vlat, vlon),
                        })
                    })
                    .min_by(|a, b| a.distance_m.total_cmp(&b.distance_m));
                return Some(Location {
                    country: pays,
                    units,
                    nearest,
                    inside,
                });
            }
        }
        None
    }

    /// Les `n` lieux actifs d'un niveau les plus proches d'un point.
    pub fn nearest(&self, lat: f64, lon: f64, level: u8, n: usize) -> Vec<Nearby<'_>> {
        let mut v: Vec<Nearby<'_>> = self
            .units
            .iter()
            .filter(|u| u.active && u.level == level)
            .filter_map(|u| {
                let (ulat, ulon) = u.lat_lon()?;
                Some(Nearby {
                    unit: u,
                    distance_m: distance_m(lat, lon, ulat, ulon),
                })
            })
            .collect();
        v.sort_by(|a, b| a.distance_m.total_cmp(&b.distance_m));
        v.truncate(n);
        v
    }

    /// Lieux actifs (d'un niveau, ou de tous) dont le centre est à moins de `km` du point.
    pub fn within_radius(&self, lat: f64, lon: f64, km: f64, level: Option<u8>) -> Vec<Nearby<'_>> {
        let mut v: Vec<Nearby<'_>> = self
            .units
            .iter()
            .filter(|u| u.active && level.map_or(true, |l| u.level == l))
            .filter_map(|u| {
                let (ulat, ulon) = u.lat_lon()?;
                Some(Nearby {
                    unit: u,
                    distance_m: distance_m(lat, lon, ulat, ulon),
                })
            })
            .filter(|x| x.distance_m <= km * 1000.0)
            .collect();
        v.sort_by(|a, b| a.distance_m.total_cmp(&b.distance_m));
        v
    }

    /// Distance à vol d'oiseau entre les centres de deux lieux, en mètres.
    /// `None` si l'un des deux est inconnu ou pas encore localisé.
    pub fn distance(&self, a: &str, b: &str) -> Option<f64> {
        let (alat, alon) = self.get(a)?.lat_lon()?;
        let (blat, blon) = self.get(b)?.lat_lon()?;
        Some(distance_m(alat, alon, blat, blon))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn distance_cotonou_porto_novo() {
        // environ 30 km
        let d = distance_m(6.3654, 2.4183, 6.4969, 2.6289);
        assert!((d - 27_400.0).abs() < 1_500.0, "{d}");
    }

    #[test]
    fn anneau() {
        let carre = [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]];
        assert!(dans_anneau(&carre, 0.5, 0.5));
        assert!(!dans_anneau(&carre, 1.5, 0.5));
    }
}
