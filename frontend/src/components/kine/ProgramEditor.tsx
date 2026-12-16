"use client";

import { type FormEvent, useCallback, useEffect, useId, useRef, useState } from "react";
import { api, type PatientProgram } from "@/lib/api";
import { PROGRAM_LIMITS, type ProgramNumberField } from "@/lib/contract-limits";
import { formatDateTime } from "@/lib/format";
import { EXERCISE_LABEL } from "@/lib/labels";
import {
  draftKey,
  draftToItems,
  emptyRow,
  fieldError,
  missingExercises,
  programErrorMessage,
  type ProgramDraftRow,
  stepValue,
  toDraft,
} from "@/lib/program";
import { usePolledData } from "@/lib/usePolledData";
import type { Program } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { ErrorMessage } from "../ui/ErrorMessage";
import { Icon } from "../ui/Icon";
import { LeaveGuard } from "../ui/LeaveGuard";
import { SkeletonList } from "../ui/Skeleton";

const never = () => false;

const FIELDS: readonly { field: ProgramNumberField; label: string; suffix?: string }[] = [
  { field: "sets", label: "Séries" },
  { field: "reps", label: "Répétitions" },
  { field: "frequency_per_week", label: "Fréquence", suffix: "par sem." },
];

const hint = (field: ProgramNumberField) => `De ${PROGRAM_LIMITS[field].min} à ${PROGRAM_LIMITS[field].max}`;

/** Champ numérique avec boutons − et + (bornes du contrat C2) ; la saisie au clavier reste possible et validée. */
function NumberField({
  id,
  label,
  suffix,
  value,
  error,
  help,
  min,
  max,
  onChange,
  onBlur,
}: Readonly<{
  id: string;
  label: string;
  suffix?: string;
  value: string;
  error: string | null;
  help: string;
  min: number;
  max: number;
  onChange: (value: string) => void;
  onBlur: () => void;
}>) {
  const parsed = /^\d+$/.test(value.trim()) ? Number(value.trim()) : null;
  const stepButton = "grid size-11 shrink-0 place-items-center rounded-xl hover:bg-paper disabled:opacity-40";
  return (
    <div>
      <label htmlFor={id} className="block text-sm text-ink-soft">
        {label}
        {suffix && <span className="sr-only"> ({suffix})</span>}
      </label>
      <div
        className={`mt-2 flex items-center gap-1 rounded-2xl bg-surface p-1 ring-1 ${error ? "ring-2 ring-rose-deep" : "ring-line"}`}
      >
        <button
          type="button"
          className={stepButton}
          onClick={() => onChange(stepValue(value, -1, min, max))}
          disabled={parsed !== null && parsed <= min}
          aria-label={`Diminuer : ${label}`}
        >
          <Icon name="minus" />
        </button>
        <input
          id={id}
          type="text"
          inputMode="numeric"
          pattern="[0-9]*"
          autoComplete="off"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onBlur={onBlur}
          aria-invalid={error ? true : undefined}
          aria-describedby={`${id}-message`}
          className="tnum min-h-11 w-full min-w-0 bg-transparent text-center text-base font-[650] outline-none"
        />
        {suffix && <span className="shrink-0 text-sm text-ink-soft">{suffix}</span>}
        <button
          type="button"
          className={stepButton}
          onClick={() => onChange(stepValue(value, 1, min, max))}
          disabled={parsed !== null && parsed >= max}
          aria-label={`Augmenter : ${label}`}
        >
          <Icon name="plus" />
        </button>
      </div>
      <p
        id={`${id}-message`}
        aria-live="polite"
        className={error ? "mt-1 text-sm font-[600] text-rose-deep" : "mt-1 text-xs text-ink-soft"}
      >
        {error ?? help}
      </p>
    </div>
  );
}

/**
 * Formulaire du programme : une ligne au plus par exercice (squat, abduction du bras), bornes du contrat C2,
 * enregistrement par PUT de la liste complète (le programme précédent est remplacé). Saisie conservée en cas d'échec.
 */
