export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type Verdict = "CONVERTED" | "LIKELY" | "LOST" | "UNCLEAR";
export type VerdictColor = "green" | "yellow" | "red" | "gray";

export interface CallSummary {
  id: number;
  customer_phone: string | null;
  caller_id: number | null;
  lead_id: number | null;
  summary: string | null;
  verdict: Verdict | null;
  verdict_color: VerdictColor | null;
  confidence: number | null;
  duration_seconds: number | null;
  processing_status: "pending" | "transcribing" | "analyzing" | "done" | "failed";
  created_at: string;
}

export interface CallDetail extends CallSummary {
  transcript: string | null;
  customer_key_statements: string[] | null;
  caller_promises: string[] | null;
  red_flags: string[] | null;
  next_action: string | null;
  language_detected: string | null;
  owner_override_verdict: Verdict | null;
  error: string | null;
}

export interface Health {
  status: string;
  mock_mode: boolean;
}

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      ...(init?.headers || {}),
      ...(init?.body && !(init.body instanceof FormData)
        ? { "Content-Type": "application/json" }
        : {}),
    },
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  health: () => jsonFetch<Health>("/api/health"),
  listCalls: () => jsonFetch<CallSummary[]>("/api/calls"),
  getCall: (id: number) => jsonFetch<CallDetail>(`/api/calls/${id}`),
  uploadCall: (form: FormData) =>
    jsonFetch<CallDetail>("/api/calls/upload", { method: "POST", body: form }),
  overrideVerdict: (id: number, verdict: Verdict) =>
    jsonFetch<CallDetail>(`/api/calls/${id}/verdict`, {
      method: "PATCH",
      body: JSON.stringify({ verdict }),
    }),
  audioUrl: (id: number) => `${API_BASE}/api/calls/${id}/audio`,
};
