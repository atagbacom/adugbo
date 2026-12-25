// Démonstration de <AdugboAddress /> sur les données du Bénin.
// make demo-react, puis ouvrir http://localhost:8765/
import { createElement as h, StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { AdugboAddress, useAdugbo } from "@atagba/adugbo-react";

const donnees = (f) => new URL(`./donnees/${f}`, location.href);
const bj = {
  files: {
    country: donnees("country.json"),
    metadata: donnees("metadata.json"),
    units: donnees("units.json"),
    places: donnees("places.json"),
    boundaries: donnees("boundaries.geojson"),
  },
};

// ?essai : adresse de départ, pour la vérification automatique
const essai = new URLSearchParams(location.search).has("essai");
const depart = essai ? { country: "bj", unit: "BJ030104040", landmark: "Portail bleu après la pharmacie", phone: "+229 01 97 00 00 00" } : undefined;

function Demo() {
  const { adugbo, erreur, chargement } = useAdugbo(bj);
  const [adresse, setAdresse] = useState(depart ?? null);
  const [etat, setEtat] = useState(null);
  if (erreur) return h("p", { className: "probleme" }, `Erreur : ${erreur.message}`);
  if (chargement) return h("p", null, "Chargement du moteur et des données…");
  const complete = adresse?.unit ? adugbo.address(adresse.unit) && { ...adugbo.address(adresse.unit), ...adresse, hierarchy: adugbo.address(adresse.unit).hierarchy } : null;
  if (essai) document.title = `adugbo-ok:${adresse?.unit ?? ""}`;
  return h("main", null,
    h("h1", null, "Adresse de livraison"),
    h(AdugboAddress, {
      adugbo,
      country: "bj",
      defaultValue: depart,
      showErrors: essai ? "always" : "touched",
      fields: ["landmark", "phone", "access_notes"],
      onChange: (a, p) => { setAdresse(a); setEtat(p); },
    }),
    h("section", { className: "resultat" },
      h("h2", null, "Ce que reçoit l'application"),
      complete
        ? h("pre", null, adugbo.format(complete, "label"))
        : h("p", null, "Choisissez un lieu."),
      etat && h("p", { className: etat.valide ? "bon" : "probleme" }, etat.valide ? "Adresse complète." : `${etat.liste.length} point(s) à corriger.`)));
}

createRoot(document.getElementById("appli")).render(h(StrictMode, null, h(Demo)));
