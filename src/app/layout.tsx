import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Sidebar } from "@/components/Sidebar";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "AutoMarketer SaaS - A Máquina de Marketing",
  description: "Gerenciamento e Criação Autônoma de Redes Sociais",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="pt-BR" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}>
      <body className="min-h-full flex bg-black text-white selection:bg-blue-500/30">
        <Sidebar />
        <main className="flex-1 flex flex-col min-h-screen md:ml-64 bg-[#000000]">
          {children}
        </main>
      </body>
    </html>
  );
}
