import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PaperLens — Source-Grounded Research Paper Learning",
  description:
    "Upload any research paper PDF and learn it step-by-step with source-linked explanations, interactive diagrams, quizzes, and a grounded AI tutor.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link
          rel="stylesheet"
          href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css"
          crossOrigin="anonymous"
        />
      </head>
      <body className="min-h-screen bg-[#FAF9F6] text-zinc-900 antialiased">
        {children}
      </body>
    </html>
  );
}
