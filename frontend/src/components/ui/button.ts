// Styles de boutons de la refonte (v0.2), partagés par <button> et <Link> : zones tactiles de 44 px au moins.

export type ButtonVariant = "primary" | "quiet" | "ghost" | "danger";

const VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-ink text-white hover:bg-tape-deep disabled:bg-ink-faint",
  quiet: "bg-surface text-ink ring-1 ring-line hover:ring-ink-faint disabled:text-ink-faint",
  ghost: "text-ink-soft hover:bg-ink/5 hover:text-ink disabled:text-ink-faint",
  danger: "bg-surface text-rose-deep ring-1 ring-rose/40 hover:bg-rose-wash",
};

export function buttonClass(variant: ButtonVariant = "primary", className = ""): string {
  return `inline-flex min-h-11 items-center justify-center gap-2 rounded-xl px-4 text-sm font-[600] transition-colors disabled:cursor-not-allowed ${VARIANTS[variant]} ${className}`.trim();
}
