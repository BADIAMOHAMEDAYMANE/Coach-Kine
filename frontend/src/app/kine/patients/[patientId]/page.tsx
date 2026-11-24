import type { Metadata } from "next";
import Link from "next/link";
import { PatientVideosPanel } from "@/components/kine/PatientVideosPanel";

export const metadata: Metadata = { title: "Patient — Coach kiné" };

// Espace kiné (M5.9) : fiche d'un patient et ses vidéos. Next.js 16 : `params` est une promesse.
export default async function KinePatientPage({ params }: Readonly<{ params: Promise<{ patientId: string }> }>) {
  const { patientId } = await params;
  return (
    <div className="space-y-4">
      <Link href="/kine" className="inline-flex min-h-11 items-center text-brand-dark underline underline-offset-4 md:hidden">
        ← Mes patients
      </Link>
      <PatientVideosPanel key={patientId} patientId={patientId} mode="page" />
    </div>
  );
}
