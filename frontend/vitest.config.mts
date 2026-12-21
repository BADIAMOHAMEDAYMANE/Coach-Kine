// Tests unitaires du frontend (npm test) : logique pure, client mock, validations. Environnement Node, sans navigateur.
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

export default defineConfig({
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  test: {
    include: ["src/**/*.test.ts"],
    environment: "node",
    // Couverture (M5.20) : npm test -- --coverage. La CI envoie coverage/lcov.info à SonarQube (décision 0009) ;
    // tous les fichiers de src/ comptent, même ceux qu'aucun test ne charge, comme dans SonarQube.
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/**/*.test.ts", "src/types/contracts.ts"],
      reporter: ["text-summary", "lcov"],
      reportsDirectory: "coverage",
    },
  },
});
