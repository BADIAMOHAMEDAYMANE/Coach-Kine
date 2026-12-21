// ESLint (configuration « flat ») : règles Next.js, React, React Hooks et TypeScript (npm run lint).
// Next.js 16 a supprimé `next lint` : ESLint est lancé directement (node_modules/next/dist/docs, page ESLint).
import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

export default defineConfig([
  ...nextVitals,
  ...nextTs,
  globalIgnores([
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    // Rapport de couverture (npm test -- --coverage, M5.20)
    "coverage/**",
    // Fichiers générés depuis les contrats : jamais modifiés à la main
    "src/types/contracts.ts",
    "src/mocks/**",
  ]),
]);
