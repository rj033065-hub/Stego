import type { Metadata } from "next";
import "./globals.css";
import { DashboardLayout } from "@/components/common/DashboardLayout";

export const metadata: Metadata = {
  title: "StegoForensics — Secure Image Intelligence",
  description:
    "Embed encrypted payloads, recover hidden content, and inspect images with a transparent forensic toolkit.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <DashboardLayout>{children}</DashboardLayout>
      </body>
    </html>
  );
}
