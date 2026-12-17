import type { Metadata, Viewport } from "next";
import { AuthProvider } from "@/components/auth/AuthProvider";
import { ConfigBanner } from "@/components/layout/ConfigBanner";
import "./globals.css";

export const metadata: Metadata = {
  title: "Coach Kiné",
  description: "Vos exercices de rééducation à domicile, analysés répétition par répétition.",
};

// Mobile d'abord : le patient se filme et envoie sa vidéo depuis son téléphone.
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#13203a",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr">
      <body className="min-h-dvh bg-paper text-ink antialiased">
        <a
          href="#contenu"
          className="sr-only rounded-lg bg-surface px-4 py-2 font-[600] text-ink focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50"
        >
          Aller au contenu
        </a>
        <AuthProvider>
          <ConfigBanner />
          {children}
        </AuthProvider>
      </body>
    </html>
  );
}
