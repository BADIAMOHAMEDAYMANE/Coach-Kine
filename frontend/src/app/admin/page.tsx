"use client";

import { ErrorMessage } from "@/components/ui/ErrorMessage";
import { LoadingState } from "@/components/ui/LoadingState";
import { api, ApiRequestError } from "@/lib/api";
import { loadErrorMessage, POLL_INTERVAL_MS } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";

const loadUsage = () => api.getUsage();
const never = () => false;

/** GET /admin/usage pas encore livré par l'API (404) : message dédié plutôt qu'une erreur générique. */
function usageErrorMessage(error: unknown): string {
  if (error instanceof ApiRequestError && error.status === 404)
    return "Les statistiques d'utilisation ne sont pas encore disponibles sur ce serveur.";
  return loadErrorMessage(error);
}

// Espace admin (M5) : statistiques agrégées uniquement, jamais de vidéo ni de résultat. Graphiques : Sprint 2.
export default function AdminPage() {
  const { data: stats, error, reload } = usePolledData(loadUsage, never, POLL_INTERVAL_MS, usageErrorMessage);

  if (!stats) {
    return (
      <section className="space-y-6">
        <h1 className="text-2xl font-bold text-brand-dark">Administration</h1>
        {error ? <ErrorMessage message={error} onRetry={reload} /> : <LoadingState />}
      </section>
    );
  }
  const tiles = [
    ["Utilisateurs actifs", stats.active_users],
    ["Vidéos envoyées", stats.videos_uploaded],
    ["Minutes analysées", stats.minutes_analyzed],
  ] as const;
  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-bold text-brand-dark">
        Utilisation du {stats.period_start} au {stats.period_end}
      </h1>
      <div className="grid gap-4 sm:grid-cols-3">
        {tiles.map(([label, value]) => (
          <div key={label} className="rounded bg-brand-mint p-4">
            <div className="text-3xl font-bold text-brand-dark">{value}</div>
            <div className="text-sm text-slate-600">{label}</div>
          </div>
        ))}
      </div>
    </section>
  );
}
