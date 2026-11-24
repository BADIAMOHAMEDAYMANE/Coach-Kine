"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { type FormEvent, Suspense, useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import { type CredentialErrors, loginErrorMessage, ROLE_HOME, validateCredentials } from "@/lib/auth";
import { ROLE_LABEL } from "@/lib/labels";
import type { Role } from "@/types/contracts";

interface DemoAccount {
  email: string;
  password: string;
  full_name: string;
  role: Role;
}

const inputClass =
  "block min-h-11 w-full rounded-md border border-slate-300 px-3 py-2 text-base focus-visible:border-brand " +
  "focus-visible:outline-2 focus-visible:outline-brand aria-[invalid=true]:border-warn";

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
    import("@/lib/mock/api-mock")
      .then((m) => setAccounts(m.demoAccounts()))
      .catch(() => setAccounts([])); // liste facultative : la connexion reste possible sans elle
  }, []);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors = validateCredentials(email, password);
    setFieldErrors(errors);
    setError(null);
    if (errors.email || errors.password) return;
    setPending(true);
    try {
      const user = await login(email, password);
      router.replace(ROLE_HOME[user.role]);
    } catch (e) {
      setError(loginErrorMessage(e));
      setPending(false);
    }
  }

  function fill(account: DemoAccount) {
    setEmail(account.email);
    setPassword(account.password);
    setFieldErrors({});
    setError(null);
  }

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="mb-6 text-2xl font-bold text-brand-dark">Connexion</h1>
      {expired && !error && (
        <output className="block mb-4 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
          Votre session a expiré. Reconnectez-vous.
        </output>
      )}
      <form onSubmit={onSubmit} noValidate className="space-y-4">
        <div>
          <label htmlFor="email" className="mb-1 block font-medium">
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
            <p id="email-error" className="mt-1 text-sm text-warn-dark">
              {fieldErrors.email}
            </p>
          )}
        </div>
        <div>
          <label htmlFor="password" className="mb-1 block font-medium">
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
            <p id="password-error" className="mt-1 text-sm text-warn-dark">
              {fieldErrors.password}
            </p>
          )}
        </div>
        {error && (
          <p role="alert" className="rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={pending}
          className="min-h-12 w-full rounded-md bg-brand px-4 font-semibold text-white hover:bg-brand-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:opacity-60"
        >
          {pending ? "Connexion…" : "Se connecter"}
        </button>
      </form>

      {accounts.length > 0 && (
        <div className="mt-8 rounded-md border border-dashed border-slate-300 p-4">
          <h2 className="mb-1 font-semibold">Comptes de démonstration</h2>
          <p className="mb-3 text-sm text-slate-600">Mode démo uniquement (contracts/examples/seed.json). Touchez un compte pour remplir le formulaire.</p>
          <ul className="space-y-2">
            {accounts.map((account) => (
              <li key={account.email}>
                <button
                  type="button"
                  onClick={() => fill(account)}
                  className="flex min-h-11 w-full flex-col rounded-md bg-slate-50 px-3 py-2 text-left text-sm hover:bg-brand-mint focus-visible:outline-2 focus-visible:outline-brand"
                >
                  <span className="font-medium">
                    {ROLE_LABEL[account.role]} — {account.full_name}
                  </span>
                  <span className="break-all text-slate-600">
                    {account.email} · {account.password}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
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
