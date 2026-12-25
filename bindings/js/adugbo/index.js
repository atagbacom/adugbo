// @atagba/adugbo : le moteur et toutes les données disponibles.
//
//   import { adugbo } from "@atagba/adugbo";
//   const a = await adugbo();          // tous les pays
//   const b = await adugbo("bj");      // seulement le Bénin

import { Adugbo } from "@atagba/adugbo-core";
import * as bj from "@atagba/adugbo-bj";

export * from "@atagba/adugbo-core";

/** Paquets de données inclus, par code pays. */
export const pays = { bj };

/** Moteur chargé avec les pays demandés (tous par défaut). */
export function adugbo(...codes) {
  const choisis = codes.length ? codes : Object.keys(pays);
  const inconnus = choisis.filter((c) => !(c in pays));
  if (inconnus.length) {
    return Promise.reject(new Error(`pays non inclus : ${inconnus.join(", ")} (disponibles : ${Object.keys(pays).join(", ")})`));
  }
  return Adugbo.create(...choisis.map((c) => pays[c]));
}
