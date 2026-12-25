import type { Adugbo, Address, Issue } from "@atagba/adugbo-core";

/** { niveau: code }, par exemple { 1: "BJ03", 2: "BJ0301" }. */
export type Selection = Record<number, string>;

export interface Niveau { level: number; label: string; kind: string; hasBoundary: boolean }

export interface Schema {
  pays: string;
  nom: string;
  niveaux: Niveau[];
  regles: {
    has_postal_code?: boolean;
    requires_landmark?: boolean;
    landmark_placeholder?: string;
    phone_prefix?: string;
    phone_regex?: string | null;
    [k: string]: unknown;
  };
  /** Niveau à remplir au minimum (le plus fin qui a un contour). */
  niveauExige: number;
}

export interface Problemes {
  liste: Issue[];
  parChamp: Record<string, Issue[]>;
  valide: boolean;
}

export interface Resultat { code: string; name: string; level: number; path: string; score: number }

export function schemaDe(a: Adugbo, pays: string): Schema;
export function racine(pays: string): string;
export function options(a: Adugbo, pays: string, selection: Selection, niveau: number): { code: string; name: string; kind: string }[];
export function choisir(selection: Selection, niveau: number, code: string): Selection;
export function codeFinal(selection: Selection): string | null;
export function selectionDepuis(a: Adugbo, code: string | null | undefined): Selection;
export function rechercher(a: Adugbo, pays: string, texte: string, limite?: number): Resultat[];
export function depuisGps(a: Adugbo, lat: number, lon: number, options?: { rayon?: number }): {
  country: string;
  selection: Selection;
  inside: boolean;
  proche: { code: string; name: string; distance: number } | null;
} | null;
export function adresse(a: Adugbo, pays: string, selection: Selection, champs?: Partial<Address>): Address;
export function problemes(a: Adugbo, schema: Schema, selection: Selection, adresse: Address, niveauExige?: number): Problemes;
