// Navigation de chaque espace (routes existantes ; la garde de rôle est dans les layouts).
import type { Role } from "@/types/contracts";

export type NavIcon = "sessions" | "program" | "upload" | "patients" | "stats" | "accounts";

export interface NavItem {
  href: string;
  label: string;
  icon: NavIcon;
}

export const NAV: Readonly<Record<Role, readonly NavItem[]>> = {
  patient: [
    { href: "/patient", label: "Mes séances", icon: "sessions" },
    { href: "/patient/programme", label: "Mon programme", icon: "program" },
    { href: "/patient/upload", label: "Nouvelle vidéo", icon: "upload" },
  ],
  kine: [{ href: "/kine", label: "Mes patients", icon: "patients" }],
  admin: [
    { href: "/admin", label: "Statistiques", icon: "stats" },
    { href: "/admin/comptes", label: "Comptes", icon: "accounts" },
  ],
};

/** Entrée active : l'entrée racine (/patient) ne l'est que si aucune entrée plus précise ne correspond. */
export function isActive(pathname: string, href: string, items: readonly NavItem[]): boolean {
  if (pathname === href) return true;
  const deeper = items.some((i) => i.href !== href && i.href.startsWith(href) && pathname.startsWith(i.href));
  return !deeper && pathname.startsWith(`${href}/`);
}
