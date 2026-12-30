"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, HeartPulse, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";

interface CampInfo {
  school_name: string;
  camp_name: string;
  camp_code: string;
  public_registration_open: boolean;
}

export default function PublicRegisterPage() {
  const [camp, setCamp] = useState<CampInfo | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successRef, setSuccessRef] = useState<string | null>(null);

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
    consent_given: false,
  });

  useEffect(() => {
    apiFetch<CampInfo>("/api/public/camp-info")
      .then(setCamp)
      .catch(() => setCamp(null));
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const isTeacher = form.participant_type === "teacher";
      const res = await apiFetch<{ reference_code: string }>("/api/public/register", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          section: isTeacher ? "Staff" : form.section,
          guardian_name: isTeacher ? form.full_name : form.guardian_name,
          age_years: Number(form.age_years),
        }),
      });
      setSuccessRef(res.reference_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit registration");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-6 sm:py-10">
      <div className="mx-auto max-w-lg">
        <div className="mb-6 flex items-center justify-between">
          <Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold text-slate-600 hover:text-slate-900">
            <HeartPulse className="h-5 w-5 text-teal-600" />
            <span>Health Camp Portal</span>
          </Link>
          <Link href="/login" className="text-xs font-medium text-teal-700 hover:underline">
            Staff Login
          </Link>
        </div>

        <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="bg-slate-900 px-6 py-5 text-white">
            <p className="text-xs font-semibold uppercase tracking-wider text-teal-300">
              {camp?.school_name || "School Health Camp"}
            </p>
            <h1 className="mt-1 text-xl font-bold">{camp?.camp_name || "QR Self-Registration"}</h1>
            <p className="mt-1 text-xs text-slate-300">
              Submissions enter a staff verification queue and are not active health records until approved.
            </p>
          </div>

          {successRef ? (
            <div className="p-6 text-center">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-emerald-50 text-emerald-600">
                <CheckCircle2 className="h-8 w-8" />
              </div>
              <h2 className="mt-4 text-lg font-bold text-slate-900">Registration Queued for Verification</h2>
              <p className="mt-2 text-sm text-slate-600">
                Your submission has been received. A teacher or camp administrator will verify your student ID and
                issue an official camp registration number.
              </p>
              <div className="mt-4 rounded-xl bg-slate-100 px-4 py-3">
                <p className="text-xs uppercase tracking-wide text-slate-500">Queue Reference</p>
                <p className="mt-0.5 font-mono text-lg font-bold text-slate-900">{successRef}</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setSuccessRef(null);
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
                    consent_given: false,
                  });
                }}
                className="mt-6 w-full rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white hover:bg-slate-800"
              >
                Register Another Student
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4 p-6">
              {camp && !camp.public_registration_open && (
                <div className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
                  Public QR registration is currently closed. Please contact school camp staff.
                </div>
              )}

              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-slate-700">Participant Type *</label>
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
                  className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm"
                >
                  <option value="student">Student</option>
                  <option value="teacher">Teacher</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700">
                  {form.participant_type === "teacher" ? "Teacher / Employee ID *" : "School Student ID *"}
                </label>
                <input
                  required
                  value={form.student_id_code}
                  onChange={(e) => setForm({ ...form, student_id_code: e.target.value })}
                  placeholder={form.participant_type === "teacher" ? "e.g. TCH-2026-014" : "e.g. SCH-2026-042"}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700">
                  {form.participant_type === "teacher" ? "Teacher Full Name *" : "Student Full Name *"}
                </label>
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder={form.participant_type === "teacher" ? "Teacher's full name" : "Student's full name"}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-slate-700">Age (Years) *</label>
                  <input
                    required
                    type="number"
                    min={form.participant_type === "teacher" ? 18 : 3}
                    max={100}
                    value={form.age_years}
                    onChange={(e) => setForm({ ...form, age_years: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700">Sex *</label>
                  <select
                    value={form.sex}
                    onChange={(e) => setForm({ ...form, sex: e.target.value })}
                    className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  >
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                    <option value="other">Other</option>
                  </select>
                </div>
              </div>

              <div className={form.participant_type === "teacher" ? "" : "grid grid-cols-2 gap-3"}>
                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    {form.participant_type === "teacher" ? "Department / Subject *" : "Class / Grade *"}
                  </label>
                  <input
                    required
                    value={form.class_name}
                    onChange={(e) => setForm({ ...form, class_name: e.target.value })}
                    placeholder={form.participant_type === "teacher" ? "e.g. Science / Primary" : "e.g. 6"}
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>
                {form.participant_type !== "teacher" && (
                  <div>
                    <label className="block text-sm font-medium text-slate-700">Section *</label>
                    <input
                      required
                      value={form.section}
                      onChange={(e) => setForm({ ...form, section: e.target.value })}
                      placeholder="e.g. A"
                      className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                    />
                  </div>
                )}
              </div>

              {form.participant_type !== "teacher" && (
                <div>
                  <label className="block text-sm font-medium text-slate-700">Parent / Guardian Full Name *</label>
                  <input
                    required
                    value={form.guardian_name}
                    onChange={(e) => setForm({ ...form, guardian_name: e.target.value })}
                    placeholder="Guardian's full name"
                    className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                  />
                </div>
              )}

              <div>
                <label className="block text-sm font-medium text-slate-700">
                  {form.participant_type === "teacher" ? "Teacher WhatsApp Number *" : "Guardian WhatsApp Number *"}
                </label>
                <input
                  required
                  type="tel"
                  value={form.guardian_whatsapp}
                  onChange={(e) => setForm({ ...form, guardian_whatsapp: e.target.value })}
                  placeholder="+919876543210"
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none focus:ring-2 focus:ring-teal-500/20"
                />
                <p className="mt-1 text-xs text-slate-500">Include country code (e.g. +91...).</p>
              </div>

              <label className="flex items-start gap-3 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={form.consent_given}
                  onChange={(e) => setForm({ ...form, consent_given: e.target.checked })}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 text-teal-600 focus:ring-teal-600"
                />
                <span>
                  {form.participant_type === "teacher"
                    ? "I am a teacher/staff member and consent to participating in the school health camp measurements (height, weight, BP, SpO₂, temperature) and confidential delivery of my PDF summary to my verified WhatsApp number."
                    : "I am the parent/legal guardian and consent to the school health camp screening (height, weight, BP, SpO₂, temperature) and confidential delivery of the PDF health summary to my verified WhatsApp number."}
                </span>
              </label>

              <button
                type="submit"
                disabled={submitting || (camp !== null && !camp.public_registration_open)}
                className="w-full rounded-xl bg-teal-600 px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-700 disabled:opacity-50"
              >
                {submitting ? "Submitting..." : "Submit Registration for Verification"}
              </button>

              <div className="flex items-center justify-center gap-1.5 pt-1 text-xs text-slate-500">
                <ShieldCheck className="h-4 w-4 text-teal-600" />
                <span>Protected under school child-privacy controls</span>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
