# @atagba/adugbo

Adugbo complet : le moteur (`@atagba/adugbo-core`) et les données de tous les
pays disponibles. Pour l'instant, il s'agit du Bénin (`@atagba/adugbo-bj`), avec
ses départements, communes, arrondissements, et les 5 290 villages et quartiers
de ville de la loi n° 2013-05.

```sh
npm install @atagba/adugbo
```

```js
import { adugbo } from "@atagba/adugbo";

const a = await adugbo();                  // tous les pays inclus
const b = await adugbo("bj");              // seulement le Bénin

a.search("godome", { level: 3 })[0].name;  // "Godomey"
a.locate(6.4969, 2.6289).units.at(-1).name;   // "4e arrondissement de Porto-Novo"
```

Le paquet exporte tout `@atagba/adugbo-core` (`Adugbo`, `init`, `AdugboError`,
les types), plus :

| Export | Rôle |
|---|---|
| `adugbo(...pays)` | moteur chargé avec les pays demandés, tous par défaut |
| `pays` | les paquets de données inclus, par code pays : `{ bj }` |

Toutes les méthodes du moteur (navigation, recherche, GPS, rattachement de
noms, adresses, GeoJSON) sont décrites dans le README de `@atagba/adugbo-core`.

Pour n'embarquer qu'un pays dans une application web, installez plutôt
`@atagba/adugbo-core` et le paquet de données voulu : le reste n'est alors pas
téléchargé.

## Licence

Code : au choix MIT ou Apache-2.0. Données : ODbL 1.0. Toute utilisation
publique doit citer :

> © les contributeurs d'OpenStreetMap (ODbL), OCHA (CC BY-IGO), geoBoundaries
> (CC BY 4.0), Wikidata (CC0). Compilation : Adugbo, Àtagbà.

Développé par Àtagbà, Porto-Novo, Bénin.
