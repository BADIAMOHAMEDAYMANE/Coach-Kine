/** État de chargement accessible (annoncé par les lecteurs d'écran). */
export function LoadingState({ label = "Chargement…" }: Readonly<{ label?: string }>) {
  return (
    <p role="status" className="flex items-center gap-3 py-8 text-slate-600">
      <span
        aria-hidden="true"
        className="size-5 animate-spin rounded-full border-2 border-brand border-t-transparent motion-reduce:animate-none"
      />
      {label}
    </p>
  );
}
