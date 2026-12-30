"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { Student } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";

export default function VerificationQueuePage() {
  const [pending, setPending] = useState<Student[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [whatsappChecks, setWhatsappChecks] = useState<Record<number, boolean>>({});

  const loadQueue = useCallback(() => {
    setLoading(true);
    apiFetch<Student[]>("/api/students?verification_status=pending")
      .then((rows) => {
        setPending(rows);
        const init: Record<number, boolean> = {};
        rows.forEach((r) => {
          init[r.id] = true;
        });
        setWhatsappChecks(init);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  const handleDecision = async (studentId: number, approved: boolean) => {
    setError(null);
    try {
      await apiFetch(`/api/students/${studentId}/verify`, {
        method: "POST",
        body: JSON.stringify({
          approved,
          whatsapp_verified: whatsappChecks[studentId] ?? true,
          rejection_reason: approved ? null : "Rejected during staff verification",
        }),
      });
      loadQueue();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed");
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Pending Verification Queue</h1>
        <p className="text-sm text-slate-500">
          QR self-registrations must be verified by a Teacher or Admin before becoming active camp records.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      )}

      {loading ? (
        <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500 ring-1 ring-slate-200">
          Loading pending queue...
        </div>
      ) : pending.length === 0 ? (
        <div className="rounded-2xl bg-white p-8 text-center text-sm text-slate-500 ring-1 ring-slate-200">
          No pending registrations in the queue.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {pending.map((s) => (
            <div key={s.id} className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="font-bold text-slate-900">{s.full_name}</h2>
                  <p className="text-xs text-slate-500">
                    ID: {s.student_id_code} · Class {s.class_name}-{s.section} · {s.age_years}y ({s.sex})
                  </p>
                </div>
                <StatusBadge value={s.registration_mode} />
              </div>

              <div className="mt-3 rounded-xl bg-slate-50 p-3 text-xs text-slate-700">
                <p>
                  <span className="font-semibold">Guardian:</span> {s.guardian_name}
                </p>
                <p className="mt-0.5">
                  <span className="font-semibold">WhatsApp:</span> {s.guardian_whatsapp}
                </p>
                <p className="mt-0.5">
                  <span className="font-semibold">Consent:</span> {s.consent_given ? "Granted" : "Not granted"}
                </p>
              </div>

              <label className="mt-3 flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={whatsappChecks[s.id] ?? true}
                  onChange={(e) => setWhatsappChecks({ ...whatsappChecks, [s.id]: e.target.checked })}
                  className="h-4 w-4 rounded border-slate-300 text-teal-600"
                />
                <span>Mark guardian WhatsApp number as verified</span>
              </label>

              <div className="mt-4 flex gap-2">
                <button
                  onClick={() => handleDecision(s.id, true)}
                  className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-teal-600 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-700"
                >
                  <Check className="h-4 w-4" />
                  <span>Approve &amp; Issue QR</span>
                </button>
                <button
                  onClick={() => handleDecision(s.id, false)}
                  className="flex items-center justify-center gap-1 rounded-xl border border-rose-200 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                >
                  <X className="h-4 w-4" />
                  <span>Reject</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
