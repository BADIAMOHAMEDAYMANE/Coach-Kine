import { formatDate } from "@/lib/format";
import type { ErrorMatrix as Matrix } from "@/lib/sessions";

/**
 * « Erreurs au fil des séances » : une ligne par code C5 (libellé du feedback), une colonne par vidéo terminée (de la
 * plus ancienne à la plus récente, 5 au plus). Pastille rose avec le nombre de répétitions concernées : le chiffre
 * est écrit, la couleur et la taille ne sont pas les seules informations.
 */
export function ErrorMatrix({ matrix }: Readonly<{ matrix: Matrix }>) {
  if (matrix.columns.length === 0) {
    return <p className="text-sm text-ink-soft">Aucune séance analysée pour l&apos;instant.</p>;
  }
  if (matrix.rows.length === 0) {
    return <p className="text-sm text-ink-soft">Aucune erreur repérée sur les séances analysées.</p>;
  }
  const max = Math.max(1, ...matrix.columns.flatMap((c) => Object.values(c.counts)));

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-y-1 text-sm">
        <caption className="sr-only">Nombre de répétitions concernées par erreur et par séance</caption>
        <thead>
          <tr>
            <th scope="col" className="pb-2 text-left font-[500] text-ink-soft">
              <span className="sr-only">Erreur</span>
            </th>
            {matrix.columns.map((c) => (
              <th
                key={c.id}
                scope="col"
                className="tnum w-16 pb-2 text-center text-xs font-[500] whitespace-nowrap text-ink-soft"
              >
                {formatDate(c.uploaded_at).replace(/\s\d{4}$/, "")}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.rows.map((row) => (
            <tr key={row.code}>
              <th scope="row" className="py-1.5 pr-4 text-left font-[520]">
                {row.label}
              </th>
              {matrix.columns.map((c) => {
                const n = c.counts[row.code] ?? 0;
                const size = 22 + (n / max) * 10;
                return (
                  <td key={c.id} className="text-center">
                    {n > 0 ? (
                      <span
                        className="tnum mx-auto grid place-items-center rounded-full bg-rose-deep text-[0.72rem] font-[700] text-white"
                        style={{ width: size, height: size }}
                      >
                        {n}
                        <span className="sr-only"> répétition{n > 1 ? "s" : ""}</span>
                      </span>
                    ) : (
                      <span className="mx-auto block h-0.5 w-3 rounded bg-line">
                        <span className="sr-only">aucune</span>
                      </span>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
