import type { Feedback } from "@/types/contracts";

/** Un message de correction (catalogue C5, envoyé par le backend) : ce qui ne va pas, puis comment corriger. */
export function FeedbackItem({ feedback }: Readonly<{ feedback: Feedback }>) {
  return (
    <li className="rounded-md bg-orange-50 p-3 text-sm">
      <p className="font-medium text-warn-dark">{feedback.message_fr}</p>
      {feedback.advice_fr && (
        <p className="mt-1 text-slate-800">
          <span className="font-medium">Conseil : </span>
          {feedback.advice_fr}
        </p>
      )}
    </li>
  );
}
