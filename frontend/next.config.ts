import type { NextConfig } from "next";

/**
 * En-têtes de sécurité de toutes les pages (Vercel et `npm start`). Pas de Content-Security-Policy : elle devrait
 * autoriser l'adresse de l'API (connect-src, media-src) et ne peut être testée qu'une fois l'API en ligne (M5.12).
 * Strict-Transport-Security est déjà ajouté par Vercel.
 */
const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  // L'application ne s'affiche jamais dans un cadre d'un autre site (protection contre le clickjacking)
  { key: "X-Frame-Options", value: "DENY" },
  // Caméra et micro autorisés pour ce site seulement (filmer l'exercice) ; le reste est coupé
  { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=(), payment=(), usb=()" },
];

const nextConfig: NextConfig = {
  // Image Docker légère pour la démo complète en local (plan B) ; ignoré par Vercel
  output: "standalone",
  poweredByHeader: false,
  // Next.js attend une promesse ; rien n'est attendu ici, d'où Promise.resolve plutôt qu'une fonction async
  headers: () => Promise.resolve([{ source: "/:path*", headers: securityHeaders }]),
};

export default nextConfig;
