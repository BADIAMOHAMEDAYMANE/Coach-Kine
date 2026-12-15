/** Logo « Coach Kiné » : une articulation (rose) entre deux segments (bleu bande). */
export function Wordmark({ tone = "light" }: Readonly<{ tone?: "light" | "dark" }>) {
  const ink = tone === "dark" ? "#fff" : "var(--color-ink)";
  return (
    <span className="inline-flex items-center gap-2.5">
      <svg viewBox="0 0 32 32" width={30} height={30} aria-hidden="true" focusable="false">
        <path
          d="M7 27 15 16 9 5"
          fill="none"
          stroke="var(--color-tape)"
          strokeWidth={4.2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="15" cy="16" r="4.4" fill="var(--color-rose)" />
        <path d="M18 23h8" stroke={ink} strokeWidth={3} strokeLinecap="round" opacity={0.85} />
      </svg>
      <span className="stretch text-[1.15rem] font-[720] tracking-tight" style={{ color: ink }}>
        Coach Kiné
      </span>
    </span>
  );
}
