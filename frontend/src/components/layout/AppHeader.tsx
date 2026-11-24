"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ROLE_HOME } from "@/lib/auth";
import { initials } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/labels";
import type { Role } from "@/types/contracts";
import { useAuth } from "../auth/AuthProvider";

/** Onglet principal de chaque espace. */
const ROLE_TAB: Record<Role, string> = {
  patient: "Mes vidéos",
  kine: "Mes patients",
  admin: "Statistiques",
};

const focusRing = "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white";

/**
 * En-tête commun : nom de l'application, onglet de l'espace, rôle, nom et initiales de l'utilisateur, déconnexion.
 * Sur téléphone, seuls le nom de l'application (lien vers l'espace) et « Se déconnecter » restent visibles.
 */
export function AppHeader() {
  const { session, logout } = useAuth();
  const pathname = usePathname();
  const user = session?.user;
  const home = user ? ROLE_HOME[user.role] : "/login";

  return (
    <header className="bg-brand-dark text-white">
      <div className="mx-auto flex min-h-14 max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-6">
          <Link href={home} className={`flex min-h-11 items-center font-semibold ${focusRing}`}>
            Coach kiné à domicile
          </Link>
          {user && (
            <nav aria-label="Navigation principale" className="hidden md:block">
              <Link
                href={home}
                aria-current={pathname === home ? "page" : undefined}
                className={`flex min-h-11 items-center border-b-2 px-1 text-sm font-medium ${
                  pathname.startsWith(home) ? "border-brand-mint text-white" : "border-transparent text-brand-mint"
                } ${focusRing}`}
              >
                {ROLE_TAB[user.role]}
              </Link>
            </nav>
          )}
        </div>
        {user && (
          <div className="flex min-w-0 items-center gap-3">
            <span className="hidden rounded-full bg-white/15 px-2.5 py-0.5 text-xs font-medium sm:inline">
              {ROLE_LABEL[user.role]}
            </span>
            <span className="hidden min-w-0 items-center gap-2 lg:flex">
              <span aria-hidden="true" className="inline-flex size-8 items-center justify-center rounded-full bg-brand text-xs font-semibold">
                {initials(user.full_name)}
              </span>
              <span className="truncate text-sm text-brand-mint">{user.full_name}</span>
            </span>
            <button
              type="button"
              onClick={logout}
              className={`min-h-11 shrink-0 rounded-md border border-white/60 px-3 text-sm font-medium hover:bg-white/10 ${focusRing}`}
            >
              Se déconnecter
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
