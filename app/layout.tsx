import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Future Wallet Simulation Engine",
  description: "Deterministic financial multiverse with a Chrono-Financial Tamagotchi."
};

export default function RootLayout({
  children
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

