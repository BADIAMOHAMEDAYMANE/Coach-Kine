"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import type { Role } from "@/types/contracts";
import { readSession, type Session } from "./session";

/** Renvoie la session si l'utilisateur a le bon rôle, sinon redirige vers la connexion. */
export function useSession(role: Role): Session | null {
  const router = useRouter();
  const [session, setSession] = useState<Session | null>(null);

  useEffect(() => {
    const current = readSession();
    if (!current || current.role !== role) router.replace("/");
    else setSession(current);
  }, [role, router]);

  return session;
}
