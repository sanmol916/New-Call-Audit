"use client";

import "./globals.css";
import Link from "next/link";
import { useRouter } from "next/navigation";
import AuthGate from "@/components/AuthGate";
import { api } from "@/lib/api";

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const router = useRouter();

  const logout = async () => {
    try {
      await api.logout();
    } catch {
      /* ignore */
    }
    router.push("/login");
  };

  return (
    <html lang="en">
      <head>
        <title>Call Audit</title>
        <meta name="description" content="Audit every IndiaMART call." />
      </head>
      <body className="min-h-screen bg-gray-50 text-gray-900">
        <header className="border-b bg-white">
          <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
            <Link href="/" className="text-lg font-semibold">
              📞 Call Audit
            </Link>
            <nav className="flex items-center gap-4 text-sm">
              <Link href="/" className="hover:underline">
                Dashboard
              </Link>
              <Link href="/upload" className="hover:underline">
                Upload
              </Link>
              <button
                onClick={logout}
                className="text-gray-500 hover:underline"
              >
                Sign out
              </button>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 py-6">
          <AuthGate>{children}</AuthGate>
        </main>
      </body>
    </html>
  );
}
