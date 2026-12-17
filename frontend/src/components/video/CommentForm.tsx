"use client";

import { type FormEvent, type KeyboardEvent, type ReactNode, useId, useState } from "react";
import { api } from "@/lib/api";
import { commentErrorMessage, commentLength, commentProblem } from "@/lib/comments";
import { COMMENT_LIMITS } from "@/lib/contract-limits";
import { type AdviceChip, adviceLine } from "@/lib/sessions";
import type { CommentOut } from "@/types/contracts";
import { buttonClass } from "../ui/button";
import { Icon } from "../ui/Icon";

/**
 * Formulaire du kiné : commentaire sur une vidéo (POST /videos/{id}/comments). Texte obligatoire (espaces seuls
 * refusés), 2000 caractères au plus (CommentIn) ; Ctrl/Cmd + Entrée envoie. En cas d'échec, le texte est conservé.
 * Les droits sont vérifiés par l'API : ce formulaire n'interdit rien de plus que le contrat.
 * `suggestions` : puces « + Conseil » qui ajoutent au texte le conseil `advice_fr` du feedback (C5) de la vidéo.
 */
export function CommentForm({
  videoId,
  onCreated,
  running = false,
  afterSend,
  suggestions = [],
}: Readonly<{
  videoId: string;
  /** Commentaire renvoyé par l'API, à ajouter à la liste affichée. */
  onCreated?: (comment: CommentOut) => void;
  /** Analyse pas encore terminée : simple information, l'API décide. */
  running?: boolean;
  /** Contenu ajouté au message de confirmation (ex. lien vers la vidéo). */
  afterSend?: ReactNode;
  suggestions?: readonly AdviceChip[];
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

  const insert = (chip: AdviceChip) => {
    const line = adviceLine(chip);
    setText((current) => (current.trim() ? `${current.trimEnd()}\n${line}` : line));
    setSent(false);
  };

  const describedBy = [`${ids}-hint`, `${ids}-count`, tooLong ? `${ids}-error` : null].filter(Boolean).join(" ");

  return (
    <form onSubmit={onSubmit} className="space-y-3" noValidate>
      {suggestions.length > 0 && (
        <div role="group" className="flex flex-wrap gap-2" aria-label="Insérer un conseil du catalogue">
          {suggestions.map((chip) => (
            <button
              key={chip.code}
              type="button"
              onClick={() => insert(chip)}
              className="inline-flex min-h-11 items-center gap-1 rounded-full bg-surface px-3 py-1 text-xs font-[560] ring-1 ring-line hover:ring-ink-faint"
            >
              <Icon name="plus" width={14} height={14} />
              Conseil : {chip.label.charAt(0).toLocaleLowerCase("fr") + chip.label.slice(1)}
            </button>
          ))}
        </div>
      )}
      <div className="space-y-1">
        <label htmlFor={`${ids}-text`} className="block text-sm font-[600]">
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
          className={`block min-h-28 w-full resize-y rounded-2xl bg-surface p-4 text-base ring-1 outline-none focus:ring-2 focus:ring-tape ${tooLong ? "ring-rose-deep" : "ring-line"}`}
        />
        <div className="flex flex-wrap items-center justify-between gap-x-3 text-sm">
          <p id={`${ids}-hint`} className="text-ink-soft">
            Visible par le patient{running ? " (l'analyse de cette vidéo n'est pas encore terminée)" : ""}.{" "}
            <span className="hidden sm:inline">Ctrl + Entrée pour envoyer.</span>
          </p>
          <p id={`${ids}-count`} className={`tnum ${tooLong ? "font-[650] text-rose-deep" : "text-ink-soft"}`}>
            {length} / {COMMENT_LIMITS.max} caractères
          </p>
        </div>
        {tooLong && (
          <p id={`${ids}-error`} role="alert" className="text-sm font-[600] text-rose-deep">
            {problem}
          </p>
        )}
      </div>

      {error && (
        <p role="alert" className="rounded-2xl bg-rose-wash p-3 text-sm text-rose-deep">
          {error}
        </p>
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <button type="submit" disabled={!canSend} className={buttonClass("primary", "min-h-12 w-full sm:w-auto")}>
          <Icon name="send" />
          {sending ? "Envoi…" : "Envoyer le commentaire"}
        </button>
        {sent && (
          <output className="text-sm font-[600] text-tape-deep">
            Commentaire envoyé : le patient le voit sur la page de la vidéo. {afterSend}
          </output>
        )}
      </div>
    </form>
  );
}
