"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

export default function UploadPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [phone, setPhone] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const fd = new FormData();
      fd.append("audio", file);
      if (phone) fd.append("customer_phone", phone);
      const call = await api.uploadCall(fd);
      router.push(`/calls/${call.id}`);
    } catch (e: any) {
      setError(e.message);
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="mb-4 text-xl font-semibold">Upload a call recording</h1>
      <p className="mb-6 text-sm text-gray-600">
        Drop in any call audio (mp3, wav, m4a, opus). The system will transcribe
        it, summarize what happened, flag suspicious caller behavior, and decide
        whether the lead was{" "}
        <span className="font-medium text-green-700">converted</span>,{" "}
        <span className="font-medium text-yellow-700">likely</span>, or{" "}
        <span className="font-medium text-red-700">lost</span>.
      </p>

      <form onSubmit={onSubmit} className="space-y-5 rounded-lg border bg-white p-5">
        <div>
          <label className="mb-1 block text-sm font-medium">Audio file</label>
          <input
            type="file"
            accept="audio/*,.opus,.m4a,.webm,.mp4"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            required
            className="block w-full text-sm file:mr-3 file:rounded-md file:border-0 file:bg-black file:px-3 file:py-2 file:text-sm file:text-white hover:file:bg-gray-800"
          />
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium">
            Customer phone <span className="font-normal text-gray-500">(optional)</span>
          </label>
          <input
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+91 98xxxxxxxx"
            className="w-full rounded-md border px-3 py-2 text-sm"
          />
        </div>

        {error && (
          <div className="rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={!file || busy}
          className="w-full rounded-md bg-black px-3 py-2 text-sm font-medium text-white hover:bg-gray-800 disabled:opacity-50"
        >
          {busy ? "Uploading…" : "Upload & analyze"}
        </button>
      </form>
    </div>
  );
}
