import type { Metadata } from "next";
import Link from "next/link";
import { UploadForm } from "@/components/upload/UploadForm";
import { PROGRAM_EXERCISES } from "@/lib/program";
import type { Exercise } from "@/types/contracts";

export const metadata: Metadata = { title: "Envoyer une vidéo — Coach kiné" };

const isExercise = (value: unknown): value is Exercise => PROGRAM_EXERCISES.includes(value as Exercise);

// Espace patient : envoi d'une vidéo d'exercice (M5.6). La garde du rôle est dans app/patient/layout.tsx.
// `?exercise=squat` (lien « Filmer cet exercice » de « Mon programme ») présélectionne l'exercice ; valeur inconnue ignorée.
export default async function UploadPage({
  searchParams,
}: Readonly<{ searchParams: Promise<Record<string, string | string[] | undefined>> }>) {
  const { exercise } = await searchParams;
  return (
    <section className="mx-auto max-w-xl space-y-6">
      <Link href="/patient" className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4">
        ← Mes vidéos
      </Link>
      <h1 className="text-2xl font-bold text-brand-dark">Envoyer une vidéo</h1>
      <UploadForm initialExercise={isExercise(exercise) ? exercise : null} />
    </section>
  );
}
