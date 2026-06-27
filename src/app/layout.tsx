import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Running Analysis",
  description: "Log your runs and analyze your pace, distance, and trends.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
