"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { MOCK } from "@/lib/config";
import { ROLE_LABEL } from "@/lib/labels";
import { isActive, NAV } from "@/lib/navigation";
import type { Role } from "@/types/contracts";
import { useAuth } from "../auth/AuthProvider";
import { Avatar } from "../ui/Avatar";
import { Icon } from "../ui/Icon";
import { Wordmark } from "../ui/Wordmark";

/**
 * Cadre des espaces connectés : barre latérale bleu nuit sur ordinateur (logo, navigation du rôle, encart « Mode
 * démo » en mock, utilisateur et déconnexion), barre du haut et barre d'onglets en bas sur téléphone.
 */
export function AppShell({ role, children }: Readonly<{ role: Role; children: ReactNode }>) {
  const pathname = usePathname();
  const { session, logout } = useAuth();
  const items = NAV[role];
  const user = session?.user;
  const home = items[0].href;

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15rem_minmax(0,1fr)]">
      {/* Barre latérale (ordinateur) */}
      <div className="hidden bg-night lg:block">
        <aside className="sticky top-0 flex h-dvh flex-col px-4 py-6 text-white">
          <Link href={home} className="rounded-lg px-2 py-1">
            <Wordmark tone="dark" />
          </Link>
          <nav aria-label="Navigation principale" className="mt-10 flex flex-col gap-1">
            {items.map((item) => {
              const active = isActive(pathname, item.href, items);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`flex min-h-11 items-center gap-3 rounded-full px-4 text-sm font-[560] transition-colors ${
                    active ? "tape bg-tape text-white" : "text-white/75 hover:bg-white/10 hover:text-white"
                  }`}
                >
                  <Icon name={item.icon} />
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="mt-auto space-y-4">
            {MOCK && (
              <p className="rounded-xl bg-white/8 px-3 py-2 text-xs text-white/75">
                Mode démo : données fictives des contrats, aucune vidéo réelle.
              </p>
            )}
            {user && (
              <div className="flex items-center gap-3 px-1">
                <Avatar name={user.full_name} tone="night" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-[600]">{user.full_name}</p>
                  <p className="text-xs text-white/70">{ROLE_LABEL[user.role]}</p>
                </div>
                <button
                  type="button"
                  onClick={logout}
                  className="grid size-11 place-items-center rounded-full text-white/75 hover:bg-white/10 hover:text-white"
                  aria-label="Se déconnecter"
                  title="Se déconnecter"
                >
                  <Icon name="logout" />
                </button>
              </div>
            )}
          </div>
        </aside>
      </div>

      {/* Barre du haut (téléphone et tablette) */}
      <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-2 border-b border-line bg-paper/90 px-4 backdrop-blur lg:hidden">
        <Link href={home} className="rounded-lg py-1">
          <Wordmark />
        </Link>
        <div className="flex items-center gap-1">
          {MOCK && (
            <span className="rounded-full bg-tape-wash px-2 py-0.5 text-xs font-[600] text-tape-deep">Démo</span>
          )}
          {user && <Avatar name={user.full_name} size="sm" />}
          <button
            type="button"
            onClick={logout}
            className="grid size-11 place-items-center rounded-full text-ink-soft hover:bg-ink/5 hover:text-ink"
            aria-label="Se déconnecter"
          >
            <Icon name="logout" />
          </button>
        </div>
      </header>

      <main id="contenu" tabIndex={-1} className="min-w-0 px-4 pt-6 pb-28 sm:px-8 lg:px-12 lg:pt-10 lg:pb-16">
        {children}
      </main>

      {/* Barre d'onglets (téléphone et tablette), seulement s'il y a plusieurs entrées */}
      {items.length > 1 && (
        <nav
          aria-label="Navigation principale"
          className="fixed inset-x-3 bottom-3 z-20 flex rounded-2xl bg-night p-1.5 shadow-lg shadow-night/20 lg:hidden"
        >
          {items.map((item) => {
            const active = isActive(pathname, item.href, items);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`flex min-h-12 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-1 text-[0.72rem] font-[560] ${
                  active ? "tape bg-tape text-white" : "text-white/75"
                }`}
              >
                <Icon name={item.icon} />
                {item.label}
              </Link>
            );
          })}
        </nav>
      )}
    </div>
  );
}
