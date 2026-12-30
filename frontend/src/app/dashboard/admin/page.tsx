"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Ban, Database, Eye, Lock, Printer, QrCode, RefreshCw, ShieldCheck, Trash2 } from "lucide-react";
import { apiDownloadBlob, apiFetch } from "@/lib/api";
import type { AuditLog, BackupInfo, CampSettings, User } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/components/AuthProvider";

interface ReportTokenItem {
  id: number;
  student_id: number;
  student_name: string;
  registration_number?: string | null;
  class_name: string;
  section: string;
  status: string;
  is_revoked: boolean;
  expires_at: string;
  access_count: number;
  last_accessed_at?: string | null;
  report_access_url: string;
}

interface AccessEventItem {
  id: number;
  student_id: number;
  event_type: string;
  ip_address?: string | null;
  details?: string | null;
  created_at: string;
}

export default function AdminPage() {
  const { user } = useAuth();
  const [settings, setSettings] = useState<CampSettings | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [backups, setBackups] = useState<BackupInfo[]>([]);
  const [reportTokens, setReportTokens] = useState<ReportTokenItem[]>([]);
  const [accessEvents, setAccessEvents] = useState<AccessEventItem[]>([]);
  const [printCard, setPrintCard] = useState<{ item: ReportTokenItem; qrUrl: string } | null>(null);
  const [campQrUrl, setCampQrUrl] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(() => {
    apiFetch<CampSettings>("/api/admin/settings").then(setSettings).catch(() => {});
    apiFetch<AuditLog[]>("/api/audit?limit=40").then(setLogs).catch(() => {});
    apiFetch<ReportTokenItem[]>("/api/report-tokens").then(setReportTokens).catch(() => {});
    apiFetch<AccessEventItem[]>("/api/report-tokens/events").then(setAccessEvents).catch(() => {});
    if (user?.role === "admin") {
      apiFetch<User[]>("/api/admin/users").then(setUsers).catch(() => {});
      apiFetch<BackupInfo[]>("/api/admin/backups").then(setBackups).catch(() => {});
    }
  }, [user]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const regUrl = `${window.location.origin}/register`;
      apiDownloadBlob(`/api/admin/camp-qr?register_url=${encodeURIComponent(regUrl)}`)
        .then((blob) => setCampQrUrl(URL.createObjectURL(blob)))
        .catch(() => {});
    }
  }, []);

  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setError(null);
    setMessage(null);
    try {
      const updated = await apiFetch<CampSettings>("/api/admin/settings", {
        method: "PATCH",
        body: JSON.stringify({
          school_name: settings.school_name,
          camp_name: settings.camp_name,
          public_registration_open: settings.public_registration_open,
          retention_days: Number(settings.retention_days),
          medical_disclaimer: settings.medical_disclaimer,
        }),
      });
      setSettings(updated);
      setMessage("Camp settings & retention policy saved.");
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    }
  };

  const createBackup = async () => {
    setError(null);
    setMessage(null);
    try {
      const bk = await apiFetch<BackupInfo>("/api/admin/backups", { method: "POST" });
      setMessage(`Encrypted backup created: ${bk.filename}`);
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Backup failed");
    }
  };

  const runRetention = async () => {
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{ anonymized_count: number }>("/api/admin/retention/run", { method: "POST" });
      setMessage(`Data retention applied. Anonymized ${res.anonymized_count} expired records.`);
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Retention run failed");
    }
  };

  const openPrintCard = async (item: ReportTokenItem) => {
    try {
      const blob = await apiDownloadBlob(`/api/report-tokens/${item.id}/qr`);
      setPrintCard({ item, qrUrl: URL.createObjectURL(blob) });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load report QR");
    }
  };

  const revokeToken = async (tokenId: number) => {
    setError(null);
    setMessage(null);
    try {
      await apiFetch(`/api/report-tokens/${tokenId}/revoke`, { method: "POST" });
      setMessage("Report access QR token revoked.");
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Revoke failed");
    }
  };

  const regenerateToken = async (studentId: number) => {
    setError(null);
    setMessage(null);
    try {
      await apiFetch(`/api/report-tokens/regenerate/${studentId}`, { method: "POST" });
      setMessage("New cryptographically random report access QR token issued.");
      loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Regenerate failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Administration, Privacy &amp; Backups</h1>
        <p className="text-sm text-slate-500">Camp QR poster, retention policy, encrypted backups, and audit logs.</p>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {message && <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-800">{message}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Public Camp QR Poster */}
        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center gap-2">
            <QrCode className="h-5 w-5 text-teal-600" />
            <h2 className="font-bold text-slate-900">Public Camp Registration QR</h2>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Print or display this QR code at the school gate for parents/students to self-register into the pending queue.
          </p>
          {campQrUrl && (
            <img src={campQrUrl} alt="Public Camp QR" className="mx-auto my-4 h-44 w-44 rounded-xl border p-2" />
          )}
        </div>

        {/* Camp Settings & Data Retention */}
        {settings && (
          <form onSubmit={saveSettings} className="space-y-3 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-teal-600" />
              <h2 className="font-bold text-slate-900">Camp Settings &amp; Data Retention</h2>
            </div>
            <input
              value={settings.school_name}
              disabled={user?.role !== "admin"}
              onChange={(e) => setSettings({ ...settings, school_name: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
            />
            <input
              value={settings.camp_name}
              disabled={user?.role !== "admin"}
              onChange={(e) => setSettings({ ...settings, camp_name: e.target.value })}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
            />
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-600">Retention Days</label>
                <input
                  type="number"
                  min={1}
                  max={3650}
                  disabled={user?.role !== "admin"}
                  value={settings.retention_days}
                  onChange={(e) => setSettings({ ...settings, retention_days: Number(e.target.value) })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm disabled:bg-slate-50"
                />
              </div>
              <label className="mt-5 flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  disabled={user?.role !== "admin"}
                  checked={settings.public_registration_open}
                  onChange={(e) => setSettings({ ...settings, public_registration_open: e.target.checked })}
                />
                <span>Public QR Registration Open</span>
              </label>
            </div>
            {user?.role === "admin" && (
              <div className="flex gap-2 pt-2">
                <button
                  type="submit"
                  className="flex-1 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  Save Settings
                </button>
                <button
                  type="button"
                  onClick={runRetention}
                  className="inline-flex items-center gap-1 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  <span>Run Retention</span>
                </button>
              </div>
            )}
          </form>
        )}
      </div>

      {/* Encrypted Backups (Admin Only) */}
      {user?.role === "admin" && (
        <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Database className="h-5 w-5 text-teal-600" />
              <h2 className="font-bold text-slate-900">Encrypted Backups (Fernet AES)</h2>
            </div>
            <button
              onClick={createBackup}
              className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-700"
            >
              <Lock className="h-3.5 w-3.5" />
              <span>Create Encrypted Backup</span>
            </button>
          </div>
          <div className="mt-3 divide-y divide-slate-100 text-xs">
            {backups.length === 0 ? (
              <p className="py-3 text-slate-500">No backups created yet.</p>
            ) : (
              backups.map((b) => (
                <div key={b.filename} className="flex items-center justify-between py-2.5">
                  <span className="font-mono font-medium text-slate-800">{b.filename}</span>
                  <span className="text-slate-500">{b.size_bytes} bytes · Encrypted</span>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Staff Users (Admin Only) */}
      {user?.role === "admin" && users.length > 0 && (
        <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="border-b border-slate-100 px-5 py-3.5">
            <h2 className="text-sm font-bold text-slate-900">Registered Staff Accounts</h2>
          </div>
          <div className="divide-y divide-slate-100 text-xs">
            {users.map((u) => (
              <div key={u.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <span className="font-semibold text-slate-900">{u.full_name}</span> ({u.username})
                  {u.qualification && <span className="text-slate-500"> · {u.qualification}</span>}
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-medium capitalize text-slate-700">
                  {u.role.replace("_", " ")}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Report-Access QR Tokens & Printable Health Cards */}
      <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Printer className="h-5 w-5 text-teal-600" />
            <div>
              <h2 className="font-bold text-slate-900">Report-Access QR Tokens &amp; Printable Health Cards</h2>
              <p className="text-xs text-slate-500">
                Auto-issued on clinical review. QR encodes only an opaque HTTPS URL requiring guardian OTP verification.
              </p>
            </div>
          </div>
        </div>
        <div className="mt-4 divide-y divide-slate-100 text-xs">
          {reportTokens.length === 0 ? (
            <p className="py-3 text-slate-500">No reviewed student report tokens issued yet.</p>
          ) : (
            reportTokens.map((t) => (
              <div key={t.id} className="flex flex-col justify-between gap-3 py-3 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{t.student_name}</span>
                    <span className="font-mono text-teal-700">{t.registration_number}</span>
                    <StatusBadge value={t.status === "active" ? "approved" : "rejected"} label={t.status} />
                  </div>
                  <p className="mt-0.5 text-slate-500">
                    Class {t.class_name}-{t.section} · Accesses: {t.access_count} · Expires:{" "}
                    {new Date(t.expires_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {t.status === "active" && (
                    <button
                      onClick={() => openPrintCard(t)}
                      className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 font-semibold text-white hover:bg-slate-800"
                    >
                      <Printer className="h-3.5 w-3.5" />
                      <span>Health Card</span>
                    </button>
                  )}
                  <button
                    onClick={() => regenerateToken(t.student_id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    <span>Regenerate</span>
                  </button>
                  {!t.is_revoked && (
                    <button
                      onClick={() => revokeToken(t.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-2.5 py-1.5 font-semibold text-rose-700 hover:bg-rose-50"
                    >
                      <Ban className="h-3.5 w-3.5" />
                      <span>Revoke</span>
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Parent Report Access Monitoring */}
      {accessEvents.length > 0 && (
        <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3.5">
            <Eye className="h-4 w-4 text-teal-600" />
            <h2 className="text-sm font-bold text-slate-900">Parent Report Access Monitoring</h2>
          </div>
          <div className="divide-y divide-slate-100 text-xs">
            {accessEvents.slice(0, 15).map((ev) => (
              <div key={ev.id} className="flex flex-col justify-between gap-1 px-5 py-2.5 sm:flex-row sm:items-center">
                <div>
                  <span className="font-mono font-semibold text-slate-900">{ev.event_type}</span> · Student #
                  {ev.student_id} · <span className="text-slate-500">IP: {ev.ip_address || "unknown"}</span>
                  {ev.details && <span className="block text-slate-500">{ev.details}</span>}
                </div>
                <span className="shrink-0 text-slate-400">{new Date(ev.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Printable Health Card Modal */}
      {printCard && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 text-center shadow-xl">
            <div className="rounded-xl border-2 border-slate-900 p-4">
              <p className="text-[11px] font-bold uppercase tracking-wider text-teal-700">
                {settings?.school_name || "School Health Camp"}
              </p>
              <h3 className="mt-1 text-base font-bold text-slate-900">{printCard.item.student_name}</h3>
              <p className="text-xs text-slate-600">
                {printCard.item.registration_number} · Class {printCard.item.class_name}-{printCard.item.section}
              </p>
              <img src={printCard.qrUrl} alt="Parent Report Access QR" className="mx-auto my-3 h-40 w-40" />
              <p className="text-[11px] text-slate-500">
                Scan to open the Parent Health Report Portal. Guardian mobile OTP verification is required.
              </p>
            </div>
            <div className="mt-4 flex gap-2 print:hidden">
              <button
                onClick={() => window.print()}
                className="flex-1 rounded-xl bg-teal-600 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-700"
              >
                Print Health Card
              </button>
              <button
                onClick={() => {
                  URL.revokeObjectURL(printCard.qrUrl);
                  setPrintCard(null);
                }}
                className="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Audit Logs */}
      <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <h2 className="text-sm font-bold text-slate-900">Security &amp; Compliance Audit Logs</h2>
        </div>
        <div className="divide-y divide-slate-100 text-xs">
          {logs.map((l) => (
            <div key={l.id} className="flex flex-col justify-between gap-1 px-5 py-2.5 sm:flex-row sm:items-center">
              <div>
                <span className="font-mono font-semibold text-slate-900">{l.action}</span> ·{" "}
                <span className="text-slate-600">{l.actor_username}</span> ({l.actor_role})
                {l.details && <span className="block text-slate-500">{l.details}</span>}
              </div>
              <span className="shrink-0 text-slate-400">{new Date(l.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
