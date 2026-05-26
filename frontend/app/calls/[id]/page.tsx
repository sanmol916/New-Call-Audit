"use client";

import { useEffect, useState } from "react";
import { api, CallDetail, Verdict } from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";

const VERDICTS: Verdict[] = ["CONVERTED", "LIKELY", "LOST", "UNCLEAR"];

export default function CallPage({ params }: { params: { id: string } }) {
  const id = Number(params.id);
  const [call, setCall] = useState<CallDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const c = await api.getCall(id);
        if (!alive) return;
        setCall(c);
        setError(null);
      } catch (e: any) {
        if (alive) setError(e.message);
      }
    };
    tick();
    const t = setInterval(tick, 2500);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [id]);

  if (error) return <div className="text-sm text-red-700">{error}</div>;
  if (!call) return <div className="text-sm text-gray-500">Loading…</div>;

  const inflight =
    call.processing_status !== "done" && call.processing_status !== "failed";

  const override = async (v: Verdict) => {
    const updated = await api.overrideVerdict(id, v);
    setCall(updated);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="text-xs uppercase tracking-wide text-gray-500">
            Call #{call.id} · {call.customer_phone || "no phone"}
          </div>
          <div className="mt-1 flex items-center gap-3">
            {inflight ? (
              <span className="rounded-full bg-blue-50 px-3 py-1 text-xs text-blue-800 ring-1 ring-blue-300">
                {call.processing_status}…
              </span>
            ) : call.processing_status === "failed" ? (
              <span className="rounded-full bg-red-50 px-3 py-1 text-xs text-red-800 ring-1 ring-red-300">
                pipeline failed
              </span>
            ) : (
              <StatusBadge verdict={call.verdict} color={call.verdict_color} />
            )}
            {call.confidence != null && (
              <span className="text-xs text-gray-500">
                confidence {Math.round((call.confidence ?? 0) * 100)}%
              </span>
            )}
            {call.language_detected && (
              <span className="text-xs text-gray-500">
                · {call.language_detected}
              </span>
            )}
          </div>
        </div>
        <audio controls src={api.audioUrl(call.id)} className="h-10" />
      </div>

      {call.error && (
        <div className="rounded-md border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-900">
          {call.error}
        </div>
      )}

      {call.summary && (
        <Section title="Summary">
          <p className="text-sm leading-relaxed">{call.summary}</p>
        </Section>
      )}

      {call.red_flags && call.red_flags.length > 0 && (
        <Section title="🚩 Red flags" tone="red">
          <ul className="list-disc space-y-1 pl-5 text-sm text-red-900">
            {call.red_flags.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
        </Section>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <Section title="What the customer said">
          <BulletList items={call.customer_key_statements} />
        </Section>
        <Section title="Promises made by the caller">
          <BulletList items={call.caller_promises} />
        </Section>
      </div>

      {call.next_action && (
        <Section title="Next action">
          <p className="text-sm">{call.next_action}</p>
        </Section>
      )}

      {!inflight && (
        <Section title="Override verdict">
          <div className="flex flex-wrap gap-2">
            {VERDICTS.map((v) => (
              <button
                key={v}
                onClick={() => override(v)}
                className={`rounded-md border px-3 py-1.5 text-xs font-medium hover:bg-gray-100 ${
                  call.verdict === v ? "ring-2 ring-black" : ""
                }`}
              >
                {v}
              </button>
            ))}
          </div>
          {call.owner_override_verdict && (
            <p className="mt-2 text-xs text-gray-500">
              Owner overrode AI verdict to{" "}
              <span className="font-medium">{call.owner_override_verdict}</span>.
            </p>
          )}
        </Section>
      )}

      {call.transcript && (
        <Section title="Full transcript">
          <pre className="whitespace-pre-wrap rounded-md bg-gray-50 p-4 text-sm leading-relaxed">
            {call.transcript}
          </pre>
        </Section>
      )}
    </div>
  );
}

function Section({
  title,
  children,
  tone,
}: {
  title: string;
  children: React.ReactNode;
  tone?: "red";
}) {
  const ring =
    tone === "red"
      ? "border-red-300 bg-red-50"
      : "border-gray-200 bg-white";
  return (
    <section className={`rounded-lg border p-4 ${ring}`}>
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-gray-700">
        {title}
      </h2>
      {children}
    </section>
  );
}

function BulletList({ items }: { items: string[] | null }) {
  if (!items || items.length === 0) {
    return <p className="text-sm text-gray-500">—</p>;
  }
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm">
      {items.map((s, i) => (
        <li key={i}>{s}</li>
      ))}
    </ul>
  );
}
