import type { VerdictColor, Verdict } from "@/lib/api";

const COLOR_CLASSES: Record<VerdictColor, string> = {
  green: "bg-green-100 text-green-800 ring-green-300",
  yellow: "bg-yellow-100 text-yellow-800 ring-yellow-300",
  red: "bg-red-100 text-red-800 ring-red-300",
  gray: "bg-gray-100 text-gray-700 ring-gray-300",
};

const DOT: Record<VerdictColor, string> = {
  green: "bg-green-500",
  yellow: "bg-yellow-500",
  red: "bg-red-500",
  gray: "bg-gray-400",
};

const LABELS: Record<Verdict, string> = {
  CONVERTED: "Converted",
  LIKELY: "Likely",
  LOST: "Lost",
  UNCLEAR: "Unclear",
};

export default function StatusBadge({
  verdict,
  color,
}: {
  verdict: Verdict | null;
  color: VerdictColor | null;
}) {
  const c = color ?? "gray";
  const label = verdict ? LABELS[verdict] : "Pending";
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1 ring-inset ${COLOR_CLASSES[c]}`}
    >
      <span className={`h-2 w-2 rounded-full ${DOT[c]}`} />
      {label}
    </span>
  );
}
