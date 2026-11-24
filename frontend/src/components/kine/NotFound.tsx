import Link from "next/link";

/** Page « introuvable » de l'espace kiné (patient ou vidéo hors de sa liste), avec retour à la liste. */
export function NotFound({ title, text }: Readonly<{ title: string; text: string }>) {
  return (
    <section className="space-y-3 rounded-lg border border-slate-200 p-6">
      <h1 className="text-2xl font-bold text-brand-dark">{title}</h1>
      <p className="text-slate-700">{text}</p>
      <Link href="/kine" className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4">
        ← Mes patients
      </Link>
    </section>
  );
}
