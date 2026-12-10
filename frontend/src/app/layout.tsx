import type { Metadata } from "next";
import { Oswald, Bebas_Neue, Inter } from "next/font/google";
import "./globals.css";

const oswald = Oswald({
  variable: "--font-oswald",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

const bebasNeue = Bebas_Neue({
  variable: "--font-bebas",
  subsets: ["latin"],
  weight: ["400"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "KICKDIARY 26 - Athletic Career OS",
  description: "Platform Dokumentasi & Narasi Sepakbola Berbasis AI",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="id"
      className={`${oswald.variable} ${bebasNeue.variable} ${inter.variable} h-full antialiased`}
    >
      <body className="text-white font-sans antialiased min-h-screen flex flex-col justify-between select-none relative overflow-x-hidden">
        {children}
      </body>
    </html>
  );
}