"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, Suspense, useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { buttonClass } from "@/components/ui/button";
import { Icon } from "@/components/ui/Icon";
import { Wordmark } from "@/components/ui/Wordmark";
import { PoseFigure } from "@/components/video/PoseFigure";
import { type CredentialErrors, loginErrorMessage, ROLE_HOME, validateCredentials } from "@/lib/auth";
import type { Role } from "@/types/contracts";

interface DemoAccount {
  email: string;
  password: string;
  full_name: string;
  role: Role;
}

const inputClass =
  "mt-1.5 block h-12 w-full rounded-xl bg-surface px-4 text-base ring-1 ring-line outline-none " +
  "focus-visible:ring-2 focus-visible:ring-tape aria-[invalid=true]:ring-2 aria-[invalid=true]:ring-rose-deep";

/** Descente de squat décomposée (angle du genou), à la manière des chronophotographies de Marey. */
const TRAIL = [168, 152, 136, 120, 106, 94, 86];

const DEMO_ROLE: Record<Role, string> = { patient: "Patient", kine: "Kiné", admin: "Admin" };

function LoginForm() {
  const router = useRouter();
  const expired = useSearchParams().get("expired") === "1";
  const { session, login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<CredentialErrors>({});
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [accounts, setAccounts] = useState<DemoAccount[]>([]);

  // Déjà connecté : directement vers son espace.
  useEffect(() => {
    if (session) router.replace(ROLE_HOME[session.user.role]);
  }, [session, router]);

  // Comptes de démo (seed.json), affichés uniquement en mode mock ; absents du build réel.
  useEffect(() => {
    if (process.env.NEXT_PUBLIC_MOCK !== "1") return;
    import("@/lib/mock/api-mock").then((m) => setAccounts(m.demoAccounts())).catch(() => setAccounts([])); // liste facultative : la connexion reste possible sans elle
  }, []);

  async function connect(emailValue: string, passwordValue: string) {
    setPending(true);
    setError(null);
    try {
      const user = await login(emailValue, passwordValue);
      router.replace(ROLE_HOME[user.role]);
    } catch (e) {
      setError(loginErrorMessage(e));
      setPending(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors = validateCredentials(email, password);
    setFieldErrors(errors);
    setError(null);
    if (errors.email || errors.password) return;
    connect(email, password).catch(() => undefined);
  }

  /** Mode démo : connexion en un clic avec un compte de seed.json (C7). */
  function demo(account: DemoAccount) {
    setEmail(account.email);
    setPassword(account.password);
    setFieldErrors({});
    connect(account.email, account.password).catch(() => undefined);
  }

  return (
    <div className="grid min-h-dvh lg:grid-cols-[1.15fr_1fr]">
      <section className="relative flex flex-col overflow-hidden bg-night px-6 pt-6 pb-8 text-white sm:px-12 lg:pt-10 lg:pb-12">
        <Wordmark tone="dark" />
        <div className="my-8 flex flex-1 items-center justify-center lg:my-10" aria-hidden="true">
          <div className="flex items-end">
            {TRAIL.map((angle, i) => (
              <div
                key={angle}
                className="trail -ml-12 first:ml-0 sm:-ml-20"
                style={{ animationDelay: `${120 + i * 110}ms`, opacity: 0.3 + (i / (TRAIL.length - 1)) * 0.7 }}
              >
                <PoseFigure exercise="squat" angle={angle} tone="night" className="h-32 w-20 sm:h-52 sm:w-36" />
              </div>
            ))}
          </div>
        </div>
        <div className="max-w-xl">
          <p className="stretch text-2xl font-[760] sm:text-3xl">
            Vos exercices de rééducation, revus répétition par répétition.
          </p>
          <p className="mt-4 max-w-[52ch] text-base text-white/80">
            Filmez votre séance chez vous. Chaque mouvement est analysé, votre kiné voit ce qui progresse et vous dit
            quoi corriger.
          </p>
        </div>
      </section>

      <main id="contenu" tabIndex={-1} className="flex items-center justify-center px-6 py-12 sm:px-12">
        <div className="w-full max-w-sm">
          <h1 className="stretch-mid text-xl font-[700]">Connexion</h1>
          <p className="mt-2 text-sm text-ink-soft">Avec l&apos;adresse fournie par votre cabinet.</p>
          {expired && !error && (
            <output className="mt-6 block rounded-2xl bg-tape-wash p-4 text-sm text-ink">
              Votre session a expiré. Reconnectez-vous.
            </output>
          )}
          <form onSubmit={onSubmit} noValidate className="mt-8 space-y-5">
            <div>
              <label htmlFor="email" className="text-sm font-[560]">
                Adresse e-mail
              </label>
              <input
                id="email"
                name="email"
                type="email"
                inputMode="email"
                autoComplete="email"
                autoCapitalize="none"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                aria-invalid={Boolean(fieldErrors.email)}
                aria-describedby={fieldErrors.email ? "email-error" : undefined}
                className={inputClass}
              />
              {fieldErrors.email && (
                <p id="email-error" className="mt-1.5 text-sm text-rose-deep">
                  {fieldErrors.email}
                </p>
              )}
            </div>
            <div>
              <label htmlFor="password" className="text-sm font-[560]">
                Mot de passe
              </label>
              <input
                id="password"
                name="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={fieldErrors.password ? "password-error" : undefined}
                className={inputClass}
              />
              {fieldErrors.password && (
                <p id="password-error" className="mt-1.5 text-sm text-rose-deep">
                  {fieldErrors.password}
                </p>
              )}
            </div>
            {error && (
              <p role="alert" className="flex items-start gap-2 text-sm text-rose-deep">
                <Icon name="alert" width={16} height={16} className="mt-0.5 shrink-0" />
                {error}
              </p>
            )}
            <button type="submit" disabled={pending} className={buttonClass("primary", "h-12 w-full")}>
              {pending ? "Connexion…" : "Se connecter"}
            </button>
          </form>

          {accounts.length > 0 && (
            <div className="mt-10 border-t border-line pt-6">
              <h2 className="text-sm text-ink-soft">Mode démo : entrer avec un compte de test (seed.json).</h2>
              <ul className="mt-3 grid grid-cols-2 gap-2">
                {accounts.map((account) => (
                  <li key={account.email}>
                    <button
                      type="button"
                      disabled={pending}
                      onClick={() => demo(account)}
                      className="min-h-14 w-full rounded-xl bg-surface px-3 py-2.5 text-left ring-1 ring-line hover:ring-ink-faint disabled:opacity-60"
                    >
                      <span className="block text-sm font-[620]">{DEMO_ROLE[account.role]}</span>
                      <span className="block truncate text-xs text-ink-soft">{account.full_name}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

// useSearchParams exige une frontière Suspense pour que la page reste pré-rendue (Next.js).
export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
