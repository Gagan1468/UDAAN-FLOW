import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "UDAAN FLOW — Smart Admissions & Attendance Autopay",
  description: "Udaan Flow — Secure admission enquiry, attendance verification, and daily fee autopay for coaching institutes.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://d8j0ntlcm91z4.cloudfront.net" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500&family=Sora:wght@200;300;400&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="antialiased bg-black">{children}</body>
    </html>
  );
}
