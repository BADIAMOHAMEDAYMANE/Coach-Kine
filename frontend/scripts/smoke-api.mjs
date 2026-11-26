// Vérification rapide d'une API réelle (M5.11), en lecture seule : santé, connexion des comptes de démo, GET /me,
// listes par rôle, droits de base, CORS. Aucune donnée n'est écrite. Pas dans la CI (il faut une API qui tourne).
//
// Lancer depuis frontend/ :
//   node --env-file=.env.local scripts/smoke-api.mjs          (adresse lue dans NEXT_PUBLIC_API_URL)
//   node scripts/smoke-api.mjs https://api.exemple.fr          (adresse passée en argument)
// Variables facultatives : SMOKE_ORIGIN (origine testée pour CORS, défaut http://localhost:3000).
// Comptes : contracts/examples/seed.json (C7) ; l'API doit tourner avec DEMO_MODE=1.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

let base = process.argv[2] ?? process.env.NEXT_PUBLIC_API_URL ?? "";
while (base.endsWith("/")) base = base.slice(0, -1);
const origin = process.env.SMOKE_ORIGIN ?? "http://localhost:3000";
if (!/^https?:\/\//.test(base)) {
  console.error("Adresse de l'API manquante : NEXT_PUBLIC_API_URL ou premier argument (http:// ou https://).");
  process.exit(2);
}

const here = dirname(fileURLToPath(import.meta.url));
const seed = JSON.parse(readFileSync(join(here, "..", "..", "contracts", "examples", "seed.json"), "utf8"));
const account = (role, index = 0) => seed.users.filter((u) => u.role === role)[index];

let failures = 0;
function check(ok, label, detail = "") {
  console.log(`${ok ? "OK  " : "ÉCHEC"} ${label}${!ok && detail ? ` — ${detail}` : ""}`);
  if (!ok) failures++;
}

async function call(path, { token, method = "GET", body, headers = {} } = {}) {
  const init = { method, headers: { Accept: "application/json", ...headers }, signal: AbortSignal.timeout(20_000) };
  if (token) init.headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const res = await fetch(`${base}${path}`, init);
  const text = await res.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    json = null;
  }
  return { status: res.status, json, headers: res.headers };
}

const isApiError = (json) => typeof json?.code === "string" && typeof json?.detail === "string";

console.log(`API : ${base}\n`);
try {
  const health = await call("/health");
  check(health.status === 200 && health.json?.status === "ok", "GET /health", JSON.stringify(health.json));
} catch (e) {
  console.error(`L'API ne répond pas (${e.name}) : est-elle lancée à cette adresse ?`);
  process.exit(1);
}

// CORS : requête préalable du navigateur pour un envoi JSON avec jeton
const preflight = await call("/videos", {
  method: "OPTIONS",
  headers: { Origin: origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type" },
});
check(
  preflight.headers.get("access-control-allow-origin") === origin,
  `CORS autorise ${origin}`,
  `statut ${preflight.status}, allow-origin = ${preflight.headers.get("access-control-allow-origin")} (ALLOWED_ORIGINS du backend)`,
);

const bad = await call("/auth/login", { method: "POST", body: { email: account("patient").email, password: "mauvais-mot-de-passe" } });
check(bad.status === 401 && bad.json?.code === "INVALID_CREDENTIALS", "mauvais mot de passe → 401 INVALID_CREDENTIALS", `${bad.status} ${JSON.stringify(bad.json)}`);
const anonymous = await call("/me");
check(anonymous.status === 401 && isApiError(anonymous.json), "GET /me sans jeton → 401 au format ApiError", `${anonymous.status}`);

const tokens = {};
for (const user of [account("patient", 0), account("patient", 1), account("kine"), account("admin")]) {
  const login = await call("/auth/login", { method: "POST", body: { email: user.email, password: user.password } });
  const ok = login.status === 200 && typeof login.json?.access_token === "string" && login.json?.role === user.role;
  check(ok, `connexion ${user.email} (${user.role})`, `${login.status} ${JSON.stringify(login.json)}`);
  if (!ok) continue;
  tokens[user.email] = login.json.access_token;
  const me = await call("/me", { token: login.json.access_token });
  check(me.status === 200 && me.json?.email === user.email && me.json?.role === user.role, `GET /me ${user.email}`);
}

const [p1, p2] = [account("patient", 0), account("patient", 1)];
const kine = account("kine");
const admin = account("admin");
const t = (u) => tokens[u.email];

if (t(p1) && t(p2) && t(kine) && t(admin)) {
  const v1 = await call("/videos", { token: t(p1) });
  check(v1.status === 200 && Array.isArray(v1.json) && v1.json.every((v) => v.patient_id === p1.id), "GET /videos patient : ses vidéos seulement");
  const vk = await call("/videos", { token: t(kine) });
  const linked = new Set((seed.links ?? []).filter((l) => l.kine_id === kine.id).map((l) => l.patient_id));
  check(vk.status === 200 && Array.isArray(vk.json) && vk.json.every((v) => linked.has(v.patient_id)), "GET /videos kiné : vidéos de ses patients");
  const va = await call("/videos", { token: t(admin) });
  check(va.status === 403 && va.json?.code === "FORBIDDEN", "GET /videos admin → 403 FORBIDDEN", `${va.status}`);

  const patients = await call("/kine/patients", { token: t(kine) });
  check(patients.status === 200 && patients.json?.length === linked.size, `GET /kine/patients : ${linked.size} patients`);
  const patientsAsPatient = await call("/kine/patients", { token: t(p1) });
  check(patientsAsPatient.status === 403, "GET /kine/patients patient → 403");

  const program = await call("/me/program", { token: t(p1) });
  check(program.status === 200 || program.status === 404, "GET /me/program patient → 200 (ou 404 sans programme)", `${program.status}`);

  const first = v1.json?.[0];
  if (first) {
    const own = await call(`/videos/${first.id}`, { token: t(p1) });
    check(own.status === 200 && Array.isArray(own.json?.comments), "GET /videos/{id} : détail de sa vidéo");
    const other = await call(`/videos/${first.id}`, { token: t(p2) });
    check(other.status === 404 && other.json?.code === "NOT_FOUND", "GET /videos/{id} d'un autre patient → 404");
  } else {
    console.log("—    pas de vidéo pour le patient 1 : contrôle d'accès croisé au détail sauté");
  }
}

console.log(failures === 0 ? "\nTout est conforme." : `\n${failures} contrôle(s) en échec.`);
process.exit(failures === 0 ? 0 : 1);
