import { RoleGuard } from "@/components/auth/RoleGuard";

// Espace réservé au rôle « kine » : la garde redirige les autres (contrôle d'interface ; l'API vérifie aussi).
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <RoleGuard role="kine">{children}</RoleGuard>;
}
