import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Image Docker légère pour la démo complète en local (plan B) ; ignoré par Vercel
  output: "standalone",
};

export default nextConfig;
