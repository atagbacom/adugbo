// Le moteur WebAssembly sur le pays fictif Zédie (core/tests/fixtures/zz).
import assert from "node:assert/strict";
import { test } from "node:test";

import { Adugbo, AdugboError, init } from "../core/index.js";
import { paquet, zz, ZZ } from "./outils.mjs";

const a = await zz();
const codes = (v) => v.map((u) => u.code);

test("navigation", () => {
  assert.deepEqual(a.countries(), ["zz"]);
  assert.equal(a.get("ZZ0101").name, "Abomey-Calavi");
  assert.equal(a.get("ZZ999"), null);
  assert.deepEqual(codes(a.children("ZZ01")), ["ZZ0101", "ZZ0102"]);
  assert.equal(a.parent("ZZ010101").code, "ZZ0101");
  assert.deepEqual(codes(a.ancestors("ZZ010101001")), ["ZZ010101", "ZZ0101", "ZZ01", "ZZ"]);
  assert.equal(a.breadcrumb("ZZ010101001"), "Ouémé-Test > Abomey-Calavi > Godomey > Togoudo");
  assert.equal(a.level("zz", 4).length, 3);
  assert.equal(a.resolve("ZZ010101003").code, "ZZ010101001");
  assert.deepEqual(codes(a.descendants("ZZ01", { level: 3 })).sort(), ["ZZ010101", "ZZ010201"]);
});

test("recherche", () => {
  const r = a.search("godome", { level: 3 });
  assert.equal(r[0].code, "ZZ010101");
  assert.ok(r[0].score > 0 && r[0].score < 1);
  assert.deepEqual(codes(a.search("togoudo", { within: "ZZ0102" })), ["ZZ010201001"]);
  assert.ok(!codes(a.search("ancien togoudo")).includes("ZZ010101003"));
  assert.ok(codes(a.search("ancien togoudo", { includeInactive: true })).includes("ZZ010101003"));
  assert.equal(a.autocomplete("cad")[0].name, "Cadjèhoun");
});

test("GPS", () => {
  const l = a.locate(0.38, 0.38);
  assert.equal(l.country, "zz");
  assert.equal(l.inside, true);
  assert.deepEqual(codes(l.units), ["ZZ01", "ZZ0101", "ZZ010101"]);
  assert.equal(l.nearest.unit.code, "ZZ010101001");
  assert.equal(a.locate(5, 5), null);
  assert.equal(a.contains("ZZ010101", 0.5, 0.5), false);
  assert.equal(a.contains("ZZ010101001", 0.4, 0.4), null);
  assert.equal(a.nearest(0.4, 0.4, 4, { n: 1 })[0].unit.code, "ZZ010101001");
  assert.ok(a.distance("ZZ0101", "ZZ0102") > 0);
});

test("rattachement", () => {
  assert.equal(a.match("Godomey").confidence, "exact");
  assert.equal(a.match("godomei").confidence, "high"); // même prononciation que Godomey
  assert.equal(a.match("gidomey").confidence, "low"); // vraie faute de frappe
  assert.equal(a.phoneticKey("Koara-Tédji"), "kuarateji");
  assert.equal(a.match("Togoudo").ambiguous, true);
  assert.equal(a.normalize("cadjehoun"), "Cadjèhoun");
  assert.deepEqual(a.matchBatch(["godomey", null, "???"]).map((m) => m.best === null), [false, true, true]);
  const liste = a.matchHierarchy(["Oueme test", "Abomey Calavy", "godome", "togoudo"]);
  assert.equal(liste.code, "ZZ010101001");
  assert.deepEqual(liste.levels.map((n) => n.level), [1, 2, 3, 4]);
  assert.equal(a.matchHierarchy({ 2: "Cotonou", 3: null, 4: "Togoudo" }).code, "ZZ010201001");
  const faux = a.matchHierarchy({ 2: "Cotonou", 3: "Godomey" });
  assert.equal(faux.consistent, false);
  assert.match(faux.issues[0], /Godomey/);
});

test("adresses", () => {
  const x = a.address("ZZ010101001");
  assert.equal(x.hierarchy.length, 4);
  assert.deepEqual(a.requiredFields("zz"), ["unit", "landmark"]);
  assert.deepEqual(a.validate(x).map((i) => i.code), ["landmark_missing"]);
  x.landmark = "Après la pharmacie, portail bleu";
  assert.deepEqual(a.validate(x), []);
  assert.match(a.format(x, "one_line"), /Togoudo/);
  assert.throws(() => a.format(x, "inconnu"), AdugboError);
});

test("GeoJSON", () => {
  assert.deepEqual(a.toGeoJSON(3).features.map((f) => f.properties.code).sort(), ["ZZ010101", "ZZ010201"]);
  assert.deepEqual(a.toGeoJSON(3, { within: "ZZ0102" }).features.map((f) => f.properties.code), ["ZZ010201"]);
  assert.deepEqual(a.toGeoJSON(4).features, []);
});

test("erreurs lisibles", () => {
  assert.throws(() => a.get(), { name: "AdugboError", message: "argument manquant : code" });
  assert.throws(() => a.call("bidule"), /fonction inconnue : bidule/);
  assert.throws(() => a.loadFiles({ country: "{", metadata: "{}", units: "[]" }), /country.json/);
});

test("plusieurs moteurs indépendants, libération", async () => {
  await init();
  const vide = new Adugbo();
  assert.deepEqual(vide.countries(), []);
  const b = await Adugbo.create(paquet(ZZ));
  assert.deepEqual(b.countries(), ["zz"]);
  vide.free();
  assert.throws(() => vide.countries(), /libéré/);
  assert.deepEqual(b.countries(), ["zz"]);
});
