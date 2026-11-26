"use client";

import { useRouter } from "next/navigation";
import { type ReactNode, useEffect } from "react";
import { ROLE_HOME } from "@/lib/auth";
import { loginPath } from "@/lib/session";
import type { Role } from "@/types/contracts";
import { LoadingState } from "../ui/LoadingState";
import { useAuth } from "./AuthProvider";

/**
 * Garde d'accès d'un espace (utilisée par les layouts /patient, /kine, /admin) : non connecté → /login ;
 * autre rôle → son propre espace. Côté interface seulement : le vrai contrôle est fait par l'API à chaque route.
 */
export function RoleGuard({ role, children }: Readonly<{ role: Role; children: ReactNode }>) {
  const router = useRouter();
  const { session } = useAuth();
  const actual = session?.user.role;

  useEffect(() => {
    if (session === null) router.replace(loginPath()); // /login?expired=1 si l'API a refusé le jeton
    else if (actual && actual !== role) router.replace(ROLE_HOME[actual]);
  }, [session, actual, role, router]);

  if (actual !== role) return <LoadingState label="Vérification de la session…" />;
  return children;
}
