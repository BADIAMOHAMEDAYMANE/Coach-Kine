import Link from "next/link";

/** Page « introuvable » de l'espace kiné (patient ou vidéo hors de sa liste), avec retour à la liste. */
export function NotFound({ title, text }: Readonly<{ title: string; text: string }>) {
  return (
    <section className="space-y-3 rounded-[1.75rem] bg-surface p-8 ring-1 ring-line">
      <h1 className="stretch text-2xl font-[740]">{title}</h1>
      <p className="text-ink-soft">{text}</p>
      <Link
        href="/kine"
        className="inline-flex min-h-11 items-center font-[600] text-tape-deep underline underline-offset-4"
      >
        ← Mes patients
      </Link>
    </section>
  );
}
