import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ATIP — Academic Thesis Intelligence Platform",
  description: "AI-powered academic writing platform for thesis revision and publication readiness.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="app-shell" style={{ flexDirection: "column", width: "100%" }}>
          <header className="top-bar">
            <a href="/" className="brand" style={{ color: "#fff" }}>
              ATIP <span>Academic Thesis Intelligence Platform</span>
            </a>
          </header>
          <main style={{ flex: 1 }}>{children}</main>
        </div>
      </body>
    </html>
  );
}
