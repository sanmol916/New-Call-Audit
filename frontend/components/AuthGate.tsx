"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, AuthError } from "@/lib/api";

/**
 * Wraps the app and ensures the user is authenticated for every page except
 * /login. Hits /api/me on mount; on 401, redirects to /login.
 *
 * If the backend has auth_enabled=false (no OWNER_PASSWORD set, e.g. local
 * dev) /api/me returns 200 and we just render through.
 */
export default function AuthGate({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [state, setState] = useState<"loading" | "ok" | "anon">("loading");

  useEffect(() => {
    if (pathname === "/login") {
      setState("ok");
      return;
    }
    api
      .me()
      .then(() => setState("ok"))
      .catch((e) => {
        if (e instanceof AuthError) {
          setState("anon");
          router.replace("/login");
        } else {
          // Backend down or CORS issue — let the page render and surface the
          // error itself rather than redirect-looping.
          setState("ok");
        }
      });
  }, [pathname, router]);

  if (state === "loading") {
    return (
      <div className="py-16 text-center text-sm text-gray-500">Loading…</div>
    );
  }
  if (state === "anon") return null;
  return <>{children}</>;
}
