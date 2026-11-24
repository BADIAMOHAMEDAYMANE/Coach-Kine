import type { Metadata } from "next";
import { KineVideoPage } from "@/components/kine/KineVideoPage";

export const metadata: Metadata = { title: "Résultat de l'analyse — Coach kiné" };

// Espace kiné (M5.9) : résultat complet d'une vidéo d'un patient. Next.js 16 : `params` est une promesse.
export default async function Page({ params }: Readonly<{ params: Promise<{ patientId: string; videoId: string }> }>) {
  const { patientId, videoId } = await params;
  return <KineVideoPage key={videoId} patientId={patientId} videoId={videoId} />;
}