function ProgramForm({ patientId, initial }: Readonly<{ patientId: string; initial: PatientProgram }>) {
  const ids = useId();
  const form = useRef<HTMLFormElement>(null);
  const initialProgram = initial.kind === "program" ? initial.program : null;
  const [program, setProgram] = useState<Program | null>(initialProgram);
  const [unknown, setUnknown] = useState(initial.kind === "unknown");
  const [baseline, setBaseline] = useState<ProgramDraftRow[]>(() => toDraft(initialProgram?.items ?? []));
  const [rows, setRows] = useState<ProgramDraftRow[]>(baseline);
  const [touched, setTouched] = useState<ReadonlySet<string>>(new Set());
  const [submitted, setSubmitted] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [focusTarget, setFocusTarget] = useState<{ selector: string } | null>(null);

  const dirty = draftKey(rows) !== draftKey(baseline);
  const invalid = submitted && draftToItems(rows) === null;
  const fieldId = (row: ProgramDraftRow, field: string) => `${ids}-${row.exercise}-${field}`;

  // Focus après rendu : premier champ d'une ligne ajoutée, ou premier champ en erreur.
  useEffect(() => {
    if (focusTarget) form.current?.querySelector<HTMLElement>(focusTarget.selector)?.focus();
  }, [focusTarget]);

  const update = (index: number, patch: Partial<ProgramDraftRow>) => {
    setRows((list) => list.map((row, i) => (i === index ? { ...row, ...patch } : row)));
    setSaved(false);
  };
  const touch = (key: string) => setTouched((set) => new Set(set).add(key));

  const add = (row: ProgramDraftRow) => {
    setRows((list) => [...list, row]);
    setSaved(false);
    setFocusTarget({ selector: `#${CSS.escape(fieldId(row, "sets"))}` });
  };
  const remove = (index: number) => {
    setRows((list) => list.filter((_, i) => i !== index));
    setSaved(false);
  };
  const reset = () => {
    setRows(baseline);
    setTouched(new Set());
    setSubmitted(false);
    setError(null);
  };

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    setSubmitted(true);
    setSaved(false);
    const items = draftToItems(rows);
    if (!items) {
      setFocusTarget({ selector: '[aria-invalid="true"]' });
      return;
    }
    setSending(true);
    setError(null);
    api
      .updatePatientProgram(patientId, items)
      .then(
        (result) => {
          const next = toDraft(result.items);
          setProgram(result);
          setUnknown(false);
          setBaseline(next);
          setRows(next);
          setTouched(new Set());
          setSubmitted(false);
          setSaved(true);
        },
        (e: unknown) => setError(programErrorMessage(e)),
      )
      .finally(() => setSending(false));
  };

  return (
    <form ref={form} onSubmit={onSubmit} noValidate className="space-y-4">
      <LeaveGuard
        when={dirty}
        message="Le programme du patient a été modifié mais pas enregistré. Si vous quittez la page, ces modifications seront perdues."
      />

      {program && (
        <p className="text-sm text-ink-soft">
          Mis à jour le <time dateTime={program.updated_at}>{formatDateTime(program.updated_at)}</time>
        </p>
      )}
      {unknown && (
        <p className="rounded-2xl bg-rose-wash p-4 text-sm text-rose-deep">
          Le programme actuel du patient ne peut pas être affiché ; l&apos;enregistrement remplacera son programme.
        </p>
      )}
      {!unknown && !program && <p className="text-sm text-ink-soft">Ce patient n&apos;a pas encore de programme.</p>}

      {rows.map((row, index) => (
        <fieldset key={`${row.exercise}-${index}`} className="rounded-2xl bg-surface/60 p-4 ring-1 ring-line sm:p-5">
          <legend className="stretch-mid px-1 font-[680]">{EXERCISE_LABEL[row.exercise]}</legend>
          <div className="grid gap-4 sm:grid-cols-3">
            {FIELDS.map(({ field, label, suffix }) => {
              const id = fieldId(row, field);
              const error = submitted || touched.has(id) ? fieldError(field, row[field]) : null;
              return (
                <NumberField
                  key={field}
                  id={id}
                  label={label}
                  suffix={suffix}
                  value={row[field]}
                  error={error}
                  help={hint(field)}
                  min={PROGRAM_LIMITS[field].min}
                  max={PROGRAM_LIMITS[field].max}
                  onChange={(value) => update(index, { [field]: value })}
                  onBlur={() => touch(id)}
                />
              );
            })}
          </div>
          <div className="mt-3">
            <label htmlFor={fieldId(row, "instructions")} className="block text-sm text-ink-soft">
              Consignes <span>(facultatif)</span>
            </label>
            <textarea
              id={fieldId(row, "instructions")}
              value={row.instructions}
              onChange={(e) => update(index, { instructions: e.target.value })}
              rows={2}
              placeholder="Ex. : Dos droit, talons au sol."
              className="mt-2 block w-full rounded-2xl bg-surface p-4 text-base ring-1 ring-line outline-none focus:ring-2 focus:ring-tape"
            />
          </div>
          <button
            type="button"
            onClick={() => remove(index)}
            className="mt-2 min-h-11 text-sm font-[600] text-rose-deep underline underline-offset-4"
          >
            Retirer cet exercice<span className="sr-only"> : {EXERCISE_LABEL[row.exercise]}</span>
          </button>
        </fieldset>
      ))}

      {rows.length === 0 && (
        <p className="rounded-2xl border border-dashed border-line p-4 text-sm text-ink-soft">
          Aucun exercice. {baseline.length > 0 && "En enregistrant, le patient n'aura plus d'exercice prescrit."}
        </p>
      )}

      {missingExercises(rows).length > 0 && (
        <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
          {missingExercises(rows).map((exercise) => (
            <button
              key={exercise}
              type="button"
              onClick={() => add(emptyRow(exercise))}
              className="min-h-11 rounded-xl border border-dashed border-tape px-3 text-sm font-[600] text-tape-deep hover:bg-tape-wash"
            >
              + Ajouter : {EXERCISE_LABEL[exercise]}
            </button>
          ))}
        </div>
      )}

      {invalid && (
        <p role="alert" className="text-sm font-[600] text-rose-deep">
          Corrigez les champs signalés avant d&apos;enregistrer.
        </p>
      )}
      {error && (
        <p role="alert" className="rounded-2xl bg-rose-wash p-4 text-sm text-rose-deep">
          {error}
        </p>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <button
          type="submit"
          disabled={!dirty || sending}
          className={buttonClass("primary", "min-h-12 w-full sm:w-auto")}
        >
          {sending ? "Enregistrement…" : "Enregistrer le programme"}
        </button>
        {dirty && !sending && (
          <button type="button" onClick={reset} className="min-h-11 text-sm text-ink-soft underline underline-offset-4">
            Annuler les modifications
          </button>
        )}
        {saved && (
          <output className="text-sm font-[600] text-tape-deep">
            Programme enregistré : le patient le voit dans « Mon programme ».
          </output>
        )}
      </div>
    </form>
  );
}

/**
 * Carte « Programme » de la fiche patient (kiné). Le programme actuel vient de api.getPatientProgram : C2 v1.0 n'a
 * pas de route de lecture côté kiné (voir docs/obstacles-et-decisions.md, n° 22).
 */
export function ProgramEditor({ patientId }: Readonly<{ patientId: string }>) {
  const load = useCallback(() => api.getPatientProgram(patientId), [patientId]);
  const { data, error, reload } = usePolledData(load, never);
  const titleId = useId();

  return (
    <section aria-labelledby={titleId} className="border-t border-line pt-10">
      <h2 id={titleId} className="stretch-mid mb-4 text-lg font-[700]">
        Programme
      </h2>
      {error && !data && <ErrorMessage message={error} onRetry={reload} />}
      {!data && !error && <SkeletonList rows={2} label="Chargement du programme…" />}
      {data && <ProgramForm key={patientId} patientId={patientId} initial={data} />}
    </section>
  );
}
