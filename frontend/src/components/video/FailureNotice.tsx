import Link from "next/link";
import { FAILURE_MESSAGE, FAILURE_SHORT } from "@/lib/results";
import type { AnalysisFailure } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { Icon } from "../ui/Icon";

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
    <section role="alert" className="space-y-3 rounded-[1.75rem] bg-rose-wash p-6 text-ink">
      <h2 className="stretch-mid flex items-start gap-2 text-lg font-[680] text-rose-deep">
        <Icon name="alert" className="mt-1 shrink-0" />
        {kine
          ? `Analyse impossible : ${(FAILURE_SHORT[failure.code] ?? FAILURE_SHORT.INTERNAL_ERROR).toLowerCase()}`
          : title}
      </h2>
      <p>
        <span className="font-[600]">{kine ? "Conseil affiché au patient : " : "Conseil : "}</span>
        {advice}
      </p>
      <p className="text-sm text-ink-soft">Détail : {failure.detail}</p>
      {uploadHref && !kine && (
        <Link href={uploadHref} className={buttonClass("primary")}>
          <Icon name="camera" />
          Refaire une vidéo
        </Link>
      )}
    </section>
  );
}
