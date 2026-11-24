import { initials } from "@/lib/format";

/** Pastille à initiales (décorative : le nom est toujours écrit à côté). */
export function Avatar({ name, size = "md" }: Readonly<{ name: string; size?: "sm" | "md" }>) {
  const dimensions = size === "sm" ? "size-8 text-xs" : "size-10 text-sm";
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-brand font-semibold text-white ${dimensions}`}
    >
      {initials(name)}
    </span>
  );
}
