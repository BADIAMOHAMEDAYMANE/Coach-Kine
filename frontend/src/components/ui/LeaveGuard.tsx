"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";

/** Lien interne vers une autre page, cliqué sans touche de modification (sinon : nouvel onglet, rien à bloquer). */
function internalTarget(event: MouseEvent): string | null {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
    return null;
  const link = event.target instanceof Element ? event.target.closest("a[href]") : null;
  if (!(link instanceof HTMLAnchorElement) || link.target === "_blank" || link.hasAttribute("download")) return null;
  const url = new URL(link.href, globalThis.location.href);
  if (url.origin !== globalThis.location.origin) return null; // autre site : géré par beforeunload
  if (url.pathname === globalThis.location.pathname && url.search === globalThis.location.search) return null;
  return `${url.pathname}${url.search}${url.hash}`;
}

/**
 * Avertit avant de quitter la page tant que `when` est vrai (modifications non enregistrées) :
 * - fermeture, rechargement ou autre site : alerte du navigateur (beforeunload) ;
 * - lien interne (Next.js) : boîte de dialogue « Rester » / « Quitter sans enregistrer ».
 * Limites : le bouton Précédent du navigateur et la déconnexion ne sont pas interceptés.
 */
export function LeaveGuard({ when, message }: Readonly<{ when: boolean; message: string }>) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [target, setTarget] = useState<string | null>(null);

  useEffect(() => {
    if (!when) return;
    const onBeforeUnload = (event: BeforeUnloadEvent) => event.preventDefault();
    // Phase de capture sur window : avant le gestionnaire de clic de <Link>, qui ne navigue pas si l'événement
    // est annulé.
    const onClick = (event: MouseEvent) => {
      const href = internalTarget(event);
      if (!href) return;
      event.preventDefault();
      event.stopPropagation();
      setTarget(href);
    };
    globalThis.addEventListener("beforeunload", onBeforeUnload);
    globalThis.addEventListener("click", onClick, true);
    return () => {
      globalThis.removeEventListener("beforeunload", onBeforeUnload);
      globalThis.removeEventListener("click", onClick, true);
    };
  }, [when]);

  useEffect(() => {
    if (target && !dialog.current?.open) dialog.current?.showModal();
  }, [target]);

  const leave = () => {
    const href = target;
    dialog.current?.close();
    if (href) router.push(href);
  };

  return (
    <dialog
      ref={dialog}
      aria-labelledby={titleId}
      onClose={() => setTarget(null)}
      className="m-auto w-[calc(100%-2rem)] max-w-md rounded-[1.5rem] bg-surface p-6 text-ink shadow-xl backdrop:bg-night/60"
    >
      <h2 id={titleId} className="stretch-mid text-lg font-[700]">
        Modifications non enregistrées
      </h2>
      <p className="mt-2 text-ink-soft">{message}</p>
      <div className="mt-5 flex flex-col gap-3 sm:flex-row-reverse">
        {/* Premier bouton : reçoit le focus à l'ouverture (showModal), « Rester » est le choix sans risque. */}
        <button
          type="button"
          onClick={() => dialog.current?.close()}
          className="min-h-12 rounded-xl bg-ink px-4 font-[600] text-white hover:bg-tape-deep"
        >
          Rester sur la page
        </button>
        <button
          type="button"
          onClick={leave}
          className="min-h-12 rounded-xl bg-surface px-4 font-[600] text-rose-deep ring-1 ring-rose/40 hover:bg-rose-wash"
        >
          Quitter sans enregistrer
        </button>
      </div>
    </dialog>
  );
}
