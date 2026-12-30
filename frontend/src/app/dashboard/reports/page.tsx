"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, MessageCircle, Send } from "lucide-react";
import { apiDownloadBlob, apiFetch } from "@/lib/api";
import type { ClassSummaryRow, Student, WhatsAppLog } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/components/AuthProvider";

export default function ReportsPage() {
  const { user } = useAuth();
  const [students, setStudents] = useState<Student[]>([]);
  const [classRows, setClassRows] = useState<ClassSummaryRow[]>([]);
  const [waLogs, setWaLogs] = useState<WhatsAppLog[]>([]);
  const [manualShareUrl, setManualShareUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);

  const loadAll = useCallback(() => {
    apiFetch<Student[]>("/api/students?verification_status=approved").then(setStudents).catch((e) => setError(e.message));
    apiFetch<ClassSummaryRow[]>("/api/reports/class-summary").then(setClassRows).catch(() => {});
    apiFetch<WhatsAppLog[]>("/api/whatsapp/logs").then(setWaLogs).catch(() => {});
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const triggerDownload = async (path: string, filename: string) => {
    try {
      const blob = await apiDownloadBlob(path);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Download failed");
    }
  };

  const generatePdf = async (screeningId: number) => {
    setError(null);
    setInfo(null);
    try {
      await apiFetch(`/api/reports/generate/${screeningId}`, { method: "POST" });
      setInfo("PDF Health Report generated.");
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to generate PDF");
    }
  };

  const sendWhatsApp = async (
    student: Student,
    reportId: number,
    mode: "cloud_api" | "manual_fallback"
  ) => {
    setError(null);
    setInfo(null);
    setManualShareUrl(null);
    try {
      const res = await apiFetch<WhatsAppLog>("/api/whatsapp/send", {
        method: "POST",
        body: JSON.stringify({ student_id: student.id, report_id: reportId, mode }),
      });
      if (res.manual_share_url) {
        setManualShareUrl(res.manual_share_url);
        await triggerDownload(
          `/api/reports/${reportId}/download`,
          `${student.registration_number || student.id}_report.pdf`
        );
      }
      setInfo(
        res.status === "sent"
          ? "Report sent via WhatsApp Business Cloud API."
          : res.error_detail ||
              "PDF downloaded to your device. Click 'Open WhatsApp Chat' below and attach the downloaded PDF."
      );
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "WhatsApp dispatch failed");
    }
  };

  const canSendWa = user?.role === "admin";

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Reports, Exports &amp; WhatsApp</h1>
          <p className="text-sm text-slate-500">
            Confidential PDF reports are never exposed publicly. Delivered only after consent &amp; clinical review.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => triggerDownload("/api/reports/export/csv", "health_camp_records.csv")}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" />
            <span>Export CSV</span>
          </button>
          <button
            onClick={() => triggerDownload("/api/reports/export/excel", "health_camp_records.xlsx")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            <FileSpreadsheet className="h-4 w-4" />
            <span>Export Excel</span>
          </button>
        </div>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {info && <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-800">{info}</div>}

      {manualShareUrl && (
        <div className="flex flex-col items-start justify-between gap-3 rounded-2xl border border-sky-200 bg-sky-50 p-4 sm:flex-row sm:items-center">
          <div className="text-xs text-sky-900">
            <p className="font-bold">Manual WhatsApp Sharing Fallback Ready</p>
            <p>Download the student&apos;s PDF first, then open WhatsApp to attach and send it directly.</p>
          </div>
          <a
            href={manualShareUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
          >
            <MessageCircle className="h-4 w-4" />
            <span>Open WhatsApp Chat</span>
          </a>
        </div>
      )}

      {/* Class-wise Summary */}
      <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <h2 className="text-sm font-bold text-slate-900">Class-wise Screening Summary</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Class / Section</th>
                <th className="px-4 py-2.5">Verified</th>
                <th className="px-4 py-2.5">Screened</th>
                <th className="px-4 py-2.5">Pending</th>
                <th className="px-4 py-2.5">Reviewed</th>
                <th className="px-4 py-2.5">Follow-up</th>
                <th className="px-4 py-2.5">Reports</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {classRows.map((r) => (
                <tr key={`${r.class_name}-${r.section}`}>
                  <td className="px-4 py-2.5 font-semibold text-slate-900">
                    Class {r.class_name} - {r.section}
                  </td>
                  <td className="px-4 py-2.5">{r.total_verified}</td>
                  <td className="px-4 py-2.5">{r.screened_count}</td>
                  <td className="px-4 py-2.5">{r.pending_screening_count}</td>
                  <td className="px-4 py-2.5">{r.reviewed_count}</td>
                  <td className="px-4 py-2.5">{r.follow_up_count}</td>
                  <td className="px-4 py-2.5">{r.reports_count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Individual Student Reports */}
      <div className="space-y-3">
        <h2 className="text-sm font-bold text-slate-900">Individual PDF Reports &amp; Guardian Dispatch</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {students.map((s) => (
            <div key={s.id} className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="font-mono text-xs font-semibold text-teal-700">{s.registration_number}</p>
                  <h3 className="font-bold text-slate-900">{s.full_name}</h3>
                  <p className="text-xs text-slate-500">
                    Class {s.class_name}-{s.section} · Guardian: {s.guardian_name}
                  </p>
                </div>
                {s.latest_screening_id ? (
                  <StatusBadge value="approved" label="Screened" />
                ) : (
                  <StatusBadge value="pending" label="Not screened" />
                )}
              </div>

              <div className="mt-4 flex flex-wrap gap-2">
                {s.latest_screening_id && (
                  <button
                    onClick={() => generatePdf(s.latest_screening_id!)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    <span>{s.latest_report_id ? "Regenerate PDF" : "Generate PDF"}</span>
                  </button>
                )}

                {s.latest_report_id && (
                  <button
                    onClick={() =>
                      triggerDownload(
                        `/api/reports/${s.latest_report_id}/download`,
                        `${s.registration_number || s.id}_report.pdf`
                      )
                    }
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>Download PDF</span>
                  </button>
                )}

                {canSendWa && s.latest_report_id && (
                  <>
                    <button
                      onClick={() => sendWhatsApp(s, s.latest_report_id!, "cloud_api")}
                      className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                    >
                      <Send className="h-3.5 w-3.5" />
                      <span>Send Cloud API</span>
                    </button>
                    <button
                      onClick={() => sendWhatsApp(s, s.latest_report_id!, "manual_fallback")}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                    >
                      <MessageCircle className="h-3.5 w-3.5" />
                      <span>Manual Share</span>
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* WhatsApp Dispatch Logs */}
      {waLogs.length > 0 && (
        <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="border-b border-slate-100 px-5 py-3.5">
            <h2 className="text-sm font-bold text-slate-900">Recent WhatsApp Dispatch Logs</h2>
          </div>
          <div className="divide-y divide-slate-100 text-xs">
            {waLogs.slice(0, 10).map((l) => (
              <div key={l.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <span className="font-semibold text-slate-800">Student #{l.student_id}</span> · {l.recipient_masked} ·{" "}
                  <span className="text-slate-500">{l.delivery_mode}</span>
                </div>
                <StatusBadge value={l.status} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
