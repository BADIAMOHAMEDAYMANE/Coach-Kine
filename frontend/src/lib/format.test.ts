import { describe, expect, it } from "vitest";
import { formatDateTime, formatDuration, formatMegabytes, formatSeconds } from "./format";

// Espace insécable (U+202F ou U+00A0) selon la version d'ICU : on les normalise.
const plain = (s: string) => s.replaceAll(/[  ]/g, " ");

describe("format", () => {
  it("durées", () => {
    expect(formatDuration(24.5)).toBe("24,5 s");
    expect(formatDuration(60)).toBe("1 min");
    expect(formatDuration(75)).toBe("1 min 15 s");
    expect(formatSeconds(5.1)).toBe("5,1 s");
  });

  it("tailles de fichier", () => {
    expect(formatMegabytes(20_335)).toBe("20 Ko");
    expect(formatMegabytes(12.34 * 1024 * 1024)).toBe("12,3 Mo");
  });

  it("dates en français, et la chaîne d'origine si elle est invalide", () => {
    expect(plain(formatDateTime("2026-11-12T14:03:00Z"))).toMatch(/1[12] novembre 2026/);
    expect(formatDateTime("pas une date")).toBe("pas une date");
  });
});
