"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Activity, Download, UserCheck } from "lucide-react";
import { apiDownloadBlob, apiFetch } from "@/lib/api";
import type { Screening, Student } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/components/AuthProvider";

export default function MyReportPage() {
  const { user } = useAuth();
  const [profile, setProfile] = useState<Student | null>(null);
  const [screenings, setScreenings] = useState<Screening[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [form, setForm] = useState({
    student_id_code: "",
    full_name: "",
    age_years: "12",
    sex: "female",
    class_name: "",
    section: "",
    guardian_name: "",
    guardian_whatsapp: "",
    consent_given: false,
  });

  const loadData = useCallback(() => {
    setLoading(true);
    apiFetch<Student | null>("/api/my/profile")
      .then((p) => {
        setProfile(p);
        if (p) {
          return apiFetch<Screening[]>("/api/my/screening").then(setScreenings);
        }
        setScreenings([]);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (user) {
      setForm((prev) => ({ ...prev, full_name: prev.full_name || user.full_name }));
    }
    loadData();
  }, [user, loadData]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await apiFetch("/api/my/register", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          participant_type: user?.role === "teacher" ? "teacher" : "student",
          age_years: Number(form.age_years),
        }),
      });
      setSuccess("Registration submitted for Student Organiser verification.");
      loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit registration");
    }
  };

  const downloadOwnPdf = async () => {
    setError(null);
    try {
      const blob = await apiDownloadBlob("/api/my/report/download");
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${profile?.registration_number || "my"}_health_report.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to download report");
    }
  };

  if (loading) {
    return <div className="p-6 text-center text-sm text-slate-500">Loading your health camp profile...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">My Health Camp Profile &amp; Report</h1>
        <p className="text-sm text-slate-500">
          CM Shri Yamuna Vihar · Annual Student Health &amp; Wellness Camp 2026
        </p>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {success && <div className="rounded-xl border border-teal-200 bg-teal-50 p-3 text-sm text-teal-800">{success}</div>}

      {!profile ? (
        <form onSubmit={handleRegister} className="max-w-lg space-y-4 rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
          <h2 className="font-bold text-slate-900">Register for Health Camp</h2>
          <input
            required
            placeholder="School ID / Employee ID *"
            value={form.student_id_code}
            onChange={(e) => setForm({ ...form, student_id_code: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Full Name *"
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              type="number"
              min={3}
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
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              placeholder={user?.role === "teacher" ? "Department (e.g. Faculty)" : "Class *"}
              value={form.class_name}
              onChange={(e) => setForm({ ...form, class_name: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder={user?.role === "teacher" ? "Staff / Room" : "Section *"}
              value={form.section}
              onChange={(e) => setForm({ ...form, section: e.target.value })}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <input
            required
            placeholder={user?.role === "teacher" ? "Contact Name *" : "Guardian Name *"}
            value={form.guardian_name}
            onChange={(e) => setForm({ ...form, guardian_name: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            required
            type="tel"
            placeholder="WhatsApp Mobile (+91...) *"
            value={form.guardian_whatsapp}
            onChange={(e) => setForm({ ...form, guardian_whatsapp: e.target.value })}
            className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <label className="flex items-start gap-2 text-xs text-slate-700">
            <input
              type="checkbox"
              checked={form.consent_given}
              onChange={(e) => setForm({ ...form, consent_given: e.target.checked })}
              className="mt-0.5"
            />
            <span>I consent to participate in the school health camp measurements and report generation.</span>
          </label>
          <button
            type="submit"
            className="w-full rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700"
          >
            Submit Registration
          </button>
        </form>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2">
                <UserCheck className="h-5 w-5 text-teal-600" />
                <h2 className="font-bold text-slate-900">Personal Profile</h2>
              </div>
              <StatusBadge value={profile.verification_status} />
            </div>
            <div className="mt-4 space-y-2 text-sm text-slate-700">
              <p>
                <span className="text-slate-500">Registration No:</span>{" "}
                <span className="font-mono font-semibold text-teal-700">
                  {profile.registration_number || "Pending verification"}
                </span>
              </p>
              <p>
                <span className="text-slate-500">Name:</span> <span className="font-semibold">{profile.full_name}</span>
              </p>
              <p>
                <span className="text-slate-500">School ID:</span> {profile.student_id_code}
              </p>
              <p>
                <span className="text-slate-500">Class / Section:</span> {profile.class_name} - {profile.section}
              </p>
              <p>
                <span className="text-slate-500">Age / Sex:</span> {profile.age_years}y / {profile.sex}
              </p>
            </div>
          </div>

          <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-teal-600" />
                <h2 className="font-bold text-slate-900">My Screening Measurements</h2>
              </div>
              {screenings.length > 0 && profile.verification_status === "approved" && (
                <button
                  onClick={downloadOwnPdf}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-teal-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-700"
                >
                  <Download className="h-4 w-4" />
                  <span>Download PDF</span>
                </button>
              )}
            </div>

            {screenings.length === 0 ? (
              <p className="mt-4 text-sm text-slate-500">No measurements recorded yet.</p>
            ) : (
              screenings.map((sc) => (
                <div key={sc.id} className="mt-4 space-y-2 rounded-xl bg-slate-50 p-4 text-xs">
                  <p className="text-slate-500">
                    Recorded on {new Date(sc.screened_at).toLocaleDateString()} · Operator: {sc.measurement_operator_name}
                  </p>
                  <div className="grid grid-cols-3 gap-2 pt-1">
                    <div>
                      <span className="text-slate-500">Height / Weight</span>
                      <p className="font-semibold text-slate-900">{sc.height_cm} cm / {sc.weight_kg} kg</p>
                    </div>
                    <div>
                      <span className="text-slate-500">BMI</span>
                      <p className="font-semibold text-slate-900">{sc.bmi} kg/m²</p>
                    </div>
                    <div>
                      <span className="text-slate-500">Blood Pressure</span>
                      <p className="font-semibold text-slate-900">{sc.systolic_bp}/{sc.diastolic_bp} mmHg</p>
                    </div>
                    <div>
                      <span className="text-slate-500">SpO₂</span>
                      <p className="font-semibold text-slate-900">{sc.spo2_percent}%</p>
                    </div>
                    <div>
                      <span className="text-slate-500">Temperature</span>
                      <p className="font-semibold text-slate-900">{sc.temperature_c} °C</p>
                    </div>
                  </div>
                  <p className="pt-1 text-[11px] text-slate-500">
                    Informational summary only. BMI and BP for children are not interpreted using adult thresholds.
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
