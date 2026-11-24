import { RoleGuard } from "@/components/auth/RoleGuard";
import { KineShell } from "@/components/kine/KineShell";

// Espace réservé au rôle « kine » : la garde redirige les autres (contrôle d'interface ; l'API vérifie aussi).
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <RoleGuard role="kine">
      <KineShell>{children}</KineShell>
    </RoleGuard>
  );
}
