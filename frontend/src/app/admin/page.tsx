"use client";

import { useEffect, useState } from "react";
import { LoadingState } from "@/components/ui/LoadingState";
import { api } from "@/lib/api";
import type { UsageStats } from "@/types/contracts";

// Espace admin (M5) : statistiques agrégées uniquement, jamais de vidéo ni de résultat. Graphiques : Sprint 2.
export default function AdminPage() {
  const [stats, setStats] = useState<UsageStats | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getUsage()
      .then(setStats)
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Impossible de charger les statistiques"));
  }, []);

  if (error) {
    return (
      <section className="space-y-6">
        <h1 className="text-2xl font-bold text-brand-dark">Administration</h1>
        <p role="alert" className="text-sm text-warn-dark">
          {error}
        </p>
      </section>
    );
  }
  if (!stats) return <LoadingState />;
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
