/** Bloc gris animé qui réserve la place d'un contenu en cours de chargement (sans animation si mouvement réduit). */
export function Skeleton({ className = "" }: Readonly<{ className?: string }>) {
  return (
    <span
      aria-hidden="true"
      className={`block animate-pulse rounded-xl bg-line-soft motion-reduce:animate-none ${className}`}
    />
  );
}

/** Liste de `rows` lignes squelettes, annoncée comme chargement aux lecteurs d'écran. */
export function SkeletonList({ rows = 3, label }: Readonly<{ rows?: number; label: string }>) {
  return (
    <output className="block space-y-3">
      <span className="sr-only">{label}</span>
      {Array.from({ length: rows }, (_, i) => (
        <Skeleton key={i} className="h-14 w-full" />
      ))}
    </output>
  );
}
