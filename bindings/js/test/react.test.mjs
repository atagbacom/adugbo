// <AdugboAddress /> rendu dans happy-dom, avec de vrais événements.
import { GlobalRegistrator } from "@happy-dom/global-registrator";
GlobalRegistrator.register({ url: "http://localhost/" });
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

const { act, createElement: h, StrictMode, useState } = await import("react");
const { createRoot } = await import("react-dom/client");
const { AdugboAddress, AdugboProvider, useAdugbo } = await import("@atagba/adugbo-react");
const { zz, paquet, ZZ } = await import("./outils.mjs");

const a = await zz();
let racine, conteneur;

async function rendre(el) {
  conteneur = document.createElement("div");
  document.body.append(conteneur);
  racine = createRoot(conteneur);
  await act(async () => racine.render(h(StrictMode, null, el)));
  return conteneur;
}
afterEach(async () => {
  await act(async () => racine?.unmount());
  conteneur?.remove();
});

const $ = (s) => conteneur.querySelector(s);
const $$ = (s) => [...conteneur.querySelectorAll(s)];
const selects = () => $$("select");
const choix = (sel) => [...sel.options].map((o) => o.textContent);

async function choisir(sel, valeur) {
  await act(async () => {
    sel.value = valeur;
    sel.dispatchEvent(new Event("change", { bubbles: true }));
  });
}
async function taper(el, texte) {
  const proto = el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
  await act(async () => {
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, texte);
    el.dispatchEvent(new Event("input", { bubbles: true }));
  });
}
async function quitter(el) {
  await act(async () => el.dispatchEvent(new FocusEvent("focusout", { bubbles: true })));
}

test("listes en cascade jusqu'au village", async () => {
  const recus = [];
  await rendre(h(AdugboAddress, { adugbo: a, country: "zz", onChange: (adr, p) => recus.push([adr, p]) }));
  assert.deepEqual($$("label").slice(1, 5).map((l) => l.textContent), ["Département", "Commune", "Arrondissement", "Village / Quartier"]);
  const [dep, com, arr, vil] = selects();
  assert.equal(com.disabled, true);
  await choisir(dep, "ZZ01");
  assert.deepEqual(choix(com), ["— Choisir —", "Abomey-Calavi", "Cotonou"]);
  await choisir(com, "ZZ0101");
  await choisir(arr, "ZZ010101");
  assert.deepEqual(choix(vil), ["— Choisir —", "Cadjèhoun", "Togoudo"]);
  await choisir(vil, "ZZ010101001");
  const [adr, p] = recus.at(-1);
  assert.equal(adr.unit, "ZZ010101001");
  assert.equal(adr.hierarchy.length, 4);
  assert.equal(p.valide, false); // repère manquant
  // changer la commune efface les niveaux inférieurs
  await choisir(com, "ZZ0102");
  assert.equal(arr.value, "");
  assert.equal(recus.at(-1)[0].unit, "ZZ0102");
});

test("recherche libre : homonymes distingués, clavier, choix", async () => {
  const recus = [];
  await rendre(h(AdugboAddress, { adugbo: a, country: "zz", onChange: (adr) => recus.push(adr) }));
  const champ = $("input[type=search]");
  await taper(champ, "togoudo");
  const options = $$("[role=option]");
  assert.equal(options.length, 2);
  assert.match(options[1].textContent, /Cotonou/);
  assert.equal(champ.getAttribute("aria-expanded"), "true");
  await act(async () => champ.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true })));
  assert.equal($$("[role=option]")[1].getAttribute("aria-selected"), "true");
  await act(async () => champ.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })));
  assert.equal(recus.at(-1).unit, "ZZ010201001");
  assert.equal(champ.value, "");
  assert.deepEqual(selects().map((s) => s.value), ["ZZ01", "ZZ0102", "ZZ010201", "ZZ010201001"]);
  // faute de frappe et clic
  await taper(champ, "cadjehou");
  await act(async () => $("[role=option]").click());
  assert.equal(recus.at(-1).unit, "ZZ010101002");
  await taper(champ, "zzzzzz");
  assert.equal($(".adugbo-vide").textContent, "Aucun lieu trouvé");
});

