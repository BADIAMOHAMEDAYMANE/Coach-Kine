import Link from "next/link";
import { FAILURE_MESSAGE } from "@/lib/results";
import type { AnalysisFailure } from "@/types/contracts";

/** Analyse en échec (status = failed) : explication en français, conseil et lien pour refaire la vidéo. */
export function FailureNotice({ failure, uploadHref }: Readonly<{ failure: AnalysisFailure; uploadHref?: string }>) {
  const { title, advice } = FAILURE_MESSAGE[failure.code] ?? FAILURE_MESSAGE.INTERNAL_ERROR;
  return (
    <section role="alert" className="space-y-3 rounded-lg border border-orange-300 bg-orange-50 p-4">
      <h2 className="font-semibold text-warn-dark">
        <span aria-hidden="true">! </span>
        {title}
      </h2>
      <p>
        <span className="font-medium">Conseil : </span>
        {advice}
      </p>
      <p className="text-sm text-slate-600">Détail : {failure.detail}</p>
      {uploadHref && (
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
