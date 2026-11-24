"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { KineDataProvider } from "./KineDataProvider";
import { PatientSidebar } from "./PatientSidebar";

/**
 * Mise en page de l'espace kiné. Ordinateur : colonne « Mes patients » à gauche, page à droite.
 * Téléphone : liste des patients → page du patient → page de la vidéo ; la colonne n'est visible que sur /kine,
 * sous la vue d'ensemble.
 */
export function KineShell({ children }: Readonly<{ children: ReactNode }>) {
  const onIndex = usePathname() === "/kine";
  return (
    <KineDataProvider>
      <div className="grid gap-6 md:grid-cols-[16rem_minmax(0,1fr)] md:items-start xl:grid-cols-[18rem_minmax(0,1fr)]">
        <aside className={`min-w-0 ${onIndex ? "order-2 md:order-none" : "hidden md:block"}`}>
          <PatientSidebar />
        </aside>
        <div className="min-w-0">{children}</div>
      </div>
    </KineDataProvider>
  );
}
