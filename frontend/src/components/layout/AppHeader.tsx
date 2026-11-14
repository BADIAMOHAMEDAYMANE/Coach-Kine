"use client";

import Link from "next/link";
import { ROLE_HOME } from "@/lib/auth";
import { ROLE_LABEL } from "@/lib/labels";
import { useAuth } from "../auth/AuthProvider";

/** En-tête commun : nom de l'application, utilisateur connecté et bouton de déconnexion. */
export function AppHeader() {
  const { session, logout } = useAuth();
  const user = session?.user;

  return (
    <header className="bg-brand-dark text-white">
      <div className="mx-auto flex min-h-14 max-w-4xl items-center justify-between gap-3 px-4 sm:px-6">
        <Link
          href={user ? ROLE_HOME[user.role] : "/login"}
          className="flex min-h-11 items-center font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
        >
          Coach kiné à domicile
        </Link>
        {user && (
          <div className="flex min-w-0 items-center gap-3">
            <span className="hidden min-w-0 truncate text-sm text-brand-mint sm:block">
              {user.full_name} · {ROLE_LABEL[user.role]}
            </span>
            <button
              type="button"
              onClick={logout}
              className="min-h-11 shrink-0 rounded-md border border-white/60 px-3 text-sm font-medium hover:bg-white/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Se déconnecter
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
