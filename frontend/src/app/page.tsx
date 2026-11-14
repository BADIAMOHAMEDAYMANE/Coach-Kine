import { redirect } from "next/navigation";

// L'accueil renvoie vers la connexion ; la page de connexion renvoie elle-même vers l'espace du rôle si l'on est connecté.
export default function HomePage() {
  redirect("/login");
}
