import type { ReactNode, ReactElement } from "react";
import type { Adugbo, Address, DataPackage } from "@atagba/adugbo-core";
import type { Niveau, Problemes, Resultat, Schema, Selection } from "./etat.js";

export * from "./etat.js";

export type ChampLibre = "landmark" | "phone" | "street_line" | "access_notes" | "postal_code";

export interface AdugboAddressOptions {
  /** Moteur ; sinon celui d'un <AdugboProvider>. */
  adugbo?: Adugbo;
  /** Code pays : "bj". */
  country: string;
  /** Valeur contrôlée. */
  value?: Partial<Address> | null;
  /** Valeur de départ (non contrôlée). */
  defaultValue?: Partial<Address> | null;
  /** Appelé à chaque changement, pas au premier affichage. */
  onChange?: (adresse: Address, problemes: Problemes) => void;
  /** Niveau à remplir au minimum ; par défaut le plus fin qui a un contour (arrondissement au Bénin). */
  requiredLevel?: number;
  /** Rayon (m) dans lequel le village le plus proche d'un point GPS est proposé. 2000 par défaut. */
  gpsRadius?: number;
}

export interface AdugboAddressProps extends AdugboAddressOptions {
  /** Champs libres affichés, dans l'ordre. ["landmark", "phone"] par défaut. */
  fields?: ChampLibre[];
  showSearch?: boolean;
  showGps?: boolean;
  /** "touched" (après passage dans le champ, par défaut) ou "always". */
  showErrors?: "touched" | "always";
  /** Nom d'un champ caché contenant l'adresse en JSON, pour un envoi de formulaire HTML. */
  name?: string;
  /** Remplacer les textes de l'interface. */
  labels?: Partial<Record<"recherche" | "recherchePlaceholder" | "choisir" | "gps" | "aucun" | ChampLibre, string>>;
  legend?: ReactNode;
  className?: string;
}

export function AdugboAddress(props: AdugboAddressProps): ReactElement;
export function AdugboProvider(props: { adugbo: Adugbo; children?: ReactNode }): ReactElement;
export function useAdugbo(...paquets: DataPackage[]): { adugbo: Adugbo | null; erreur: Error | null; chargement: boolean };

export interface EtatAdresse {
  schema: Schema;
  niveaux: (Niveau & { requis: boolean; options: { code: string; name: string; kind: string }[]; value: string; choisir(code: string): void })[];
  selection: Selection;
  recherche: { texte: string; setTexte(t: string): void; resultats: Resultat[]; prendre(code: string): void };
  champs: Partial<Address>;
  setChamp(nom: ChampLibre | "location", valeur: unknown): void;
  gps: { etat: "repos" | "attente" | "ok" | "erreur"; message: string; localiser(): void };
  adresse: Address;
  problemes: Problemes;
  touches: Record<string, boolean>;
  toucher(champ: string): void;
  toutToucher(): void;
}

/** Tout l'état du formulaire, pour construire son propre affichage. */
export function useAdugboAddress(options: AdugboAddressOptions): EtatAdresse;
