import { RoleGuard } from "@/components/auth/RoleGuard";

// Espace réservé au rôle « patient » : la garde redirige les autres (contrôle d'interface ; l'API vérifie aussi).
export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <RoleGuard role="patient">
      <div className="mx-auto max-w-4xl">{children}</div>
    </RoleGuard>
  );
}
