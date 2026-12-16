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
      <div className="mx-auto grid max-w-[90rem] gap-8 md:grid-cols-[15rem_minmax(0,1fr)] md:items-start xl:grid-cols-[17rem_minmax(0,1fr)] xl:gap-12">
        <aside className={`min-w-0 ${onIndex ? "order-2 md:order-none" : "hidden md:block"}`}>
          <PatientSidebar />
        </aside>
        <div className="min-w-0">{children}</div>
      </div>
    </KineDataProvider>
  );
}
