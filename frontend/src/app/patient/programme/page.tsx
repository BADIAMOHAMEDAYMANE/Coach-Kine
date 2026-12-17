import type { Metadata } from "next";
import { MyProgram } from "@/components/patient/MyProgram";

export const metadata: Metadata = { title: "Mon programme — Coach Kiné" };

// Espace patient · Mon programme (GET /me/program). La garde du rôle est dans app/patient/layout.tsx.
export default function ProgrammePage() {
  return <MyProgram />;
}
