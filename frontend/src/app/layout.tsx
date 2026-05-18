import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-jetbrains",
  display: "swap",
});

export const metadata: Metadata = {
  title: "FrameAI — AI Video Editor",
  description: "Autonomous AI-powered video editing. Upload clips, describe your vision, get a finished video. Zero editing knowledge required.",
  keywords: ["video editing", "AI", "artificial intelligence", "video editor", "automation"],
  openGraph: {
    title: "FrameAI — AI Video Editor",
    description: "ChatGPT for video editing. Describe what you want, AI does the rest.",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable} dark`}>
      <body className="antialiased">
        {children}
      </body>
    </html>
  );
}
