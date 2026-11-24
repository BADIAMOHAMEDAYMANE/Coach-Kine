/** Message d'erreur annoncé aux lecteurs d'écran, avec un bouton « Réessayer » facultatif. */
export function ErrorMessage({ message, onRetry }: Readonly<{ message: string; onRetry?: () => void }>) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
      <span>{message}</span>
      {onRetry && (
        <button type="button" onClick={onRetry} className="min-h-11 rounded-md border border-warn px-3 font-medium">
          Réessayer
        </button>
      )}
    </div>
  );
}
