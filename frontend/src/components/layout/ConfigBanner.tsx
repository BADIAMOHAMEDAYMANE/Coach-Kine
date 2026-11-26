import { configProblem } from "@/lib/config";

/**
 * Erreur de configuration visible dès l'ouverture (mode réel sans adresse d'API valide), au lieu d'échecs obscurs
 * à chaque appel. Les variables NEXT_PUBLIC_* sont figées au build : il faut reconstruire après correction.
 */
export function ConfigBanner() {
  const problem = configProblem();
  if (!problem) return null;
  return (
    <p role="alert" className="bg-orange-100 px-4 py-2 text-center text-sm font-medium text-warn-dark">
      {problem}
    </p>
  );
}
