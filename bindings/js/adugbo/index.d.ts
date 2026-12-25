import type { Adugbo, DataPackage } from "@atagba/adugbo-core";
export * from "@atagba/adugbo-core";
export const pays: Record<"bj", DataPackage>;
export function adugbo(...codes: "bj"[]): Promise<Adugbo>;
