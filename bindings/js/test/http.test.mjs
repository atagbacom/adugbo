// Chargement par fetch, comme dans un navigateur : données servies en HTTP.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { join } from "node:path";
import { after, test } from "node:test";

import { Adugbo } from "../core/index.js";
import { ZZ } from "./outils.mjs";

const serveur = createServer((req, res) => {
  try {
    const corps = readFileSync(join(ZZ, decodeURIComponent(new URL(req.url, "http://x").pathname)));
    res.writeHead(200, { "content-type": "application/json" }).end(corps);
  } catch {
    res.writeHead(404).end();
  }
});
await new Promise((ok) => serveur.listen(0, "127.0.0.1", ok));
after(() => serveur.close());
const base = `http://127.0.0.1:${serveur.address().port}/`;

test("données chargées par HTTP", async () => {
  const files = { country: "country.json", metadata: "metadata.json", units: "units.json", boundaries: "boundaries.geojson" };
  const a = await Adugbo.create({ files: Object.fromEntries(Object.entries(files).map(([k, f]) => [k, new URL(f, base)])) });
  assert.equal(a.locate(0.38, 0.38).units.at(-1).code, "ZZ010101");
  // places.json absent : les villages viennent de units.json, rien ne manque pour la navigation
  assert.equal(a.get("ZZ010101001").name, "Togoudo");
});

test("fichier absent : erreur claire", async () => {
  const a = await Adugbo.create();
  await assert.rejects(a.load({ files: { country: new URL("absent.json", base), metadata: new URL("metadata.json", base), units: new URL("units.json", base) } }), /HTTP 404/);
});