test("erreurs : affichées après passage dans le champ, ou toujours", async () => {
  await rendre(h(AdugboAddress, { adugbo: a, country: "zz" }));
  assert.equal($(".adugbo-erreur"), null);
  const repere = $("textarea");
  assert.equal(repere.placeholder, "Carrefour, pharmacie…");
  assert.equal(repere.required, true);
  await quitter(repere);
  assert.equal($(".adugbo-landmark .adugbo-erreur").textContent, "Un point de repère est obligatoire");
  assert.equal(repere.getAttribute("aria-invalid"), "true");
  await taper(repere, "Portail bleu après la pharmacie");
  assert.equal($(".adugbo-landmark .adugbo-erreur"), null);
  await act(async () => racine.unmount());
  conteneur.remove();
  racine = null;

  await rendre(h(AdugboAddress, { adugbo: a, country: "zz", showErrors: "always" }));
  assert.match($(".adugbo-erreur").textContent, /département/);
  assert.equal($("fieldset").dataset.valide, "false");
});

test("GPS : position acceptée, refusée, hors du pays", async () => {
  let reponse;
  Object.defineProperty(navigator, "geolocation", {
    configurable: true,
    value: { getCurrentPosition: (ok, ko) => reponse(ok, ko) },
  });
  const recus = [];
  await rendre(h(AdugboAddress, { adugbo: a, country: "zz", gpsRadius: 10000, onChange: (adr) => recus.push(adr) }));
  const bouton = $(".adugbo-gps button");

  reponse = (ok) => ok({ coords: { latitude: 0.38, longitude: 0.38, accuracy: 12.4 } });
  await act(async () => bouton.click());
  assert.deepEqual(selects().map((s) => s.value), ["ZZ01", "ZZ0101", "ZZ010101", "ZZ010101001"]);
  assert.deepEqual(recus.at(-1).location, { lat: 0.38, lon: 0.38, accuracy_m: 12 });
  assert.match($("[role=status]").textContent, /Position trouvée : Ouémé-Test > Abomey-Calavi > Godomey > Togoudo/);

  reponse = (ok, ko) => ko({ code: 1 });
  await act(async () => bouton.click());
  assert.match($("[role=status]").textContent, /Localisation refusée/);

  reponse = (ok) => ok({ coords: { latitude: 48.86, longitude: 2.34 } });
  await act(async () => bouton.click());
  assert.match($("[role=status]").textContent, /n'est pas au Zédie/);
});

test("valeur contrôlée, champ caché pour un formulaire HTML", async () => {
  let changer;
  function Parent() {
    const [v, setV] = useState({ country: "zz", unit: "ZZ010201001", landmark: "Marché" });
    changer = setV;
    return h(AdugboAddress, { adugbo: a, country: "zz", value: v, onChange: setV, name: "adresse" });
  }
  await rendre(h(Parent));
  assert.deepEqual(selects().map((s) => s.value), ["ZZ01", "ZZ0102", "ZZ010201", "ZZ010201001"]);
  assert.equal($("textarea").value, "Marché");
  const cache = JSON.parse($("input[type=hidden][name=adresse]").value);
  assert.equal(cache.unit, "ZZ010201001");
  assert.equal(cache.hierarchy[0].name, "Ouémé-Test");
  await act(async () => changer({ country: "zz", unit: "ZZ010101" }));
  assert.deepEqual(selects().map((s) => s.value), ["ZZ01", "ZZ0101", "ZZ010101", ""]);
  assert.equal($("textarea").value, "");
});

test("moteur par contexte et chargement avec useAdugbo", async () => {
  await rendre(h(AdugboProvider, { adugbo: a }, h(AdugboAddress, { country: "zz", showSearch: false, showGps: false, fields: [] })));
  assert.equal($("input[type=search]"), null);
  assert.equal($(".adugbo-gps"), null);
  assert.equal(selects().length, 4);
  await act(async () => racine.unmount());
  conteneur.remove();

  const zzPaquet = paquet(ZZ);
  function Appli() {
    const { adugbo, chargement } = useAdugbo(zzPaquet);
    return chargement ? h("p", null, "Chargement…") : h(AdugboAddress, { adugbo, country: "zz" });
  }
  await rendre(h(Appli));
  for (let i = 0; i < 50 && !$("select"); i++) await act(() => new Promise((r) => setTimeout(r, 10)));
  assert.equal(selects().length, 4);
});

test("sans moteur : message clair", async () => {
  const erreurs = [];
  const avant = console.error;
  console.error = () => {};
  class Garde extends (await import("react")).Component {
    state = { e: null };
    static getDerivedStateFromError(e) { return { e }; }
    componentDidCatch(e) { erreurs.push(e.message); }
    render() { return this.state.e ? null : this.props.children; }
  }
  try {
    await rendre(h(Garde, null, h(AdugboAddress, { country: "zz" })));
  } finally {
    console.error = avant;
  }
  assert.match(erreurs[0], /AdugboProvider/);
});
