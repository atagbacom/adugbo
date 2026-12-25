# @atagba/adugbo-react

Formulaire d'adresse pour React, fait pour les pays où l'adresse est un lieu et
un point de repère plutôt qu'une rue et un numéro. Il commence par le Bénin.

- **Recherche libre tolérante aux fautes** : « godome » trouve Godomey. Les
  homonymes sont distingués par leur chemin complet.
- **Listes en cascade** jusqu'au village ou au quartier : département, commune,
  arrondissement, village. Les libellés viennent des données du pays.
- **Bouton « Utiliser ma position »** : le GPS remplit les listes, et le
  village le plus proche est proposé.
- **Point de repère et téléphone**, vérifiés selon les règles du pays (format
  `+229 01 …` au Bénin).
- **Hors ligne** : le moteur tourne dans la page, sans aucune requête vers un
  service.

```sh
npm install @atagba/adugbo-react @atagba/adugbo-core @atagba/adugbo-bj
```

```js
import { useState } from "react";
import { AdugboAddress, useAdugbo } from "@atagba/adugbo-react";
import "@atagba/adugbo-react/style.css";          // facultatif
import * as bj from "@atagba/adugbo-bj";

export function Livraison() {
  const { adugbo, chargement } = useAdugbo(bj);
  const [adresse, setAdresse] = useState(null);
  const [valide, setValide] = useState(false);
  if (chargement) return <p>Chargement…</p>;
  return (
    <AdugboAddress
      adugbo={adugbo}
      country="bj"
      onChange={(a, p) => { setAdresse(a); setValide(p.valide); }}
    />
  );
}
```

`onChange` reçoit l'adresse au format commun d'Adugbo (`unit`, `hierarchy`,
`landmark`, `location`, `phone`…) et ses problèmes (`valide`, `liste`,
`parChamp`), avec les messages en français.

## Réglages

| Prop | Rôle |
|---|---|
| `value` / `defaultValue` | adresse contrôlée ou de départ |
| `requiredLevel` | niveau à remplir au minimum (par défaut l'arrondissement au Bénin, car les villages ne sont pas encore tous connus) |
| `fields` | champs libres : `landmark`, `phone`, `street_line`, `access_notes`, `postal_code` |
| `showSearch`, `showGps` | afficher la recherche, le bouton GPS |
| `showErrors` | `"touched"` (après passage dans le champ) ou `"always"` (par exemple après un envoi refusé) |
| `name` | champ caché avec l'adresse en JSON, pour un formulaire HTML classique |
| `labels` | remplacer les textes |

Plusieurs formulaires peuvent partager un moteur avec `<AdugboProvider adugbo={…}>`.
Pour un affichage entièrement à vous, `useAdugboAddress(...)` donne tout l'état
sans aucun HTML. La logique seule (`@atagba/adugbo-react/etat`) ne dépend pas de
React et sert aussi avec Vue ou Svelte.

## Bundlers

Vite et webpack 5 trouvent tout seuls le module WebAssembly et les données. Avec
esbuild, copiez `adugbo.wasm` à côté du script assemblé (voir
`demo/construire.mjs`).

Accessible : libellés reliés aux champs, liste de résultats au clavier (flèches,
Entrée, Échap), erreurs annoncées (`role="alert"`, `aria-invalid`).

Code : MIT ou Apache-2.0. Par [Àtagbà](https://github.com/atagbacom).
