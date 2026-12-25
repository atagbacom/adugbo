// Logique du formulaire (@atagba/adugbo-react/etat), sans React ni navigateur.
import assert from "node:assert/strict";
import { test } from "node:test";

import * as e from "../react/etat.js";
import { zz } from "./outils.mjs";

const a = await zz();
const s = e.schemaDe(a, "zz");

test("schéma : niveaux, règles, niveau exigé", () => {
  assert.deepEqual(s.niveaux.map((l) => l.label), ["Département", "Commune", "Arrondissement", "Village / Quartier"]);
  assert.equal(s.niveauExige, 3); // le plus fin avec contour
  assert.equal(s.regles.requires_landmark, true);
  assert.throws(() => e.schemaDe(a, "qq"), /pays non chargé/);
});

test("listes en cascade, triées, inférieures effacées", () => {
  assert.deepEqual(e.options(a, "zz", {}, 1).map((o) => o.code), ["ZZ01"]);
  assert.deepEqual(e.options(a, "zz", {}, 2), []);
  assert.deepEqual(e.options(a, "zz", { 1: "ZZ01" }, 2).map((o) => o.name), ["Abomey-Calavi", "Cotonou"]);
  // Ancien Togoudo (inactif) n'est pas proposé
  assert.deepEqual(e.options(a, "zz", { 3: "ZZ010101" }, 4).map((o) => o.name), ["Cadjèhoun", "Togoudo"]);
  const sel = { 1: "ZZ01", 2: "ZZ0101", 3: "ZZ010101", 4: "ZZ010101001" };
  assert.deepEqual(e.choisir(sel, 2, "ZZ0102"), { 1: "ZZ01", 2: "ZZ0102" });
  assert.deepEqual(e.choisir(sel, 2, ""), { 1: "ZZ01" });
  assert.equal(e.codeFinal(sel), "ZZ010101001");
  assert.equal(e.codeFinal({}), null);
  assert.deepEqual(e.selectionDepuis(a, "ZZ010101001"), sel);
  assert.deepEqual(e.selectionDepuis(a, "inconnu"), {});
});

test("recherche libre avec le chemin complet", () => {
  const r = e.rechercher(a, "zz", "togoudo");
  assert.deepEqual(r.map((x) => x.path), [
    "Ouémé-Test > Abomey-Calavi > Godomey > Togoudo",
    "Ouémé-Test > Cotonou > 1er arrondissement de Cotonou > Togoudo",
  ]);
  assert.deepEqual(e.rechercher(a, "zz", "t"), []);
});

test("GPS : unités, village proche seulement s'il est dans le rayon", () => {
  const loin = e.depuisGps(a, 0.38, 0.38);
  assert.deepEqual(loin.selection, { 1: "ZZ01", 2: "ZZ0101", 3: "ZZ010101" });
  assert.equal(loin.proche, null);
  const large = e.depuisGps(a, 0.38, 0.38, { rayon: 10000 });
  assert.equal(large.selection[4], "ZZ010101001");
  assert.equal(large.proche.name, "Togoudo");
  assert.equal(e.depuisGps(a, 5, 5), null);
});

test("adresse et problèmes", () => {
  const vide = e.adresse(a, "zz", {}, {});
  assert.equal(vide.unit, "");
  const p0 = e.problemes(a, s, {}, vide);
  assert.equal(p0.valide, false);
  assert.deepEqual(p0.liste.map((i) => i.code), ["unit_missing", "landmark_missing"]);
  assert.match(p0.parChamp.unit[0].message, /département/);

  const sel = { 1: "ZZ01", 2: "ZZ0101" };
  assert.match(e.problemes(a, s, sel, e.adresse(a, "zz", sel)).parChamp.unit[0].message, /arrondissement/);

  const complet = e.selectionDepuis(a, "ZZ010101");
  const adr = e.adresse(a, "zz", complet, { landmark: "  Après la pharmacie ", phone: "", location: { lat: 0.4, lon: 0.4 } });
  assert.equal(adr.landmark, "Après la pharmacie");
  assert.equal("phone" in adr, false);
  assert.equal(adr.hierarchy.length, 3);
  assert.deepEqual(e.problemes(a, s, complet, adr).liste, []);
  // le niveau exigé peut être abaissé
  assert.equal(e.problemes(a, s, sel, e.adresse(a, "zz", sel, { landmark: "x" }), 2).valide, true);
});
