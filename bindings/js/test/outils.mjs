import { existsSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

import { Adugbo } from "../core/index.js";

export const RACINE = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
export const ZZ = join(RACINE, "core/tests/fixtures/zz");
export const BJ = join(RACINE, "data/build/bj");
export const BJ_PRESENT = existsSync(join(BJ, "units.json"));

const FICHIERS = { country: "country.json", metadata: "metadata.json", units: "units.json", places: "places.json", boundaries: "boundaries.geojson" };

/** Un « paquet de données » qui pointe vers un dossier. */
export function paquet(dossier) {
  const base = pathToFileURL(dossier + "/");
  return { files: Object.fromEntries(Object.entries(FICHIERS).map(([k, f]) => [k, new URL(f, base)])) };
}

export async function zz() {
  const a = await Adugbo.create();
  const lire = (f) => readFileSync(join(ZZ, f), "utf8");
  return a.loadFiles(Object.fromEntries(Object.entries(FICHIERS).map(([k, f]) => [k, lire(f)])));
}
