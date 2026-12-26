// @atagba/adugbo-core : le moteur Adugbo en WebAssembly, pour Node et le navigateur.
//
//   import { Adugbo } from "@atagba/adugbo-core";
//   import * as bj from "@atagba/adugbo-bj";
//
//   const a = await Adugbo.create(bj);
//   a.search("godome", { level: 3 })[0].name;    // "Godomey"
//   a.locate(6.407135, 2.33452).units.at(-1);     // Godomey
//
// Tout se passe sur place : une fois le module et les données chargés,
// aucune requête réseau. Les coordonnées s'écrivent (lat, lon) dans les appels.

const encodeur = new TextEncoder();
const decodeur = new TextDecoder();

let instance = null; // { exports, memoire }
let chargement = null;

/** Lit une URL : le disque pour file:, fetch pour le reste. */
async function lire(url, enTexte) {
  if (url.protocol === "file:") {
    // Nom dans une variable : les bundlers (webpack, Vite, esbuild) n'essaient pas
    // d'embarquer ce module de Node dans une page web, où ce chemin ne sert jamais.
    const fs = "node:fs/promises";
    const { readFile } = await import(/* webpackIgnore: true */ /* @vite-ignore */ fs);
    return enTexte ? readFile(url, "utf8") : readFile(url);
  }
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} : HTTP ${r.status}`);
  return enTexte ? r.text() : r.arrayBuffer();
}

/**
 * Charge le module WebAssembly. Appelé tout seul par `Adugbo.create()` ;
 * à appeler soi-même pour utiliser `new Adugbo()` ou pour donner un autre
 * emplacement au fichier (URL, octets ou `WebAssembly.Module`).
 */
export async function init(source) {
  if (instance) return;
  if (!chargement) {
    chargement = (async () => {
      let m = source ?? new URL("./adugbo.wasm", import.meta.url);
      if (typeof m === "string") m = new URL(m, globalThis.location?.href ?? import.meta.url);
      if (m instanceof URL) m = await lire(m, false);
      const mod = m instanceof WebAssembly.Module ? m : await WebAssembly.compile(m);
      const i = await WebAssembly.instantiate(mod, {});
      instance = { exports: i.exports };
    })().finally(() => {
      chargement = null;
    });
  }
  await chargement;
}

function ecrire(e, texte) {
  const octets = encodeur.encode(texte);
  const p = e.adugbo_alloc(octets.length);
  new Uint8Array(e.memory.buffer, p, octets.length).set(octets);
  return [p, octets.length];
}

/** Erreur renvoyée par le moteur (argument manquant, fonction inconnue, données refusées…). */
export class AdugboError extends Error {
  constructor(message) {
    super(message);
    this.name = "AdugboError";
  }
}

function niveauxDe(levels) {
  if (Array.isArray(levels)) return levels.map((v) => (v == null ? "" : String(v)));
  const r = {};
  for (const [k, v] of Object.entries(levels ?? {})) if (v != null) r[k] = String(v);
  return r;
}

export class Adugbo {
  #id;

  /** Moteur vide ; `init()` doit avoir été appelé. Préférer `await Adugbo.create(...)`. */
  constructor() {
    if (!instance) throw new Error("appelez d'abord await init(), ou utilisez await Adugbo.create()");
    this.#id = instance.exports.adugbo_new();
  }

  /** Moteur chargé avec des paquets de données (`import * as bj from "@atagba/adugbo-bj"`). */
  static async create(...paquets) {
    await init();
    const a = new Adugbo();
    for (const p of paquets) await a.load(p);
    return a;
  }

  /** Charge un paquet de données : un objet `{ files: { country, metadata, units, places, boundaries } }` d'URL. */
  async load(paquet) {
    const f = paquet?.files ?? paquet;
    const lus = {};
    await Promise.all(
      ["country", "metadata", "units", "places", "boundaries"].map(async (k) => {
        if (f[k] != null) lus[k] = await lire(f[k] instanceof URL ? f[k] : new URL(f[k], globalThis.location?.href), true);
      }),
    );
    this.loadFiles(lus);
    return this;
  }

  /** Charge un pays depuis le contenu de ses fichiers (textes JSON). */
  loadFiles({ country, metadata, units, places, boundaries }) {
    this.call("load_files", { country, metadata, units, places, boundaries });
    return this;
  }

  /** Libère la mémoire du moteur. */
  free() {
    if (instance && this.#id != null) instance.exports.adugbo_drop(this.#id);
    this.#id = null;
  }

  /** Appel direct au moteur : nom de fonction de spec/FONCTIONS.md et arguments nommés. */
  call(fonction, args = {}) {
    if (!instance) throw new Error("module Adugbo arrêté : rechargez-le avec init()");
    if (this.#id == null) throw new Error("moteur libéré");
    const e = instance.exports;
    let n;
    try {
      const [pf, nf] = ecrire(e, fonction);
      const [pa, na] = ecrire(e, JSON.stringify(args));
      n = e.adugbo_call(this.#id, pf, nf, pa, na);
    } catch (err) {
      // Un arrêt du module (panique Rust) le laisse inutilisable : on l'oublie.
      instance = null;
      throw new Error(`le moteur Adugbo s'est arrêté pendant ${fonction} : ${err.message}`);
    }
    const r = JSON.parse(decodeur.decode(new Uint8Array(e.memory.buffer, e.adugbo_result(), n)));
    if ("error" in r) throw new AdugboError(r.error);
    return r.ok;
  }

  // ------------------------------------------------------------ données
  countries() { return this.call("countries"); }
  schema(country) { return this.call("schema", { country }); }
  dataVersion(country) { return this.call("data_version", { country }); }

  // ------------------------------------------------------------ navigation
  get(code) { return this.call("get", { code }); }
  children(code) { return this.call("children", { code }); }
  parent(code) { return this.call("parent", { code }); }
  ancestors(code) { return this.call("ancestors", { code }); }
  descendants(code, { level } = {}) { return this.call("descendants", { code, level }); }
  level(country, level) { return this.call("level", { country, level }); }
  siblings(code) { return this.call("siblings", { code }); }
  breadcrumb(code) { return this.call("breadcrumb", { code }); }
  resolve(code) { return this.call("resolve", { code }); }
  placesIn(code) { return this.call("places_in", { code }); }

  // ------------------------------------------------------------ recherche
  search(text, { level, within, country, limit, includeInactive } = {}) {
    return this.call("search", { text, level, within, country, limit, include_inactive: includeInactive });
  }
  autocomplete(text, { limit } = {}) { return this.call("autocomplete", { text, limit }); }

  // ------------------------------------------------------------ GPS
  locate(lat, lon) { return this.call("locate", { lat, lon }); }
  contains(code, lat, lon) { return this.call("contains", { code, lat, lon }); }
  boundary(code) { return this.call("boundary", { code }); }
  bbox(code) { return this.call("bbox", { code }); }
  centroid(code) { return this.call("centroid", { code }); }
  nearest(lat, lon, level, { n } = {}) { return this.call("nearest", { lat, lon, level, n }); }
  withinRadius(lat, lon, km, { level } = {}) { return this.call("within_radius", { lat, lon, km, level }); }
  distance(a, b) { return this.call("distance", { a, b }); }

  // ------------------------------------------------------------ rattachement
  normalize(text, { level } = {}) { return this.call("normalize", { text, level }); }
  phoneticKey(text) { return this.call("phonetic_key", { text }); }
  match(text, { level, within, country } = {}) { return this.call("match_name", { text, level, within, country }); }
  /** Une ligne entière : `["Atlantique", "Abomey-Calavi", "Godomey"]` (dès le niveau 1) ou `{ 2: "Cotonou", 4: "Togoudo" }`. */
  matchHierarchy(levels, { country } = {}) { return this.call("match_hierarchy", { levels: niveauxDe(levels), country }); }
  matchBatch(texts, { level, within, country } = {}) {
    return this.call("match_batch", { texts: texts.map((t) => (t == null ? "" : String(t))), level, within, country });
  }

  // ------------------------------------------------------------ adresses
  address(code) { return this.call("address", { code }); }
  requiredFields(country) { return this.call("required_fields", { country }); }
  validate(address) { return this.call("validate", { address }); }
  /** `style` : "short", "long", "one_line" ou "label". */
  format(address, style = "short") { return this.call("format", { address, style }); }

  // ------------------------------------------------------------ export
  /** Contours d'un niveau en FeatureCollection GeoJSON, pour Leaflet ou MapLibre. */
  toGeoJSON(level, { country, within } = {}) {
    const unites = within != null
      ? this.descendants(within, { level })
      : (country ? [country] : this.countries()).flatMap((p) => this.level(p, level));
    const features = [];
    for (const u of unites) {
      const geometry = u.has_boundary ? this.boundary(u.code) : null;
      if (!geometry) continue;
      const { code, name, kind, parent, population } = u;
      features.push({ type: "Feature", properties: { code, name, level: u.level, kind, parent, population }, geometry });
    }
    return { type: "FeatureCollection", features };
  }
}
