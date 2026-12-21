import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PULANG — Kembali kepada Al-Qur'an",
  description: "Mulailah dari apa yang sedang kamu rasakan. Temukan pintu untuk kembali kepada Al-Qur'an.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="id"><body>{children}</body></html>;
}
