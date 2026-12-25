// @atagba/adugbo-react : formulaire d'adresse <AdugboAddress /> et hooks.
//
//   import { useAdugbo, AdugboAddress } from "@atagba/adugbo-react";
//   import * as bj from "@atagba/adugbo-bj";
//
//   function Livraison() {
//     const { adugbo } = useAdugbo(bj);
//     const [adresse, setAdresse] = useState(null);
//     if (!adugbo) return <p>Chargement…</p>;
//     return <AdugboAddress adugbo={adugbo} country="bj" onChange={(a, { valide }) => setAdresse(a)} />;
//   }
//
// Écrit sans JSX (createElement) : aucun outil de compilation, le fichier publié
// est celui qu'on lit.

import { createContext, createElement as h, useCallback, useContext, useEffect, useId, useMemo, useRef, useState } from "react";
import { Adugbo } from "@atagba/adugbo-core";

import * as etat from "./etat.js";

export * from "./etat.js";

// ------------------------------------------------------------------ moteur

const Contexte = createContext(null);

/** Rend un moteur disponible à tous les <AdugboAddress /> en dessous. */
export function AdugboProvider({ adugbo, children }) {
  return h(Contexte.Provider, { value: adugbo }, children);
}

/**
 * Crée un moteur chargé avec les paquets de données donnés.
 * Renvoie { adugbo, erreur, chargement } ; `adugbo` est null tant que rien n'est prêt.
 */
