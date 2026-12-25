# @atagba/adugbo

[Adugbo](https://github.com/atagbacom/adugbo) complet : le moteur
(`@atagba/adugbo-core`) et les données de tous les pays disponibles (pour
l'instant `@atagba/adugbo-bj`, le Bénin).

```js
import { adugbo } from "@atagba/adugbo";

const a = await adugbo();                  // tous les pays inclus
a.search("godome", { level: 3 })[0].name;  // "Godomey"
```

Pour n'embarquer qu'un pays, installez plutôt `@atagba/adugbo-core` et le
paquet de données voulu. Toutes les fonctions sont décrites dans le README de
`@atagba/adugbo-core`.

Code : MIT ou Apache-2.0. Données : ODbL 1.0.
