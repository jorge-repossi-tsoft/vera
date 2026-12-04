import { useMemo } from "react";
import type { SectionKey } from "../interfaces/navigation";
import type { Snapshot } from "../interfaces/snapshot";

/** Filas de la sección activa filtradas por la búsqueda. Home, Escalabilidad y Remoto no tienen tabla. */
export function useSectionRows(
  snapshot: Snapshot | null,
  section: SectionKey,
  query: string,
) {
  return useMemo(() => {
    if (
      !snapshot ||
      section === "home" ||
      section === "scalability" ||
      section === "remote"
    )
      return [];
    if (section === "runtime") return snapshot.runtime_services ?? [];
    const rows = (snapshot[section] as Record<string, unknown>[]) ?? [];
    const needle = query.trim().toLowerCase();
    return needle
      ? rows.filter((row) => JSON.stringify(row).toLowerCase().includes(needle))
      : rows;
  }, [snapshot, section, query]);
}
