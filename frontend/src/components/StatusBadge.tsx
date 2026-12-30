import React from "react";

const STYLES: Record<string, string> = {
  approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  reviewed: "bg-emerald-50 text-emerald-700 border-emerald-200",
  sent: "bg-emerald-50 text-emerald-700 border-emerald-200",
  pending: "bg-amber-50 text-amber-700 border-amber-200",
  pending_review: "bg-amber-50 text-amber-700 border-amber-200",
  manual_fallback: "bg-sky-50 text-sky-700 border-sky-200",
  follow_up_recommended: "bg-orange-50 text-orange-700 border-orange-200",
  rejected: "bg-rose-50 text-rose-700 border-rose-200",
  failed: "bg-rose-50 text-rose-700 border-rose-200",
  qr_self: "bg-indigo-50 text-indigo-700 border-indigo-200",
  manual: "bg-slate-100 text-slate-700 border-slate-200",
};

export function StatusBadge({ value, label }: { value: string; label?: string }) {
  const cls = STYLES[value] || "bg-slate-100 text-slate-700 border-slate-200";
  const text = label || value.replace(/_/g, " ");
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${cls}`}>
      {text}
    </span>
  );
}
