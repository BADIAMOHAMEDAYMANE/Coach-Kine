import type { Metadata } from "next";
import Link from "next/link";
import { buttonClass } from "@/components/ui/button";
import { Icon } from "@/components/ui/Icon";

export const metadata: Metadata = { title: "Comptes — Coach Kiné" };

// Espace admin · Comptes. La gestion des comptes (liste, activation, désactivation) attend la PR « contrat » C2
// de M4.17 (format de GET et PATCH /admin/users, sans nom de patient), puis M5.13 : rien n'est simulé ici.
export default function AccountsPage() {
  return (
    <div className="mx-auto max-w-3xl">
      <header className="mb-8">
        <h1 className="stretch text-2xl font-[760] sm:text-3xl">Comptes</h1>
      </header>
      <section className="space-y-4 rounded-[1.75rem] bg-surface p-6 ring-1 ring-line sm:p-8">
        <p className="flex items-start gap-3 font-[600]">
          <Icon name="lock" className="mt-0.5 shrink-0 text-tape-deep" />
          La gestion des comptes n&apos;est pas encore disponible.
        </p>
        <p className="text-ink-soft">
          Elle arrivera quand le contrat de l&apos;API décrira la liste des comptes et leur activation (tâches M4.17
          puis M5.13), en respectant la règle de l&apos;espace administrateur : aucun nom de patient. En attendant, les
          comptes sont créés et désactivés par l&apos;équipe technique.
        </p>
        <Link href="/admin" className={buttonClass("quiet")}>
          Retour aux statistiques
        </Link>
      </section>
    </div>
  );
}
