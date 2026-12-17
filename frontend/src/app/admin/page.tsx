"use client";

import Link from "next/link";
import { useState } from "react";
import { buttonClass } from "@/components/ui/button";
import { ErrorMessage } from "@/components/ui/ErrorMessage";
import { Icon } from "@/components/ui/Icon";
import { Skeleton } from "@/components/ui/Skeleton";
import { kineRows, kinesWithVideos, weeklyChange } from "@/lib/admin";
import { api, ApiRequestError } from "@/lib/api";
import { formatDay } from "@/lib/format";
import { loadErrorMessage, POLL_INTERVAL_MS } from "@/lib/results";
import { usePolledData } from "@/lib/usePolledData";
import type { UsageStats, WeekUsage } from "@/types/contracts";

const loadUsage = () => api.getUsage();
const never = () => false;
const minutes = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });

/** GET /admin/usage indisponible (404) : message dédié plutôt qu'une erreur générique. */
function usageErrorMessage(error: unknown): string {
  if (error instanceof ApiRequestError && error.status === 404)
    return "Les statistiques d'utilisation ne sont pas encore disponibles sur ce serveur.";
  return loadErrorMessage(error);
}

function KeyFigures({ stats }: Readonly<{ stats: UsageStats }>) {
  const change = weeklyChange(stats.by_week ?? []);
  const items = [
    { value: String(stats.active_users), label: "utilisateurs actifs" },
    {
      value: String(stats.videos_uploaded),
      label: "vidéos envoyées",
      note: change === null ? undefined : `${change >= 0 ? "+" : ""}${change} % sur la dernière semaine`,
    },
    { value: `${minutes.format(stats.minutes_analyzed)} min`, label: "de vidéo analysées" },
    { value: String(kinesWithVideos(stats.by_kine ?? [])), label: "kinés avec au moins une vidéo" },
  ];
  return (
    <dl className="grid grid-cols-2 gap-y-8 border-y border-line py-6 md:grid-cols-4 md:divide-x md:divide-line">
      {items.map((it) => (
        <div key={it.label} className="pr-3 md:px-6 md:first:pl-0">
          <dt className="text-sm text-ink-soft">{it.label}</dt>
          <dd className="stretch tnum mt-1 text-2xl font-[740]">{it.value}</dd>
          {it.note && <dd className="tnum mt-1 text-xs text-tape-deep">{it.note}</dd>}
        </div>
      ))}
    </dl>
  );
}

/**
 * Vidéos envoyées par semaine (`by_week`), la plus récente à droite. Survol et focus clavier affichent le détail ;
 * un tableau caché donne les mêmes chiffres aux lecteurs d'écran.
 */
