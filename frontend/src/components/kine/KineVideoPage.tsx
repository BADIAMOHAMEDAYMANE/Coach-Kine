"use client";

import { useEffect } from "react";
import { isFinal } from "@/lib/results";
import { useAuth } from "../auth/AuthProvider";
import { Skeleton } from "../ui/Skeleton";
import { VideoDetailView } from "../video/VideoDetailView";
import { useKineData } from "./KineDataProvider";
import { NotFound } from "./NotFound";

/**
 * Résultat d'une vidéo pour le kiné : même vue que le patient (VideoDetailView), textes adressés au kiné, nom du
 * patient et retour à sa fiche, formulaire de commentaire (M5.10). Le patient doit être dans la liste du kiné et la
 * vidéo lui appartenir ; sinon, page « introuvable » (l'API refuse de toute façon : FORBIDDEN ou NOT_FOUND).
 */
export function KineVideoPage({ patientId, videoId }: Readonly<{ patientId: string; videoId: string }>) {
  const { patients, videos, markSeen } = useKineData();
  const { session } = useAuth();
  const viewer = session ? { id: session.user.id, name: session.user.full_name } : undefined;
  const patient = patients.data?.find((p) => p.id === patientId);
  const listed = videos.data?.find((v) => v.id === videoId);
  const belongs = listed?.patient_id === patientId;
  const viewed = patient && belongs && listed && isFinal(listed.status);

  // Ouvrir le résultat compte comme une consultation : la vidéo n'est plus « nouvelle ».
  useEffect(() => {
    if (viewed) markSeen(patientId, [videoId]);
  }, [viewed, patientId, videoId, markSeen]);

  if (!patients.data || !videos.data) {
    if (patients.error || videos.error) {
      // La liste n'a pas pu être chargée : on laisse la vue du résultat afficher sa propre erreur ou le résultat.
      return <VideoDetailView id={videoId} backHref="/kine" backLabel="← Mes patients" audience="kine" />;
    }
    return <Skeleton className="h-40 w-full" />;
  }
  if (!patient) return <NotFound title="Patient introuvable" text="Ce patient ne fait pas partie de vos patients." />;
  if (!belongs) return <NotFound title="Vidéo introuvable" text={`Cette vidéo n'appartient pas aux vidéos de ${patient.full_name}.`} />;

  return (
    <VideoDetailView
      id={videoId}
      backHref={`/kine/patients/${patientId}`}
      backLabel={`← ${patient.full_name}`}
      subtitle={`Patient : ${patient.full_name}`}
      audience="kine"
      canComment
      viewer={viewer}
    />
  );
}
