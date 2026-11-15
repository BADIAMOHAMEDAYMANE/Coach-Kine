import { MOCK } from "@/lib/config";

/** Bandeau discret affiché en mode démo (NEXT_PUBLIC_MOCK=1) : aucune donnée réelle n'est affichée. */
export function DemoBanner() {
  if (!MOCK) return null;
  return (
    <p role="note" className="bg-amber-100 px-4 py-1 text-center text-xs font-medium text-amber-900">
      Mode démo (données fictives)
    </p>
  );
}
