// Logique du formulaire d'adresse, sans React : utilisable seule (Vue, Svelte,
// JavaScript simple) et testable sans navigateur.
//
// Une « sélection » est un objet { niveau: code } : { 1: "BJ03", 2: "BJ0301" }.

const comparer = new Intl.Collator("fr", { sensitivity: "base", numeric: true }).compare;

/** Niveaux du pays (libellés, contours) et règles d'adresse, depuis country.json. */
export function schemaDe(a, pays) {
  const s = a.schema(pays);
  if (!s) throw new Error(`pays non chargé : ${pays}`);
  const niveaux = s.levels.map((l) => ({ level: l.level, label: l.label, kind: l.kind, hasBoundary: l.has_boundary }));
  const avecContour = niveaux.filter((l) => l.hasBoundary).map((l) => l.level);
  return {
    pays,
    nom: s.name,
    niveaux,
    regles: s.address ?? {},
    // Par défaut on exige le niveau le plus fin qui a un contour (l'arrondissement au
    // Bénin) : les villages et quartiers ne sont pas encore tous connus.
    niveauExige: avecContour.length ? Math.max(...avecContour) : niveaux.at(-1).level,
  };
}

/** Code de l'unité « pays » (BJ). */
export const racine = (pays) => pays.toUpperCase();

/** Choix possibles à un niveau, compte tenu des niveaux supérieurs choisis ; triés par nom. */
export function options(a, pays, selection, niveau) {
  const parent = niveau === 1 ? racine(pays) : selection[niveau - 1];
  if (!parent) return [];
  return a.children(parent)
    .filter((u) => u.level === niveau)
    .sort((x, y) => comparer(x.name, y.name))
    .map((u) => ({ code: u.code, name: u.name, kind: u.kind }));
}

/** Nouvelle sélection après un choix : les niveaux inférieurs sont effacés. */
export function choisir(selection, niveau, code) {
  const r = {};
  for (const [n, c] of Object.entries(selection)) if (Number(n) < niveau) r[n] = c;
  if (code) r[niveau] = code;
  return r;
}

/** Code le plus fin de la sélection, ou null. */
export function codeFinal(selection) {
  const n = Object.keys(selection).map(Number).filter((k) => selection[k]);
  return n.length ? selection[Math.max(...n)] : null;
}

/** Sélection complète correspondant à un code (ses ancêtres et lui). */
export function selectionDepuis(a, code) {
  const u = code ? a.get(code) : null;
  if (!u) return {};
  const r = { [u.level]: u.code };
  for (const p of a.ancestors(code)) if (p.level > 0) r[p.level] = p.code;
  return r;
}

/** Résultats de la recherche libre, avec le chemin complet pour les distinguer. */
export function rechercher(a, pays, texte, limite = 8) {
  if (!texte || texte.trim().length < 2) return [];
  return a.search(texte, { country: pays, limit: limite })
    .filter((h) => h.level > 0)
    .map((h) => ({ code: h.code, name: h.name, level: h.level, path: a.breadcrumb(h.code) ?? h.name, score: h.score }));
}

/**
 * Sélection déduite d'un point GPS. Le village ou quartier le plus proche n'est
 * proposé que s'il est dans l'unité trouvée et à moins de `rayon` mètres.
 */
export function depuisGps(a, lat, lon, { rayon = 2000 } = {}) {
  const l = a.locate(lat, lon);
  if (!l) return null;
  const selection = {};
  for (const u of l.units) if (u.level > 0) selection[u.level] = u.code;
  const fin = codeFinal(selection);
  const n = l.nearest;
  let proche = null;
  if (n && n.unit.parent === fin && n.distance_m <= rayon) {
    selection[n.unit.level] = n.unit.code;
    proche = { code: n.unit.code, name: n.unit.name, distance: Math.round(n.distance_m) };
  }
  return { country: l.country, selection, inside: l.inside, proche };
}

const CHAMPS = ["street_line", "postal_code", "landmark", "location", "place_type", "phone", "access_notes"];

/** L'adresse (format spec/schemas/address.schema.json) de la sélection et des champs saisis. */
export function adresse(a, pays, selection, champs = {}) {
  const code = codeFinal(selection);
  const base = (code && a.address(code)) || { country: pays, unit: "", hierarchy: [] };
  for (const k of CHAMPS) {
    const v = champs[k];
    if (v == null || (typeof v === "string" && !v.trim())) delete base[k];
    else base[k] = typeof v === "string" ? v.trim() : v;
  }
  return base;
}

/**
 * Problèmes de l'adresse, par champ : { unit: [...], landmark: [...] }.
 * Ajoute au moteur la vérification du niveau exigé, propre au formulaire.
 */
export function problemes(a, schema, selection, adr, niveauExige = schema.niveauExige) {
  const liste = [];
  const manque = schema.niveaux.find((l) => l.level <= niveauExige && !selection[l.level]);
  if (manque) {
    liste.push({ field: "unit", code: "unit_missing", severity: "error", message: `Choisissez : ${manque.label.toLowerCase()}.` });
  }
  for (const i of adr.unit ? a.validate(adr) : a.validate({ ...adr, unit: racine(schema.pays) })) {
    if (i.field === "unit" && manque) continue; // déjà dit plus simplement
    liste.push(i);
  }
  const parChamp = {};
  for (const i of liste) (parChamp[i.field] ??= []).push(i);
  return { liste, parChamp, valide: !liste.some((i) => i.severity === "error") };
}
