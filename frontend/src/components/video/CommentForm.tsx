"use client";

import { type FormEvent, type KeyboardEvent, type ReactNode, useId, useState } from "react";
import { api } from "@/lib/api";
import { commentErrorMessage, commentLength, commentProblem } from "@/lib/comments";
import { COMMENT_LIMITS } from "@/lib/contract-limits";
import type { CommentOut } from "@/types/contracts";

/**
 * Formulaire du kiné : commentaire sur une vidéo (POST /videos/{id}/comments). Texte obligatoire (espaces seuls
 * refusés), 2000 caractères au plus (CommentIn) ; Ctrl/Cmd + Entrée envoie. En cas d'échec, le texte est conservé.
 * Les droits sont vérifiés par l'API : ce formulaire n'interdit rien de plus que le contrat.
 */
export function CommentForm({
  videoId,
  onCreated,
  running = false,
  afterSend,
}: Readonly<{
  videoId: string;
  /** Commentaire renvoyé par l'API, à ajouter à la liste affichée. */
  onCreated?: (comment: CommentOut) => void;
  /** Analyse pas encore terminée : simple information, l'API décide. */
  running?: boolean;
  /** Contenu ajouté au message de confirmation (ex. lien vers la vidéo). */
  afterSend?: ReactNode;
}>) {
  const ids = useId();
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  const length = commentLength(text.trim());
  const tooLong = length > COMMENT_LIMITS.max;
  const problem = commentProblem(text);
  const canSend = !sending && problem === null;

  function send() {
    if (!canSend) return;
    setSending(true);
    setError(null);
    setSent(false);
    api
      .addComment(videoId, { text: text.trim() })
      .then(
        (comment) => {
          setText("");
          setSent(true);
          onCreated?.(comment);
        },
        (e: unknown) => setError(commentErrorMessage(e)),
      )
      .finally(() => setSending(false));
  }

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    send();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      send();
    }
  };

  const describedBy = [`${ids}-hint`, `${ids}-count`, tooLong ? `${ids}-error` : null].filter(Boolean).join(" ");

  return (
    <form onSubmit={onSubmit} className="space-y-3" noValidate>
      <div className="space-y-1">
        <label htmlFor={`${ids}-text`} className="block font-medium">
          Votre commentaire
        </label>
        <textarea
          id={`${ids}-text`}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setSent(false);
          }}
          onKeyDown={onKeyDown}
          rows={4}
          aria-describedby={describedBy}
          aria-invalid={tooLong || undefined}
          placeholder="Ex. : Bonne séance. Descendez un peu plus bas en gardant les talons au sol."
          className={`block min-h-28 w-full rounded-lg border p-3 text-base ${tooLong ? "border-warn-dark" : "border-slate-300"}`}
        />
        <div className="flex flex-wrap items-center justify-between gap-x-3 text-sm">
          <p id={`${ids}-hint`} className="text-slate-600">
            Visible par le patient{running ? " (l'analyse de cette vidéo n'est pas encore terminée)" : ""}.{" "}
            <span className="hidden sm:inline">Ctrl + Entrée pour envoyer.</span>
          </p>
          <p id={`${ids}-count`} className={tooLong ? "font-semibold text-warn-dark" : "text-slate-600"}>
            {length} / {COMMENT_LIMITS.max} caractères
          </p>
        </div>
        {tooLong && (
          <p id={`${ids}-error`} role="alert" className="text-sm font-medium text-warn-dark">
            {problem}
          </p>
        )}
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-orange-50 p-3 text-sm text-warn-dark">
          {error}
        </p>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <button
          type="submit"
          disabled={!canSend}
          className="min-h-12 w-full rounded-lg bg-brand px-5 font-semibold text-white hover:bg-brand-dark disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-700 sm:w-auto"
        >
          {sending ? "Envoi…" : "Envoyer le commentaire"}
        </button>
        {sent && (
          <output className="text-sm font-medium text-green-800">
            Commentaire envoyé : le patient le voit sur la page de la vidéo. {afterSend}
          </output>
        )}
      </div>
    </form>
  );
}
