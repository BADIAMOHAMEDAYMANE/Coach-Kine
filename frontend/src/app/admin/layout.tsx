import { RoleGuard } from "@/components/auth/RoleGuard";
import { AppShell } from "@/components/layout/AppShell";

// Espace réservé au rôle « admin » : la garde redirige les autres (contrôle d'interface ; l'API vérifie aussi).
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <RoleGuard role="admin">
      <AppShell role="admin">{children}</AppShell>
    </RoleGuard>
  );
}
