import type { Metadata } from "next";
import { VideoDetailView } from "@/components/video/VideoDetailView";

export const metadata: Metadata = { title: "Résultat de l'analyse — Coach kiné" };

// Next.js 16 : `params` est une promesse. La garde du rôle est dans app/patient/layout.tsx.
export default async function PatientVideoPage({ params }: Readonly<{ params: Promise<{ id: string }> }>) {
  const { id } = await params;
  return <VideoDetailView id={id} backHref="/patient" uploadHref="/patient/upload" />;
}
