// Types de @atagba/adugbo-core. Les objets suivent spec/FORMAT.md (clés en snake_case).

export interface Unit {
  code: string;
  country: string;
  level: number;
  kind: string;
  name: string;
  parent: string | null;
  aliases: string[];
  names: Record<string, string>;
  /** [lon, lat], comme en GeoJSON. */
  center: [number, number] | null;
  has_boundary: boolean;
  active: boolean;
  replaced_by: string | null;
  population: number | null;
  population_year: number | null;
  verified: boolean;
  sources: Record<string, unknown>;
}

export interface Hit extends Unit {
  score: number;
  /** Le nom ou l'alias qui a été reconnu. */
  matched: string;
  exact: boolean;
}

export type Confidence = "exact" | "high" | "low" | "none";

export interface Match {
  best: Hit | null;
  alternatives: Hit[];
  ambiguous: boolean;
  confidence: Confidence;
}

export interface HierarchyMatch {
  code: string | null;
  consistent: boolean;
  levels: (Match & { level: number })[];
  issues: string[];
}

export interface Nearby {
  unit: Unit;
  distance_m: number;
}

export interface Location {
  country: string;
  /** Du niveau 1 au plus fin qui a un contour. */
  units: Unit[];
  /** Le lieu sans contour le plus proche (village, quartier). */
  nearest: Nearby | null;
  /** Faux si le point est hors des contours et rattaché au plus proche. */
  inside: boolean;
}

export interface Address {
  country: string;
  unit: string;
  hierarchy: { level: number; code: string; name: string }[];
  street_line?: string;
  postal_code?: string;
  landmark?: string;
  location?: { lat: number; lon: number; accuracy_m?: number };
  place_type?: string;
  phone?: string;
  access_notes?: string;
}

export interface Issue {
  field: string;
  code: string;
  severity: "error" | "warning";
  message: string;
}

export interface CountryFiles {
  country: string;
  metadata: string;
  units: string;
  places?: string;
  boundaries?: string;
}

export interface DataPackage {
  files: Partial<Record<keyof CountryFiles, URL | string>>;
}

export interface SearchOptions {
  level?: number;
  within?: string;
  country?: string;
  limit?: number;
  includeInactive?: boolean;
}

export class AdugboError extends Error {}

export function init(source?: URL | string | BufferSource | WebAssembly.Module): Promise<void>;

export class Adugbo {
  constructor();
  static create(...paquets: DataPackage[]): Promise<Adugbo>;
  load(paquet: DataPackage): Promise<this>;
  loadFiles(files: CountryFiles): this;
  free(): void;
  call(fonction: string, args?: Record<string, unknown>): unknown;

  countries(): string[];
  schema(country: string): Record<string, unknown> | null;
  dataVersion(country: string): Record<string, unknown> | null;

  get(code: string): Unit | null;
  children(code: string): Unit[];
  parent(code: string): Unit | null;
  ancestors(code: string): Unit[];
  descendants(code: string, options?: { level?: number }): Unit[];
  level(country: string, level: number): Unit[];
  siblings(code: string): Unit[];
  breadcrumb(code: string): string | null;
  resolve(code: string): Unit | null;
  placesIn(code: string): Record<string, unknown>[];

  search(text: string, options?: SearchOptions): Hit[];
  autocomplete(text: string, options?: { limit?: number }): Hit[];

  locate(lat: number, lon: number): Location | null;
  contains(code: string, lat: number, lon: number): boolean | null;
  boundary(code: string): GeoJSONGeometry | null;
  bbox(code: string): { min_lon: number; min_lat: number; max_lon: number; max_lat: number } | null;
  centroid(code: string): { lat: number; lon: number } | null;
  nearest(lat: number, lon: number, level: number, options?: { n?: number }): Nearby[];
  withinRadius(lat: number, lon: number, km: number, options?: { level?: number }): Nearby[];
  distance(a: string, b: string): number | null;

  normalize(text: string, options?: { level?: number }): string | null;
  /** Clé phonétique : « Koara-Tédji » et « Kouara Tédji » donnent la même. */
  phoneticKey(text: string): string;
  match(text: string, options?: Omit<SearchOptions, "limit" | "includeInactive">): Match;
  matchHierarchy(levels: (string | null | undefined)[] | Record<number | string, string | null | undefined>, options?: { country?: string }): HierarchyMatch;
  matchBatch(texts: (string | null | undefined)[], options?: Omit<SearchOptions, "limit" | "includeInactive">): Match[];

  address(code: string): Address | null;
  requiredFields(country: string): string[];
  validate(address: Address): Issue[];
  format(address: Address, style?: "short" | "long" | "one_line" | "label"): string;

  toGeoJSON(level: number, options?: { country?: string; within?: string }): {
    type: "FeatureCollection";
    features: { type: "Feature"; properties: Pick<Unit, "code" | "name" | "level" | "kind" | "parent" | "population">; geometry: GeoJSONGeometry }[];
  };
}

export type GeoJSONGeometry =
  | { type: "Polygon"; coordinates: number[][][] }
  | { type: "MultiPolygon"; coordinates: number[][][][] };
