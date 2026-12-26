// Fabrique le paquet npm de données d'un pays (@atagba/adugbo-bj…).
//
//   node bindings/js/donnees/paquet_donnees.mjs data/build/bj [--sortie data/build/npm]
//
// Écrit data/build/npm/adugbo-bj/ : les fichiers JSON, un index.js qui donne
// leurs URL, ses types, package.json (version = celle des données), README et
// licence ODbL. `npm pack` ou `npm publish` dans ce dossier, sans autre outil.

import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const RACINE = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const FICHIERS = { country: "country.json", metadata: "metadata.json", units: "units.json", places: "places.json", boundaries: "boundaries.geojson" };

export function fabriquer(dossier, sortie = join(RACINE, "data/build/npm")) {
  const meta = JSON.parse(readFileSync(join(dossier, "metadata.json"), "utf8"));
  const schema = JSON.parse(readFileSync(join(dossier, "country.json"), "utf8"));
  const { country: pays, data_version: version, attribution } = meta;
  const nom = `@atagba/adugbo-${pays}`;
  const cible = join(sortie, `adugbo-${pays}`);
  rmSync(cible, { recursive: true, force: true });
  mkdirSync(cible, { recursive: true });

  for (const f of Object.values(FICHIERS)) copyFileSync(join(dossier, f), join(cible, f));
  copyFileSync(join(RACINE, "data/LICENSE-ODbL.txt"), join(cible, "LICENSE"));

  const urls = Object.entries(FICHIERS).map(([k, f]) => `  ${k}: new URL("./${f}", import.meta.url),`).join("\n");
  writeFileSync(join(cible, "index.js"), `// ${nom} : données ${schema.name} pour Adugbo, version ${version}.
// Licence ODbL 1.0. Attribution obligatoire : ${attribution}

export const country = ${JSON.stringify(pays)};
export const version = ${JSON.stringify(version)};
export const attribution = ${JSON.stringify(attribution)};

/** Emplacement des fichiers, à donner à Adugbo.create() ou a.load(). */
export const files = {
${urls}
};
`);
  writeFileSync(join(cible, "index.d.ts"), `export const country: ${JSON.stringify(pays)};
export const version: string;
export const attribution: string;
export const files: Record<"country" | "metadata" | "units" | "places" | "boundaries", URL>;
`);
  const c = meta.counts ?? {};
  const niveaux = (schema.levels ?? []).map((l) => `${c[`niveau_${l.level}`] ?? "?"} ${l.label_plural.toLowerCase()}`).join(", ");
  const moteur = meta.format_version.split(".").slice(0, 2).join(".");
  writeFileSync(join(cible, "README.md"), `# ${nom}

Données ${schema.name} pour le moteur Adugbo (\`@atagba/adugbo-core\`) : le
découpage administratif jusqu'au village et au quartier, avec les positions et
les contours.

**Contenu de la version ${version} :** ${niveaux}${c.places ? `, ${c.places} lieux-dits` : ""}.

## Utilisation

\`\`\`sh
npm install @atagba/adugbo-core ${nom}
\`\`\`

\`\`\`js
import { Adugbo } from "@atagba/adugbo-core";
import * as ${pays} from "${nom}";

const a = await Adugbo.create(${pays});
a.level("${pays}", 1).map((u) => u.name);
\`\`\`

Le paquet exporte :

| Export | Contenu |
|---|---|
| \`country\` | code du pays : \`"${pays}"\` |
| \`version\` | version des données : \`"${version}"\` |
| \`attribution\` | texte à citer pour toute utilisation publique |
| \`files\` | URL des fichiers, à donner à \`Adugbo.create()\` ou \`a.load()\` |

Les fichiers sont aussi accessibles directement, par exemple
\`${nom}/units.json\` : ${Object.values(FICHIERS).map((f) => `\`${f}\``).join(", ")}.

## Versions

Le numéro de version est celui des données : année, mois, correction. Les
codes des lieux ne changent jamais d'une version à l'autre. Un lieu supprimé ou
déplacé garde son code, marqué inactif, avec le code de son remplaçant.

Ces données sont au format ${meta.format_version}. Elles demandent
\`@atagba/adugbo-core\` ${moteur} ou plus récent.

## Licence

Données sous licence ODbL 1.0 (fichier \`LICENSE\`). Toute utilisation publique
doit citer :

> ${attribution}
`);
  const paquet = {
    name: nom,
    version,
    description: `Données Adugbo ${schema.name} : découpage administratif jusqu'au village, positions et contours.`,
    type: "module",
    main: "./index.js",
    types: "./index.d.ts",
    exports: {
      ".": { types: "./index.d.ts", default: "./index.js" },
      ...Object.fromEntries(Object.values(FICHIERS).map((f) => [`./${f}`, `./${f}`])),
    },
    files: ["index.js", "index.d.ts", ...Object.values(FICHIERS), "README.md", "LICENSE"],
    sideEffects: false,
    // Format X.Y.Z : lisible par le moteur X.Y ou plus (spec/FORMAT.md).
    peerDependencies: { "@atagba/adugbo-core": `>=${moteur}.0` },
    keywords: ["adugbo", "gazetteer", "administrative-boundaries", schema.name.toLowerCase()],
    license: "ODbL-1.0",
    author: "Àtagbà <atagba.com@gmail.com>",
    repository: { type: "git", url: "git+https://github.com/atagbacom/adugbo.git" },
  };
  writeFileSync(join(cible, "package.json"), JSON.stringify(paquet, null, 2) + "\n");
  return cible;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const i = args.indexOf("--sortie");
  const sortie = i >= 0 ? resolve(args.splice(i, 2)[1]) : undefined;
  const dossier = args[0];
  if (!dossier || !existsSync(join(dossier, "units.json"))) {
    console.error("usage : node paquet_donnees.mjs data/build/<pays> [--sortie DOSSIER]");
    process.exit(1);
  }
  console.log(fabriquer(resolve(dossier), sortie));
}
