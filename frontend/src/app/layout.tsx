import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "OmniRAG OS — Enterprise Multi-Agent Multi-RAG Platform",
  description: "Enterprise-grade customizable multi-agent AI orchestrator with dynamic model switching.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased" suppressHydrationWarning>
      <body className="min-h-full flex flex-col" suppressHydrationWarning>{children}</body>
    </html>
  );
}
