# @atagba/adugbo-core

Le moteur [Adugbo](https://github.com/atagbacom/adugbo) en WebAssembly : découpage
administratif jusqu'au village et au quartier, recherche tolérante aux fautes,
point GPS → lieu, rattachement de noms saisis à la main, validation et écriture
d'adresses. Il fonctionne dans Node (20 et plus) et dans le navigateur, **hors
ligne** une fois chargé. Module de 0,6 Mo (environ 0,2 Mo compressé), aucune
dépendance.

Les données sont dans des paquets séparés, un par pays :

```sh
npm install @atagba/adugbo-core @atagba/adugbo-bj    # moteur + Bénin
npm install @atagba/adugbo                           # ou tout d'un coup
```

```js
import { Adugbo } from "@atagba/adugbo-core";
import * as bj from "@atagba/adugbo-bj";

const a = await Adugbo.create(bj);

a.get("BJ0301").name;                          // "Abomey-Calavi"
a.breadcrumb("BJ030104040");                   // "Atlantique > Abomey-Calavi > Godomey > Togoudo"
a.search("godome", { level: 3 })[0].code;      // "BJ030104" : faute tolérée
a.search("togoudo", { within: "BJ0301" });     // limité à une commune

const l = a.locate(6.407135, 2.33452);         // (lat, lon)
l.units.map((u) => u.name);                    // ["Atlantique", "Abomey-Calavi", "Godomey"]
l.nearest.unit.name;                           // "Togoudo"

a.match("Kobli", { level: 2 }).best.name;      // "Cobly"
a.matchHierarchy(["Atlantique", "Abomey Calavy", "Godome"]).code;   // "BJ030104"

a.toGeoJSON(2);                                // communes, pour Leaflet ou MapLibre
```

Les noms des fonctions suivent [spec/FONCTIONS.md](https://github.com/atagbacom/adugbo/blob/main/spec/FONCTIONS.md)
en camelCase (`placesIn`, `matchHierarchy`…). Les objets renvoyés gardent les clés
du format de données (`has_boundary`, `replaced_by`…). Les types TypeScript sont
fournis.

## Dans un navigateur

Le module et les données sont trouvés avec `new URL(..., import.meta.url)`, ce que
Vite, webpack 5, Parcel et esbuild comprennent sans configuration. Les données du
Bénin pèsent 4,8 Mo, environ 0,6 Mo une fois compressées par le serveur. Pour un
autre emplacement :

```js
import { init, Adugbo } from "@atagba/adugbo-core";
await init("/static/adugbo.wasm");
const a = await Adugbo.create({ files: { country: "/donnees/bj/country.json", /* … */ } });
```

`a.free()` libère la mémoire d'un moteur dont on n'a plus besoin.

Code : MIT ou Apache-2.0, au choix. Données : ODbL 1.0 (voir chaque paquet de
données). Par [Àtagbà](https://github.com/atagbacom).
