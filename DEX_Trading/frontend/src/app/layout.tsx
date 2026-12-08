import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Providers } from "./providers";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "7T — DEX Trading",
    template: "%s | 7T DEX",
  },
  description:
    "7T discovers Binance Alpha Solana tokens, applies safety rules, and requires manual wallet approval for every BUY.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