export function useAdugbo(...paquets) {
  const [r, setR] = useState({ adugbo: null, erreur: null, chargement: true });
  useEffect(() => {
    let annule = false;
    let moteur = null;
    Adugbo.create(...paquets).then(
      (a) => {
        moteur = a;
        if (annule) a.free();
        else setR({ adugbo: a, erreur: null, chargement: false });
      },
      (e) => !annule && setR({ adugbo: null, erreur: e, chargement: false }),
    );
    return () => {
      annule = true;
      moteur?.free();
    };
    // Les paquets sont des modules importés : stables d'un rendu à l'autre.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, paquets);
  return r;
}

function useMoteur(adugbo) {
  const duContexte = useContext(Contexte);
  const a = adugbo ?? duContexte;
  if (!a) throw new Error("AdugboAddress : passez adugbo={...} ou placez le formulaire dans un <AdugboProvider>");
  return a;
}

// ------------------------------------------------------------------ hook du formulaire

const CHAMPS = ["street_line", "postal_code", "landmark", "phone", "access_notes", "location"];

function champsDe(v) {
  const r = {};
  for (const k of CHAMPS) if (v?.[k] != null) r[k] = v[k];
  return r;
}

/**
 * Tout l'état d'un formulaire d'adresse, sans l'affichage : pour construire son
 * propre formulaire. <AdugboAddress /> n'est que ce hook et du HTML.
 */
export function useAdugboAddress({ adugbo, country, value, defaultValue, onChange, requiredLevel, gpsRadius = 2000 } = {}) {
  const a = useMoteur(adugbo);
  const schema = useMemo(() => etat.schemaDe(a, country), [a, country]);
  const depart = value ?? defaultValue;
  const [selection, setSelection] = useState(() => etat.selectionDepuis(a, depart?.unit));
  const [champs, setChamps] = useState(() => champsDe(depart));
  const [texte, setTexte] = useState("");
  const [gps, setGps] = useState({ etat: "repos", message: "" });
  const [touches, setTouches] = useState({});

  const adresse = useMemo(() => etat.adresse(a, country, selection, champs), [a, country, selection, champs]);
  const problemes = useMemo(
    () => etat.problemes(a, schema, selection, adresse, requiredLevel ?? schema.niveauExige),
    [a, schema, selection, adresse, requiredLevel],
  );

  // Valeur contrôlée : si le parent change `value`, on s'aligne dessus.
  const emise = useRef(null);
  const cle = value ? JSON.stringify(value) : null;
  useEffect(() => {
    if (cle == null || cle === emise.current) return;
    setSelection(etat.selectionDepuis(a, value.unit));
    setChamps(champsDe(value));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cle, a]);

  // Prévenir le parent à chaque changement réel (pas au premier rendu).
  const rappel = useRef(onChange);
  rappel.current = onChange;
  const premier = useRef(true);
  const json = JSON.stringify(adresse);
  useEffect(() => {
    if (premier.current) {
      premier.current = false;
      emise.current = json;
      return;
    }
    if (json === emise.current) return;
    emise.current = json;
    rappel.current?.(adresse, problemes);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [json]);

  const toucher = useCallback((nom) => setTouches((t) => (t[nom] ? t : { ...t, [nom]: true })), []);

  const niveaux = schema.niveaux.map((l) => ({
    ...l,
    requis: l.level <= (requiredLevel ?? schema.niveauExige),
    options: etat.options(a, country, selection, l.level),
    value: selection[l.level] ?? "",
    choisir: (code) => {
      setSelection((s) => etat.choisir(s, l.level, code));
      toucher("unit");
    },
  }));

  const resultats = useMemo(() => etat.rechercher(a, country, texte), [a, country, texte]);

  const prendre = useCallback(
    (code) => {
      setSelection(etat.selectionDepuis(a, code));
      setTexte("");
      toucher("unit");
    },
    [a, toucher],
  );

  const setChamp = useCallback((nom, v) => setChamps((c) => ({ ...c, [nom]: v })), []);

  const localiser = useCallback(() => {
    const geo = globalThis.navigator?.geolocation;
    if (!geo) {
      setGps({ etat: "erreur", message: "La localisation n'est pas disponible sur cet appareil." });
      return;
    }
    setGps({ etat: "attente", message: "Recherche de votre position…" });
    geo.getCurrentPosition(
      (p) => {
        const { latitude: lat, longitude: lon, accuracy } = p.coords;
        const r = etat.depuisGps(a, lat, lon, { rayon: gpsRadius });
        if (!r || r.country !== country) {
          setGps({ etat: "erreur", message: `Cette position n'est pas au ${schema.nom}.` });
          return;
        }
        setSelection(r.selection);
        setChamps((c) => ({ ...c, location: { lat, lon, ...(accuracy != null ? { accuracy_m: Math.round(accuracy) } : {}) } }));
        toucher("unit");
        const lieu = a.breadcrumb(etat.codeFinal(r.selection));
        setGps({
          etat: "ok",
          message: r.inside ? `Position trouvée : ${lieu}.` : `Position proche de ${lieu} : vérifiez.`,
        });
      },
      (e) => {
        const refus = e?.code === 1;
        setGps({ etat: "erreur", message: refus ? "Localisation refusée. Choisissez le lieu dans la liste." : "Position introuvable. Choisissez le lieu dans la liste." });
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 60000 },
    );
  }, [a, country, gpsRadius, schema.nom, toucher]);

  return {
    schema,
    niveaux,
    selection,
    recherche: { texte, setTexte, resultats, prendre },
    champs,
    setChamp,
    gps: { ...gps, localiser },
    adresse,
    problemes,
    touches,
    toucher,
    toutToucher: () => setTouches(Object.fromEntries(["unit", ...CHAMPS].map((k) => [k, true]))),
  };
}

// ------------------------------------------------------------------ composant

const LIBELLES = {
  recherche: "Rechercher un lieu",
  recherchePlaceholder: "Village, quartier, arrondissement…",
  choisir: "— Choisir —",
  gps: "Utiliser ma position",
  landmark: "Point de repère",
  phone: "Téléphone",
  street_line: "Rue et numéro",
  access_notes: "Indications d'accès",
  postal_code: "Code postal",
  aucun: "Aucun lieu trouvé",
};

const majuscule = (s) => (s ? s[0].toUpperCase() + s.slice(1) : s);

function Erreurs({ id, liste }) {
  if (!liste?.length) return null;
  return h("p", { id, className: "adugbo-erreur", role: "alert" }, liste.map((i) => majuscule(i.message)).join(" "));
}

function Recherche({ f, ids, libelles }) {
  const { texte, setTexte, resultats, prendre } = f.recherche;
  const [actif, setActif] = useState(0);
  const ouvert = texte.trim().length >= 2;
  useEffect(() => setActif(0), [texte]);
  const clavier = (e) => {
    if (!ouvert) return;
    if (e.key === "ArrowDown") setActif((i) => Math.min(i + 1, resultats.length - 1));
    else if (e.key === "ArrowUp") setActif((i) => Math.max(i - 1, 0));
    else if (e.key === "Enter" && resultats[actif]) prendre(resultats[actif].code);
    else if (e.key === "Escape") setTexte("");
    else return;
    e.preventDefault();
  };
  return h("div", { className: "adugbo-recherche" },
    h("label", { htmlFor: ids.recherche }, libelles.recherche),
    h("input", {
      id: ids.recherche,
      type: "search",
      role: "combobox",
      autoComplete: "off",
      "aria-expanded": ouvert,
      "aria-controls": ids.liste,
      "aria-activedescendant": ouvert && resultats[actif] ? `${ids.liste}-${actif}` : undefined,
      placeholder: libelles.recherchePlaceholder,
      value: texte,
      onChange: (e) => setTexte(e.target.value),
      onKeyDown: clavier,
    }),
    ouvert && h("ul", { id: ids.liste, role: "listbox", className: "adugbo-resultats" },
      resultats.length
        ? resultats.map((r, i) => h("li", {
            key: r.code,
            id: `${ids.liste}-${i}`,
            role: "option",
            "aria-selected": i === actif,
            "data-code": r.code,
            onMouseDown: (e) => e.preventDefault(),
            onClick: () => prendre(r.code),
          }, h("span", { className: "adugbo-nom" }, r.name), " ", h("small", null, r.path)))
        : h("li", { className: "adugbo-vide", "aria-disabled": true }, libelles.aucun)));
}

/**
 * Formulaire d'adresse complet : recherche libre, listes en cascade, position
 * GPS, point de repère, téléphone, messages d'erreur.
 *
 * Props : adugbo, country, value | defaultValue, onChange(adresse, { valide, liste, parChamp }),
 * requiredLevel, fields (champs libres affichés), showSearch, showGps,
 * showErrors ("touched" | "always"), name (champ caché pour un envoi de formulaire HTML),
 * labels, legend, className.
 */
export function AdugboAddress(props) {
  const {
    fields = ["landmark", "phone"],
    showSearch = true,
    showGps = true,
    showErrors = "touched",
    name,
    labels,
    legend,
    className,
  } = props;
  const f = useAdugboAddress(props);
  const base = useId();
  const ids = { recherche: `${base}-recherche`, liste: `${base}-liste` };
  const libelles = { ...LIBELLES, ...labels };
  const regles = f.schema.regles;
  const visible = (champ) => showErrors === "always" || f.touches[champ];
  const erreurs = (champ) => (visible(champ) ? f.problemes.parChamp[champ] : null);

  const champLibre = (k) => {
    const id = `${base}-${k}`;
    const err = erreurs(k);
    const requis = k === "landmark" ? !!regles.requires_landmark : k === "postal_code" ? !!regles.has_postal_code : false;
    const commun = {
      id,
      name: name ? undefined : k,
      value: f.champs[k] ?? "",
      required: requis,
      "aria-invalid": err ? true : undefined,
      "aria-describedby": err ? `${id}-erreur` : undefined,
      onChange: (e) => f.setChamp(k, e.target.value),
      onBlur: () => f.toucher(k),
    };
    const saisie = k === "landmark" || k === "access_notes"
      ? h("textarea", { ...commun, rows: 2, placeholder: k === "landmark" ? regles.landmark_placeholder : undefined })
      : h("input", {
          ...commun,
          type: k === "phone" ? "tel" : "text",
          inputMode: k === "phone" ? "tel" : undefined,
          autoComplete: k === "phone" ? "tel" : undefined,
          placeholder: k === "phone" && regles.phone_prefix ? `${regles.phone_prefix} 01 …` : undefined,
        });
    return h("div", { key: k, className: `adugbo-champ adugbo-${k}` },
      h("label", { htmlFor: id }, libelles[k] ?? k),
      saisie,
      h(Erreurs, { id: `${id}-erreur`, liste: err }));
  };

  const errUnit = [...(erreurs("unit") ?? []), ...(erreurs("hierarchy") ?? []), ...(erreurs("location") ?? [])];
  return h("fieldset", { className: ["adugbo", className].filter(Boolean).join(" "), "data-valide": f.problemes.valide },
    legend && h("legend", null, legend),
    showSearch && h(Recherche, { f, ids, libelles }),
    h("div", { className: "adugbo-niveaux" },
      f.niveaux.map((l) => {
        const id = `${base}-niveau-${l.level}`;
        return h("div", { key: l.level, className: `adugbo-champ adugbo-niveau adugbo-${l.kind}` },
          h("label", { htmlFor: id }, l.label),
          h("select", {
            id,
            value: l.value,
            required: l.requis,
            disabled: !l.options.length,
            "aria-invalid": errUnit.length && l.requis && !l.value ? true : undefined,
            onChange: (e) => l.choisir(e.target.value),
          },
          h("option", { value: "" }, libelles.choisir),
          l.options.map((o) => h("option", { key: o.code, value: o.code }, o.name))));
      })),
    h(Erreurs, { id: `${base}-unit-erreur`, liste: errUnit }),
    showGps && h("div", { className: "adugbo-gps" },
      h("button", { type: "button", onClick: f.gps.localiser, disabled: f.gps.etat === "attente" }, libelles.gps),
      h("span", { className: `adugbo-gps-${f.gps.etat}`, role: "status", "aria-live": "polite" }, f.gps.message)),
    fields.map(champLibre),
    name && h("input", { type: "hidden", name, value: f.adresse.unit ? JSON.stringify(f.adresse) : "" }));
}
