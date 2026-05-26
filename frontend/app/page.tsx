"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, CallSummary, Health } from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";

function fmtDuration(s: number | null) {
  if (!s) return "—";
  const m = Math.floor(s / 60);
  const r = Math.round(s % 60);
  return `${m}:${r.toString().padStart(2, "0")}`;
}

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString();
}

export default function Dashboard() {
  const [calls, setCalls] = useState<CallSummary[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    const load = async () => {
      try {
        const [h, c] = await Promise.all([api.health(), api.listCalls()]);
        if (!alive) return;
        setHealth(h);
        setCalls(c);
        setError(null);
      } catch (e: any) {
        if (alive) setError(e.message);
      } finally {
        if (alive) setLoading(false);
      }
    };
    load();
    const t = setInterval(load, 4000); // poll while pipelines run
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);

  const total = calls.length;
  const converted = calls.filter((c) => c.verdict === "CONVERTED").length;
  const likely = calls.filter((c) => c.verdict === "LIKELY").length;
  const lost = calls.filter((c) => c.verdict === "LOST").length;
  const inflight = calls.filter(
    (c) => c.processing_status !== "done" && c.processing_status !== "failed",
  ).length;

  return (
    <div className="space-y-6">
      {health?.mock_mode && (
        <div className="rounded-md border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
          <strong>Mock mode.</strong> Set <code>OPENAI_API_KEY</code> in{" "}
          <code>backend/.env</code> for real transcription &amp; analysis.
        </div>
      )}
      {error && (
        <div className="rounded-md border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-900">
          {error}{" "}
          <span className="opacity-70">
            (is the backend running on{" "}
            {process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000"}?)
          </span>
        </div>
      )}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        <Stat label="Total calls" value={total} />
        <Stat label="🟢 Converted" value={converted} />
        <Stat label="🟡 Likely" value={likely} />
        <Stat label="🔴 Lost" value={lost} />
        <Stat label="⏳ Processing" value={inflight} />
      </div>

      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Recent calls</h2>
        <Link
          href="/upload"
          className="rounded-md bg-black px-3 py-1.5 text-sm font-medium text-white hover:bg-gray-800"
        >
          Upload recording
        </Link>
      </div>

      <div className="overflow-hidden rounded-lg border bg-white">
        <table className="min-w-full divide-y">
          <thead className="bg-gray-50 text-left text-xs font-medium uppercase text-gray-500">
            <tr>
              <th className="px-4 py-2">Status</th>
              <th className="px-4 py-2">Customer</th>
              <th className="px-4 py-2">Summary</th>
              <th className="px-4 py-2">Duration</th>
              <th className="px-4 py-2">When</th>
            </tr>
          </thead>
          <tbody className="divide-y text-sm">
            {loading && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-gray-500">
                  Loading…
                </td>
              </tr>
            )}
            {!loading && calls.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-gray-500">
                  No calls yet.{" "}
                  <Link href="/upload" className="text-blue-600 underline">
                    Upload your first recording
                  </Link>
                  .
                </td>
              </tr>
            )}
            {calls.map((c) => (
              <tr key={c.id} className="hover:bg-gray-50">
                <td className="px-4 py-3">
                  {c.processing_status !== "done" &&
                  c.processing_status !== "failed" ? (
                    <span className="text-xs text-gray-500">
                      {c.processing_status}…
                    </span>
                  ) : c.processing_status === "failed" ? (
                    <span className="text-xs text-red-600">failed</span>
                  ) : (
                    <StatusBadge verdict={c.verdict} color={c.verdict_color} />
                  )}
                </td>
                <td className="px-4 py-3 font-mono">
                  {c.customer_phone || "—"}
                </td>
                <td className="px-4 py-3">
                  <Link
                    href={`/calls/${c.id}`}
                    className="text-blue-700 hover:underline"
                  >
                    {c.summary?.slice(0, 110) || "View →"}
                  </Link>
                </td>
                <td className="px-4 py-3">{fmtDuration(c.duration_seconds)}</td>
                <td className="px-4 py-3 text-gray-500">
                  {fmtDate(c.created_at)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border bg-white px-4 py-3">
      <div className="text-xs text-gray-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold">{value}</div>
    </div>
  );
}
