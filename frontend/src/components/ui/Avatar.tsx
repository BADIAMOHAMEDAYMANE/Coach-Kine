import { initials } from "@/lib/format";

const TONES = {
  tape: "bg-tape-wash text-tape-deep",
  night: "bg-white/10 text-white",
} as const;

/** Pastille à initiales (décorative : le nom est toujours écrit à côté). */
export function Avatar({
  name,
  size = "md",
  tone = "tape",
}: Readonly<{ name: string; size?: "sm" | "md"; tone?: keyof typeof TONES }>) {
  const dimensions = size === "sm" ? "size-8 text-xs" : "size-9 text-xs";
  return (
    <span
      aria-hidden="true"
      className={`stretch-mid inline-flex shrink-0 items-center justify-center rounded-full font-[700] ${TONES[tone]} ${dimensions}`}
    >
      {initials(name)}
    </span>
  );
}
