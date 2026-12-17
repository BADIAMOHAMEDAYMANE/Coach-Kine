/** Barre de progression accessible (0 à 1). */
export function ProgressBar({ value, label }: Readonly<{ value: number; label: string }>) {
  const percent = Math.round(Math.min(Math.max(value, 0), 1) * 100);
  return (
    <div>
      <div className="tnum mb-2 flex justify-between text-sm font-[600]">
        <span>{label}</span>
        <span aria-hidden="true">{percent} %</span>
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={percent}
        className="h-4 overflow-hidden rounded-full bg-line-soft"
      >
        <div className="tape h-full bg-tape transition-[width]" style={{ width: `${percent}%` }} />
      </div>
    </div>
  );
}