function WeeklyChart({ weeks }: Readonly<{ weeks: readonly WeekUsage[] }>) {
  const [active, setActive] = useState<number | null>(null);
  const max = Math.max(1, ...weeks.map((w) => w.videos));
  const height = 200;
  const last = weeks.length - 1;

  return (
    <section aria-labelledby="weekly-title">
      <h2 id="weekly-title" className="stretch-mid text-lg font-[700]">
        Vidéos envoyées par semaine
      </h2>
      <p className="mt-1 text-sm text-ink-soft">
        La plus récente à droite. Survolez ou parcourez les barres au clavier.
      </p>
      <div className="mt-6">
        <div className="flex items-end gap-3 border-b border-line" style={{ height }}>
          {weeks.map((w, i) => {
            const shown = active === i;
            let bar = "bg-tape";
            if (i === last) bar = "bg-tape-deep";
            else if (shown) bar = "bg-tape-deep/80";
            return (
              <button
                key={w.week_start}
                type="button"
                onMouseEnter={() => setActive(i)}
                onMouseLeave={() => setActive(null)}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
                aria-label={`Semaine du ${formatDay(w.week_start)} : ${w.videos} vidéo${w.videos > 1 ? "s" : ""}, ${minutes.format(w.minutes_analyzed)} min analysées`}
                className="relative flex h-full flex-1 flex-col justify-end rounded-t-md"
              >
                <span
                  aria-hidden="true"
                  className={`tnum mb-1.5 text-center text-xs ${i === last || shown ? "font-[700] text-ink" : "text-ink-soft"}`}
                >
                  {w.videos}
                </span>
                <span
                  aria-hidden="true"
                  className={`mx-auto block w-full max-w-14 rounded-t-[4px] transition-colors ${bar}`}
                  style={{ height: (w.videos / max) * (height - 28) }}
                />
                {shown && (
                  <span
                    aria-hidden="true"
                    className="pointer-events-none absolute bottom-full left-1/2 z-10 mb-1 w-max -translate-x-1/2 rounded-xl bg-night px-3 py-2 text-xs text-white shadow-lg"
                  >
                    Semaine du {formatDay(w.week_start)}
                    <br />
                    <span className="tnum font-[700]">
                      {w.videos} vidéo{w.videos > 1 ? "s" : ""} · {minutes.format(w.minutes_analyzed)} min
                    </span>
                  </span>
                )}
              </button>
            );
          })}
        </div>
        <div aria-hidden="true" className="mt-2 flex gap-3">
          {weeks.map((w, i) => (
            <span
              key={w.week_start}
              className={`tnum flex-1 text-center text-xs ${i === last ? "font-[650] text-ink" : "text-ink-soft"}`}
            >
              {formatDay(w.week_start)}
            </span>
          ))}
        </div>
      </div>
      {/* Une <table> ne respecte pas la largeur de sr-only : elle est enveloppée dans un bloc masqué */}
      <div className="sr-only">
        <table>
          <caption>Vidéos envoyées et minutes analysées par semaine</caption>
          <thead>
            <tr>
              <th scope="col">Semaine du</th>
              <th scope="col">Vidéos</th>
              <th scope="col">Minutes analysées</th>
            </tr>
          </thead>
          <tbody>
            {weeks.map((w) => (
              <tr key={w.week_start}>
                <td>{formatDay(w.week_start, true)}</td>
                <td>{w.videos}</td>
                <td>{minutes.format(w.minutes_analyzed)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function KineTable({ stats }: Readonly<{ stats: UsageStats }>) {
  const rows = kineRows(stats.by_kine ?? []);
  const max = Math.max(1, ...rows.map((k) => k.videos));
  return (
    <section aria-labelledby="kines-title">
      <h2 id="kines-title" className="stretch-mid text-lg font-[700]">
        Activité par kiné
      </h2>
      <p className="mt-1 text-sm text-ink-soft">
        Sur la période. Kinés désignés par un numéro : l&apos;API ne transmet aucun nom ici.
      </p>
      {rows.length === 0 ? (
        <p className="mt-5 text-sm text-ink-soft">Aucune activité de kiné sur la période.</p>
      ) : (
        <table className="mt-5 w-full text-sm">
          <thead>
            <tr className="text-left text-xs text-ink-soft">
              <th scope="col" className="pb-2 font-[500]">
                Kiné
              </th>
              <th scope="col" className="pb-2 text-right font-[500]">
                Patients
              </th>
              <th scope="col" className="pb-2 pl-6 font-[500]">
                Vidéos
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line border-t border-line">
            {rows.map((k) => (
              <tr key={k.kine_id}>
                <th scope="row" className="py-3.5 text-left font-[600]">
                  {k.label}
                </th>
                <td className="tnum text-right">{k.patients}</td>
                <td className="pl-6">
                  <span className="flex items-center gap-2">
                    <span
                      aria-hidden="true"
                      className="h-2 rounded-full bg-tape"
                      style={{ width: `${(k.videos / max) * 5}rem` }}
                    />
                    <span className="tnum">{k.videos}</span>
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <Link href="/admin/comptes" className={buttonClass("quiet", "mt-6")}>
        Gérer les comptes
      </Link>
    </section>
  );
}

// Espace admin : statistiques agrégées uniquement (UsageStats, C2), jamais de vidéo, de résultat, de commentaire
// ni de nom de patient.
export default function AdminPage() {
  const { data: stats, error, reload } = usePolledData(loadUsage, never, POLL_INTERVAL_MS, usageErrorMessage);

  return (
    <div className="mx-auto max-w-6xl">
      <header className="mb-6">
        <h1 className="stretch text-2xl font-[760] sm:text-3xl">Statistiques d&apos;usage</h1>
        {stats && (
          <p className="mt-2 text-base text-ink-soft">
            Du {formatDay(stats.period_start)} au {formatDay(stats.period_end, true)}.
          </p>
        )}
      </header>

      <p className="mb-10 flex items-start gap-3 rounded-2xl bg-surface px-5 py-4 text-sm ring-1 ring-line">
        <Icon name="lock" className="mt-0.5 shrink-0 text-tape-deep" />
        <span>
          <strong className="font-[650]">Chiffres agrégés uniquement.</strong>{" "}
          <span className="text-ink-soft">
            Le compte administrateur n&apos;a accès à aucune vidéo, aucun résultat d&apos;analyse, aucun commentaire ni
            aucun nom de patient.
          </span>
        </span>
      </p>

      {!stats &&
        (error ? (
          <ErrorMessage message={error} onRetry={reload} />
        ) : (
          <div aria-busy="true">
            <span className="sr-only">Chargement des statistiques…</span>
            <Skeleton className="h-72 w-full" />
          </div>
        ))}

      {stats && (
        <>
          <KeyFigures stats={stats} />
          <div className="mt-12 grid gap-12 lg:grid-cols-[1.35fr_1fr]">
            <WeeklyChart weeks={stats.by_week ?? []} />
            <KineTable stats={stats} />
          </div>
        </>
      )}
    </div>
  );
}
