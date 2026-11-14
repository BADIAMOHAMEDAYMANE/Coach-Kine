"use client";

import { useRouter } from "next/navigation";
import { useEffect, useSyncExternalStore } from "react";
import type { Role } from "@/types/contracts";
import { readSession, type Session, subscribeSession } from "./session";

// Côté serveur et pendant l'hydratation, la session est inconnue (undefined) : rien n'est affiché.
const unknownOnServer = (): undefined => undefined;

/** Renvoie la session si l'utilisateur a le bon rôle, sinon redirige vers la connexion. */
export function useSession(role: Role): Session | null {
  const router = useRouter();
  const session = useSyncExternalStore(subscribeSession, readSession, unknownOnServer);
  const allowed = session?.role === role;

  useEffect(() => {
    if (session !== undefined && !allowed) router.replace("/login");
  }, [session, allowed, router]);

  return allowed ? session : null;
}
