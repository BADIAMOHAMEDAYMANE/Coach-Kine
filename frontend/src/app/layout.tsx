import type { Metadata, Viewport } from "next";
import { DemoBanner } from "@/components/layout/DemoBanner";
import "./globals.css";

export const metadata: Metadata = {
  title: "Coach de kinésithérapie à domicile",
  description: "Analyse des vidéos d'exercices de rééducation et suivi par le kinésithérapeute",
};

// Mobile d'abord : le patient se filme et envoie sa vidéo depuis son téléphone.
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0b3c49",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="fr">
      <body className="flex min-h-dvh flex-col bg-white text-slate-800 antialiased">
        <DemoBanner />
        <header className="bg-brand-dark text-white">
          <div className="mx-auto flex min-h-14 max-w-4xl items-center px-4 sm:px-6">
            <span className="font-semibold">Coach kiné à domicile</span>
          </div>
        </header>
        <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-6 sm:px-6 sm:py-8">{children}</main>
      </body>
    </html>
  );
}
