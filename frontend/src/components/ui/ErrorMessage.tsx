/** Message d'erreur annoncé aux lecteurs d'écran, avec un bouton « Réessayer » facultatif. */
export function ErrorMessage({ message, onRetry }: Readonly<{ message: string; onRetry?: () => void }>) {
  return (
    <div
      role="alert"
      className="flex flex-wrap items-center gap-3 rounded-2xl bg-rose-wash px-5 py-4 text-sm text-rose-deep"
    >
      <span>{message}</span>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="min-h-11 rounded-xl bg-surface px-4 font-[600] ring-1 ring-rose/40 hover:bg-rose-wash"
        >
          Réessayer
        </button>
      )}
    </div>
  );
}
