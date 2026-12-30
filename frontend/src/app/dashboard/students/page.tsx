"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, QrCode, Search, ShieldAlert, X } from "lucide-react";
import { apiDownloadBlob, apiFetch } from "@/lib/api";
import type { Student } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/components/AuthProvider";

export default function StudentsDirectoryPage() {
  const { user } = useAuth();
  const [students, setStudents] = useState<Student[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [classFilter, setClassFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [showManualModal, setShowManualModal] = useState(false);
  const [qrModal, setQrModal] = useState<{ student: Student; url: string } | null>(null);

  const [form, setForm] = useState({
    participant_type: "student",
    student_id_code: "",
    full_name: "",
    age_years: "10",
    sex: "female",
    class_name: "",
    section: "",
    guardian_name: "",
    guardian_whatsapp: "",
    consent_given: true,
    whatsapp_verified: true,
    auto_approve: true,
  });

  const loadStudents = useCallback(() => {
    const params = new URLSearchParams();
    if (search.trim()) params.set("search", search.trim());
    if (statusFilter) params.set("verification_status", statusFilter);
    if (classFilter.trim()) params.set("class_name", classFilter.trim());
    apiFetch<Student[]>(`/api/students?${params.toString()}`)
      .then(setStudents)
      .catch((e) => setError(e.message));
  }, [search, statusFilter, classFilter]);

  useEffect(() => {
    loadStudents();
  }, [loadStudents]);

  const handleManualCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const isTeacher = form.participant_type === "teacher";
      await apiFetch("/api/students/manual", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          section: isTeacher ? "Staff" : form.section,
          guardian_name: isTeacher ? form.full_name : form.guardian_name,
          age_years: Number(form.age_years),
        }),
      });
      setShowManualModal(false);
      setForm({
        participant_type: "student",
        student_id_code: "",
        full_name: "",
        age_years: "10",
        sex: "female",
        class_name: "",
        section: "",
        guardian_name: "",
        guardian_whatsapp: "",
        consent_given: true,
        whatsapp_verified: true,
        auto_approve: true,
      });
      loadStudents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register student");
    }
  };

  const openQrBadge = async (student: Student) => {
    try {
      const blob = await apiDownloadBlob(`/api/students/${student.id}/qr-code`);
      const url = URL.createObjectURL(blob);
      setQrModal({ student, url });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load QR badge");
    }
  };

  const toggleConsentWithdraw = async (student: Student) => {
    try {
      await apiFetch(`/api/students/${student.id}/consent`, {
        method: "PATCH",
        body: JSON.stringify({
          consent_given: student.consent_withdrawn,
          consent_withdrawn: !student.consent_withdrawn,
          consent_notes: student.consent_withdrawn ? "Consent restored by staff" : "Consent withdrawn by guardian",
        }),
      });
      loadStudents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update consent");
    }
  };

  const canRegister = user?.role === "admin";
  const canManageConsent = user?.role === "admin";

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Student Directory</h1>
          <p className="text-sm text-slate-500">Search, filter, register walk-ins, and manage consent &amp; QR badges.</p>
        </div>
        {canRegister && (
          <button
            onClick={() => setShowManualModal(true)}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-teal-700"
          >
            <Plus className="h-4 w-4" />
            <span>Manual Registration</span>
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      )}

      {/* Search & Filters */}
      <div className="grid gap-3 rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200 sm:grid-cols-4">
        <div className="relative sm:col-span-2">
          <Search className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search name, Student ID, Reg No..."
            className="w-full rounded-xl border border-slate-200 py-2 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="approved">Approved</option>
          <option value="pending">Pending</option>
          <option value="rejected">Rejected</option>
        </select>
        <input
          value={classFilter}
          onChange={(e) => setClassFilter(e.target.value)}
          placeholder="Filter Class (e.g. 6)"
          className="rounded-xl border border-slate-200 px-3 py-2 text-sm"
        />
      </div>

      {/* Responsive Student Cards / List */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {students.map((s) => (
          <div key={s.id} className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-mono text-xs font-semibold text-teal-700">
                  {s.registration_number || "Unassigned"}
                </p>
                <h3 className="font-bold text-slate-900">{s.full_name}</h3>
                <p className="text-xs text-slate-500">
                  ID: {s.student_id_code} · Class {s.class_name}-{s.section} · {s.age_years}y
                </p>
              </div>
              <StatusBadge value={s.verification_status} />
            </div>

            <div className="mt-3 space-y-1 text-xs text-slate-600">
              <p>Guardian: {s.guardian_name}</p>
              <p>
                WhatsApp: {s.guardian_whatsapp}{" "}
                <span className={s.whatsapp_verified ? "text-emerald-600" : "text-amber-600"}>
                  ({s.whatsapp_verified ? "Verified" : "Unverified"})
                </span>
              </p>
              <p>
                Consent:{" "}
                {s.consent_withdrawn ? (
                  <span className="font-semibold text-rose-600">Withdrawn</span>
                ) : s.consent_given ? (
                  <span className="font-semibold text-emerald-600">Active</span>
                ) : (
                  <span className="text-amber-600">Missing</span>
                )}
              </p>
            </div>

            <div className="mt-4 flex flex-wrap gap-2">
              {s.verification_status === "approved" && (
                <button
                  onClick={() => openQrBadge(s)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <QrCode className="h-3.5 w-3.5" />
                  <span>QR Badge</span>
                </button>
              )}
              {canManageConsent && (
                <button
                  onClick={() => toggleConsentWithdraw(s)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <ShieldAlert className="h-3.5 w-3.5" />
                  <span>{s.consent_withdrawn ? "Restore Consent" : "Withdraw Consent"}</span>
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Manual Registration Modal */}
      {showManualModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold text-slate-900">Manual Student Registration</h2>
              <button onClick={() => setShowManualModal(false)} className="rounded-lg p-1 text-slate-400 hover:bg-slate-100">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleManualCreate} className="mt-4 space-y-3">
              <select
                value={form.participant_type}
                onChange={(e) => {
                  const nextType = e.target.value;
                  setForm({
                    ...form,
                    participant_type: nextType,
                    age_years: nextType === "teacher" && Number(form.age_years) < 18 ? "30" : form.age_years,
                  });
                }}
                className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="student">Student</option>
                <option value="teacher">Teacher</option>
              </select>
              <input
                required
                placeholder={form.participant_type === "teacher" ? "Teacher / Employee ID *" : "School Student ID *"}
                value={form.student_id_code}
                onChange={(e) => setForm({ ...form, student_id_code: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                required
                placeholder={form.participant_type === "teacher" ? "Teacher Full Name *" : "Student Full Name *"}
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  type="number"
                  min={form.participant_type === "teacher" ? 18 : 3}
                  max={100}
                  placeholder="Age *"
                  value={form.age_years}
                  onChange={(e) => setForm({ ...form, age_years: e.target.value })}
                  className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                <select
                  value={form.sex}
                  onChange={(e) => setForm({ ...form, sex: e.target.value })}
                  className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className={form.participant_type === "teacher" ? "" : "grid grid-cols-2 gap-3"}>
                <input
                  required
                  placeholder={form.participant_type === "teacher" ? "Department / Subject *" : "Class *"}
                  value={form.class_name}
                  onChange={(e) => setForm({ ...form, class_name: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
                {form.participant_type !== "teacher" && (
                  <input
                    required
                    placeholder="Section *"
                    value={form.section}
                    onChange={(e) => setForm({ ...form, section: e.target.value })}
                    className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
                  />
                )}
              </div>
              {form.participant_type !== "teacher" && (
                <input
                  required
                  placeholder="Guardian Full Name *"
                  value={form.guardian_name}
                  onChange={(e) => setForm({ ...form, guardian_name: e.target.value })}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              )}
              <input
                required
                placeholder={form.participant_type === "teacher" ? "Teacher WhatsApp (+91...) *" : "Guardian WhatsApp (+91...) *"}
                value={form.guardian_whatsapp}
                onChange={(e) => setForm({ ...form, guardian_whatsapp: e.target.value })}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <label className="flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={form.consent_given}
                  onChange={(e) => setForm({ ...form, consent_given: e.target.checked })}
                />
                <span>{form.participant_type === "teacher" ? "Teacher consent confirmed" : "Guardian consent confirmed"}</span>
              </label>
              <button
                type="submit"
                className="w-full rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700"
              >
                Save Student Registration
              </button>
            </form>
          </div>
        </div>
      )}

      {/* QR Badge Modal */}
      {qrModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-sm rounded-2xl bg-white p-6 text-center shadow-xl">
            <h2 className="text-lg font-bold text-slate-900">{qrModal.student.full_name}</h2>
            <p className="font-mono text-sm font-semibold text-teal-700">{qrModal.student.registration_number}</p>
            <img src={qrModal.url} alt="Student Camp QR Badge" className="mx-auto my-4 h-48 w-48 rounded-xl border p-2" />
            <p className="text-xs text-slate-500">
              Contains only an opaque camp token. No medical records or PII are exposed in this QR code.
            </p>
            <button
              onClick={() => {
                URL.revokeObjectURL(qrModal.url);
                setQrModal(null);
              }}
              className="mt-4 w-full rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
            >
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
