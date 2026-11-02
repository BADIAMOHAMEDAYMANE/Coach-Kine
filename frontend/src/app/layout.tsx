import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Coach de kinésithérapie à domicile",
  description: "Analyse des vidéos d'exercices de rééducation et suivi par le kinésithérapeute",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fr">
      <body className="min-h-screen bg-white text-slate-800">
        <header className="bg-brand-dark px-6 py-4 text-white">
          <span className="font-semibold">Coach de kinésithérapie à domicile</span>
        </header>
        <main className="mx-auto max-w-4xl px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
