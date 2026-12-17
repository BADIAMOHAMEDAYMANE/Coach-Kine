/** Progression en bandes de kinésio (une bande par séance attendue) ; le texte alternatif porte le sens. */
export function TapeProgress({ value, max, label }: Readonly<{ value: number; max: number; label: string }>) {
  const slots = Math.max(1, Math.min(max, 14));
  return (
    <div role="img" aria-label={label} className="flex gap-1.5">
      {Array.from({ length: slots }, (_, i) => (
        <span
          key={i}
          className={`tape h-3 flex-1 ${i < value ? "bg-tape" : "bg-line"}`}
          style={{ transform: `rotate(${i % 2 ? 1.2 : -1}deg)` }}
        />
      ))}
    </div>
  );
}
