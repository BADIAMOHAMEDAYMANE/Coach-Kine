import Link from "next/link";
import { FAILURE_MESSAGE, FAILURE_SHORT } from "@/lib/results";
import type { AnalysisFailure } from "@/types/contracts";

/**
 * Analyse en échec (status = failed) : explication en français selon le code (C4), conseil et, pour le patient,
 * lien pour refaire la vidéo. Côté kiné, la raison est courte et le conseil est celui affiché au patient.
 */
export function FailureNotice({
  failure,
  uploadHref,
  audience = "patient",
}: Readonly<{ failure: AnalysisFailure; uploadHref?: string; audience?: "patient" | "kine" }>) {
  const { title, advice } = FAILURE_MESSAGE[failure.code] ?? FAILURE_MESSAGE.INTERNAL_ERROR;
  const kine = audience === "kine";
  return (
    <section role="alert" className="space-y-3 rounded-lg border border-orange-300 bg-orange-50 p-4">
      <h2 className="font-semibold text-warn-dark">
        <span aria-hidden="true">! </span>
        {kine ? `Analyse impossible : ${(FAILURE_SHORT[failure.code] ?? FAILURE_SHORT.INTERNAL_ERROR).toLowerCase()}` : title}
      </h2>
      <p>
        <span className="font-medium">{kine ? "Conseil affiché au patient : " : "Conseil : "}</span>
        {advice}
      </p>
      <p className="text-sm text-slate-600">Détail : {failure.detail}</p>
      {uploadHref && !kine && (
        <Link
          href={uploadHref}
          className="inline-flex min-h-11 items-center rounded-lg bg-brand px-4 font-semibold text-white hover:bg-brand-dark"
        >
          Refaire une vidéo
        </Link>
      )}
    </section>
  );
}
