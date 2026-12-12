import type { Metadata } from "next";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "katex/dist/katex.min.css";
import "./globals.css";
import Shell from "@/components/Shell";
import { AuthProvider } from "@/lib/auth";
import { HandleProvider } from "@/lib/handle";

export const metadata: Metadata = {
  title: "SPAR",
  description: "A sparring partner for competitive programmers. It finds the input that breaks your code, never the fix.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">
        <HandleProvider>
          <AuthProvider>
            <Shell>{children}</Shell>
          </AuthProvider>
        </HandleProvider>
      </body>
    </html>
  );
}
