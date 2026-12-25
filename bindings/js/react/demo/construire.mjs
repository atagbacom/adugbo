// Assemble la démonstration avec esbuild et la sert : node react/demo/construire.mjs [--servir]
// Sortie : data/build/demo-react/ (page, module WebAssembly, données du Bénin).
import { copyFileSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { createServer } from "node:http";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import { build } from "esbuild";

const ICI = dirname(fileURLToPath(import.meta.url));
const RACINE = resolve(ICI, "../../../..");
const SORTIE = join(RACINE, "data/build/demo-react");

rmSync(SORTIE, { recursive: true, force: true });
mkdirSync(join(SORTIE, "donnees"), { recursive: true });
await build({
  entryPoints: [join(ICI, "demo.js")],
  bundle: true,
  format: "esm",
  minify: true,
  outfile: join(SORTIE, "demo.js"),
  define: { "process.env.NODE_ENV": '"production"' },
  logLevel: "warning",
});
// esbuild ne copie pas les fichiers désignés par new URL(..., import.meta.url) : le module
// WebAssembly doit être posé à côté du script assemblé.
copyFileSync(join(ICI, "../../core/adugbo.wasm"), join(SORTIE, "adugbo.wasm"));
copyFileSync(join(ICI, "index.html"), join(SORTIE, "index.html"));
copyFileSync(join(ICI, "../style.css"), join(SORTIE, "style.css"));
for (const f of ["country.json", "metadata.json", "units.json", "places.json", "boundaries.geojson"]) {
  copyFileSync(join(RACINE, "data/build/bj", f), join(SORTIE, "donnees", f));
}
console.log(SORTIE);

if (process.argv.includes("--servir")) {
  const types = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm", ".json": "application/json", ".geojson": "application/json" };
  const port = Number(process.env.PORT ?? 8765);
  createServer((req, res) => {
    const chemin = decodeURIComponent(new URL(req.url, "http://x").pathname);
    // Pour une capture d'écran automatique (firefox --screenshot attend l'événement load) :
    // /essai.html est la page avec une image servie 3 s plus tard, le temps que le moteur charge.
    if (chemin === "/attendre") {
      setTimeout(() => res.writeHead(200, { "content-type": "image/gif" }).end(Buffer.from("R0lGODlhAQABAAAAACw=", "base64")), 3000);
      return;
    }
    if (chemin === "/essai.html") {
      const page = readFileSync(join(SORTIE, "index.html"), "utf8").replace("</body>", '<img src="/attendre" alt="" hidden></body>');
      res.writeHead(200, { "content-type": types[".html"] }).end(page);
      return;
    }
    const f = join(SORTIE, chemin === "/" ? "index.html" : chemin);
    try {
      if (!f.startsWith(SORTIE)) throw new Error();
      res.writeHead(200, { "content-type": types[extname(f)] ?? "application/octet-stream" }).end(readFileSync(f));
    } catch {
      res.writeHead(404).end("introuvable");
    }
  }).listen(port, "127.0.0.1", () => console.log(`http://localhost:${port}/`));
}
