"use client";

import { usePathname, useParams } from "next/navigation";
import Link from "next/link";

const TABS = [
  { href: "", label: "Overview" },
  { href: "/upload", label: "Upload Documents" },
  { href: "/chapters", label: "Chapter Navigator" },
  { href: "/review", label: "AI Review" },
  { href: "/citations", label: "Citation Manager" },
  { href: "/formatting", label: "Formatting Checker" },
  { href: "/quality", label: "Quality Dashboard" },
  { href: "/export", label: "Export Center" },
];

export default function ProjectLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const params = useParams();
  const id = params?.id;
  const base = `/projects/${id}`;

  return (
    <div className="container">
      <div style={{ marginBottom: 14 }}>
        <Link href="/" className="small muted">
          ← All projects
        </Link>
      </div>
      <nav className="tabs">
        {TABS.map((tab) => {
          const href = `${base}${tab.href}`;
          const active = pathname === href;
          return (
            <Link key={tab.href} href={href} className={active ? "active" : ""}>
              {tab.label}
            </Link>
          );
        })}
      </nav>
      {children}
    </div>
  );
}
