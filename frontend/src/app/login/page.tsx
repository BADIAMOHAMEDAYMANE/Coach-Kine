"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";
import { api, ApiRequestError } from "@/lib/api";
import { MOCK } from "@/lib/config";
import { saveSession } from "@/lib/session";

// Connexion minimale (M5.3) ; validation, messages et session complète : M5.5.
export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const token = await api.login({ email: String(form.get("email")), password: String(form.get("password")) });
      saveSession({ token: token.access_token, role: token.role });
      router.push(`/${token.role}`);
    } catch (e) {
      setError(e instanceof ApiRequestError ? e.message : "Connexion impossible");
    }
  }

  return (
    <section className="mx-auto max-w-sm">
      <h1 className="mb-6 text-2xl font-bold text-brand-dark">Connexion</h1>
      <form onSubmit={onSubmit} className="space-y-4">
        <input name="email" type="email" required placeholder="E-mail" className="w-full rounded border px-3 py-2" />
        <input name="password" type="password" required placeholder="Mot de passe" className="w-full rounded border px-3 py-2" />
        {error && <p className="text-sm text-warn">{error}</p>}
        <button type="submit" className="w-full rounded bg-brand px-3 py-2 font-semibold text-white">
          Se connecter
        </button>
      </form>
      {MOCK && (
        <p className="mt-6 text-sm text-slate-500">
          Mode démo : comptes de contracts/examples/seed.json (ex. patient1@demo.local / demo-patient-2026).
        </p>
      )}
    </section>
  );
}
