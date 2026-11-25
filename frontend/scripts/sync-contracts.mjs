// Copie les exemples officiels des contrats (contracts/examples/) dans src/mocks/ pour le mode mock, convertit
// les catalogues de messages (data/catalogs/*.csv, contrat C5) en src/mocks/catalogs.json et extrait les bornes
// de saisie du schéma C2 (contracts/schemas/) dans src/mocks/contract-limits.json.
// Lancé automatiquement avant dev, build, typecheck et test : ne jamais modifier src/mocks/ à la main.
import { cpSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..", "..");
const target = join(here, "..", "src", "mocks");
mkdirSync(target, { recursive: true });

const examples = join(root, "contracts", "examples");
const files = readdirSync(examples).filter((f) => f.endsWith(".json"));
for (const file of files) cpSync(join(examples, file), join(target, file));

// C5 : un CSV par exercice, séparateur « ; », UTF-8, colonnes code;exercise;message_fr;advice_fr;validated_by_kine
const catalogs = join(root, "data", "catalogs");
const entries = [];
for (const file of readdirSync(catalogs).filter((f) => f.endsWith(".csv"))) {
  const [header, ...lines] = readFileSync(join(catalogs, file), "utf8").replace(/^﻿/, "").split(/\r?\n/);
  const columns = header.split(";");
  for (const line of lines.filter((l) => l.trim())) {
    const values = line.split(";");
    if (values.length !== columns.length) throw new Error(`${file} : ligne mal formée « ${line} »`);
    const row = Object.fromEntries(columns.map((c, i) => [c, values[i]]));
    entries.push({ ...row, validated_by_kine: row.validated_by_kine === "true" });
  }
}
writeFileSync(join(target, "catalogs.json"), `${JSON.stringify(entries, null, 2)}\n`);

// C2 : bornes de saisie (ProgramItem, CommentIn) lues dans le schéma JSON, pour que l'interface et le mock
// valident exactement comme l'API. Une borne absente arrête la synchronisation plutôt que d'être devinée.
const schema = JSON.parse(readFileSync(join(root, "contracts", "schemas", "coach_contracts.schema.json"), "utf8"));
function bound(model, field, key) {
  const value = schema.$defs?.[model]?.properties?.[field]?.[key];
  if (typeof value !== "number") throw new Error(`schéma du contrat : ${model}.${field}.${key} introuvable`);
  return value;
}
const range = (model, field) => ({ min: bound(model, field, "minimum"), max: bound(model, field, "maximum") });
const limits = {
  ProgramItem: {
    sets: range("ProgramItem", "sets"),
    reps: range("ProgramItem", "reps"),
    frequency_per_week: range("ProgramItem", "frequency_per_week"),
  },
  CommentIn: {
    text: { min: bound("CommentIn", "text", "minLength"), max: bound("CommentIn", "text", "maxLength") },
  },
};
writeFileSync(join(target, "contract-limits.json"), `${JSON.stringify(limits, null, 2)}\n`);

console.log(`mocks synchronisés : ${files.length} exemples, ${entries.length} messages des catalogues, bornes du contrat C2`);
