import type { Metadata } from "next";
import { UploadForm } from "@/components/upload/UploadForm";
import { PROGRAM_EXERCISES } from "@/lib/program";
import type { Exercise } from "@/types/contracts";

export const metadata: Metadata = { title: "Nouvelle vidéo — Coach Kiné" };

const isExercise = (value: unknown): value is Exercise => PROGRAM_EXERCISES.includes(value as Exercise);

// Espace patient · Nouvelle vidéo (M5.6, refonte v0.2). La garde du rôle est dans app/patient/layout.tsx.
// `?exercise=squat` (liens « Filmer cet exercice ») présélectionne l'exercice ; valeur inconnue ignorée.
export default async function UploadPage({
  searchParams,
}: Readonly<{ searchParams: Promise<Record<string, string | string[] | undefined>> }>) {
  const { exercise } = await searchParams;
  return (
    <section className="mx-auto max-w-3xl space-y-8">
      <header>
        <h1 className="stretch text-2xl font-[760] sm:text-3xl">Nouvelle vidéo</h1>
        <p className="mt-3 max-w-[60ch] text-base text-ink-soft">
          Filmez une série de votre programme. La vidéo part directement vers le serveur d&apos;analyse ; vous suivrez
          ensuite son analyse dans « Mes séances ».
        </p>
      </header>
      <UploadForm initialExercise={isExercise(exercise) ? exercise : null} />
    </section>
  );
}
