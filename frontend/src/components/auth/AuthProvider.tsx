"use client";

import { useRouter } from "next/navigation";
import { createContext, type ReactNode, use, useCallback, useEffect, useMemo, useSyncExternalStore } from "react";
import { api, ApiRequestError, setUnauthorizedHandler } from "@/lib/api";
import { ACCOUNT_DISABLED } from "@/lib/auth";
import { clearSession, loginPath, readSession, saveSession, type Session, subscribeSession } from "@/lib/session";
import type { UserOut } from "@/types/contracts";

interface AuthContextValue {
  /** undefined : pas encore lue (serveur, hydratation) ; null : non connecté. */
  session: Session | null | undefined;
  login(email: string, password: string): Promise<UserOut>;
  logout(): void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const unknownOnServer = (): undefined => undefined;

/** Session unique de l'application : connexion (POST /auth/login puis GET /me), déconnexion, session expirée. */
export function AuthProvider({ children }: Readonly<{ children: ReactNode }>) {
  const router = useRouter();
  const session = useSyncExternalStore(subscribeSession, readSession, unknownOnServer);

  // Réponse 401 de l'API (jeton expiré ou invalide) : on efface la session et on revient à la connexion.
  // Sans session (déconnexion pendant un appel en cours), un 401 est normal : ce n'est pas une expiration.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (!readSession()) return;
      clearSession("expired");
      router.replace(loginPath());
    });
    return () => setUnauthorizedHandler(null);
  }, [router]);

  const login = useCallback(async (email: string, password: string) => {
    const token = await api.login({ email: email.trim(), password });
    const user = await api.getMe(token.access_token);
    if (user.active === false) throw new ApiRequestError(ACCOUNT_DISABLED, "Compte désactivé", 403);
    saveSession({ token: token.access_token, user });
    return user;
  }, []);

  const logout = useCallback(() => {
    clearSession();
    router.replace("/login");
  }, [router]);

  const value = useMemo(() => ({ session, login, logout }), [session, login, logout]);
  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth(): AuthContextValue {
  const value = use(AuthContext);
  if (!value) throw new Error("useAuth doit être utilisé sous <AuthProvider>");
  return value;
}
