import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SimWorkBench — Agent Evaluation Lab",
  description: "Reproducible long-horizon enterprise-agent tasks, policy-aware verification, and trajectory inspection.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
