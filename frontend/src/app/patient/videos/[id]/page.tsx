import { redirect } from "next/navigation";

// Ancienne adresse du résultat (M5.7) : la séance s'affiche maintenant dans « Mes séances » (?seance=<id>).
// Next.js 16 : `params` est une promesse. La garde du rôle est dans app/patient/layout.tsx.
export default async function PatientVideoPage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = await params;
  redirect(`/patient?seance=${encodeURIComponent(id)}`);
}
