import type { Metadata } from "next";
import Link from "next/link";
import { UploadForm } from "@/components/upload/UploadForm";

export const metadata: Metadata = { title: "Envoyer une vidéo — Coach kiné" };

// Espace patient : envoi d'une vidéo d'exercice (M5.6). La garde du rôle est dans app/patient/layout.tsx.
export default function UploadPage() {
  return (
    <section className="mx-auto max-w-xl space-y-6">
      <Link href="/patient" className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4">
        ← Mes vidéos
      </Link>
      <h1 className="text-2xl font-bold text-brand-dark">Envoyer une vidéo</h1>
      <UploadForm />
    </section>
  );
}
