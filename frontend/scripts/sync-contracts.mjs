// Copie les exemples officiels des contrats (contracts/examples/) dans src/mocks/ pour le mode mock.
// Lancé automatiquement avant dev, build et typecheck : ne jamais modifier src/mocks/ à la main.
import { cpSync, mkdirSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const source = join(here, "..", "..", "contracts", "examples");
const target = join(here, "..", "src", "mocks");

mkdirSync(target, { recursive: true });
const files = readdirSync(source).filter((f) => f.endsWith(".json"));
for (const file of files) cpSync(join(source, file), join(target, file));
console.log(`mocks synchronisés : ${files.length} fichiers`);
