import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Image Docker légère (Plan 1, VM) ; ignoré par Vercel (Plan 2)
  output: "standalone",
};

export default nextConfig;
