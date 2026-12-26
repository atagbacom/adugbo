// Les trois paquets npm assemblés comme après `npm install @atagba/adugbo`.
import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { pathToFileURL } from "node:url";

import { fabriquer } from "../donnees/paquet_donnees.mjs";
import { BJ, BJ_PRESENT, RACINE } from "./outils.mjs";

const skip = !BJ_PRESENT && "données du Bénin non fabriquées (make donnees)";
const tmp = mkdtempSync(join(tmpdir(), "adugbo-npm-"));
after(() => rmSync(tmp, { recursive: true, force: true }));

test("@atagba/adugbo charge le moteur et le Bénin", { skip }, async () => {
  // copies et non liens : Node résout un lien vers son vrai dossier, hors de node_modules
  const nm = join(tmp, "appli/node_modules/@atagba");
  mkdirSync(nm, { recursive: true });
  cpSync(join(RACINE, "bindings/js/core"), join(nm, "adugbo-core"), { recursive: true });
  cpSync(join(RACINE, "bindings/js/adugbo"), join(nm, "adugbo"), { recursive: true });
  fabriquer(BJ, nm);
  writeFileSync(join(tmp, "appli/essai.mjs"), `
    import { adugbo, pays } from "@atagba/adugbo";
    export const bj = pays.bj;
    export const a = await adugbo("bj");
    export const refus = await adugbo("zz").then(() => null, (e) => e.message);
  `);
  const m = await import(pathToFileURL(join(tmp, "appli/essai.mjs")));
  assert.equal(m.bj.version, JSON.parse(readFileSync(join(BJ, "metadata.json"), "utf8")).data_version);
  assert.match(m.bj.attribution, /OpenStreetMap/);
  assert.deepEqual(m.a.countries(), ["bj"]);
  assert.equal(m.a.search("godome", { level: 3 })[0].code, "BJ030104");
  assert.match(m.refus, /pays non inclus : zz/);
});
