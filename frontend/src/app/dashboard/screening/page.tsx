"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Activity, ClipboardList } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { Screening, Student } from "@/lib/types";
import { StatusBadge } from "@/components/StatusBadge";
import { useAuth } from "@/components/AuthProvider";

export default function ScreeningPage() {
  const { user } = useAuth();
  const [students, setStudents] = useState<Student[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [screenings, setScreenings] = useState<Screening[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const [vitals, setVitals] = useState({
    height_cm: "",
    weight_kg: "",
    systolic_bp: "",
    diastolic_bp: "",
    spo2_percent: "98",
    temperature_c: "36.7",
    measurement_operator_name: "",
    clinical_notes: "",
  });

  const loadApprovedStudents = useCallback(() => {
    apiFetch<Student[]>("/api/students?verification_status=approved")
      .then((rows) => {
        setStudents(rows);
        if (rows.length > 0 && !selectedId) {
          setSelectedId(rows[0].id);
        }
      })
      .catch((e) => setError(e.message));
  }, [selectedId]);

  useEffect(() => {
    loadApprovedStudents();
  }, [loadApprovedStudents]);

  const loadStudentScreenings = useCallback((studentId: number) => {
    apiFetch<Screening[]>(`/api/screenings/student/${studentId}`)
      .then(setScreenings)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (selectedId) {
      loadStudentScreenings(selectedId);
    }
  }, [selectedId, loadStudentScreenings]);

  const selectedStudent = useMemo(
    () => students.find((s) => s.id === selectedId) || null,
    [students, selectedId]
  );

  const liveBmi = useMemo(() => {
    const h = parseFloat(vitals.height_cm);
    const w = parseFloat(vitals.weight_kg);
    if (!h || !w || h <= 0) return null;
    return (w / Math.pow(h / 100, 2)).toFixed(2);
  }, [vitals.height_cm, vitals.weight_kg]);

  const handleRecordScreening = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedId) return;
    setError(null);
    setSuccess(null);
    try {
      await apiFetch("/api/screenings", {
        method: "POST",
        body: JSON.stringify({
          student_id: selectedId,
          height_cm: parseFloat(vitals.height_cm),
          weight_kg: parseFloat(vitals.weight_kg),
          systolic_bp: parseInt(vitals.systolic_bp, 10),
          diastolic_bp: parseInt(vitals.diastolic_bp, 10),
          spo2_percent: parseFloat(vitals.spo2_percent),
          temperature_c: parseFloat(vitals.temperature_c),
          measurement_operator_name: vitals.measurement_operator_name || user?.full_name,
          clinical_notes: vitals.clinical_notes || null,
        }),
      });
      setSuccess("Screening measurements recorded and Report-Access QR token issued.");
      loadStudentScreenings(selectedId);
      loadApprovedStudents();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save screening");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Health Camp Measurements</h1>
        <p className="text-sm text-slate-500">
          BMI is calculated automatically as an informational value without applying adult thresholds or automatic
          diagnosis to children.
        </p>
      </div>

      {error && <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>}
      {success && <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-700">{success}</div>}

      <div className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
        <label className="block text-xs font-semibold uppercase tracking-wide text-slate-500">
          Select Verified Student
        </label>
        <select
          value={selectedId ?? ""}
          onChange={(e) => setSelectedId(Number(e.target.value))}
          className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm"
        >
          {students.map((s) => (
            <option key={s.id} value={s.id}>
              {s.registration_number} — {s.full_name} (Class {s.class_name}-{s.section}, {s.age_years}y {s.sex})
            </option>
          ))}
        </select>
      </div>

      {selectedStudent && (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Measurement Form */}
          <form onSubmit={handleRecordScreening} className="space-y-4 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-center gap-2">
              <Activity className="h-5 w-5 text-teal-600" />
              <h2 className="font-bold text-slate-900">Record Measurements</h2>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-700">Height (cm) *</label>
                <input
                  required
                  type="number"
                  step="0.1"
                  value={vitals.height_cm}
                  onChange={(e) => setVitals({ ...vitals, height_cm: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-slate-700">Weight (kg) *</label>
                <input
                  required
                  type="number"
                  step="0.1"
                  value={vitals.weight_kg}
                  onChange={(e) => setVitals({ ...vitals, weight_kg: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="rounded-xl bg-teal-50 px-3.5 py-2.5 text-xs text-teal-900">
              <span className="font-semibold">Calculated BMI:</span>{" "}
              {liveBmi ? `${liveBmi} kg/m²` : "Enter height & weight"} —{" "}
              <span className="opacity-80">Numeric value only (no adult thresholds applied to children).</span>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-700">Systolic BP (mmHg) *</label>
                <input
                  required
                  type="number"
                  value={vitals.systolic_bp}
                  onChange={(e) => setVitals({ ...vitals, systolic_bp: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-slate-700">Diastolic BP (mmHg) *</label>
                <input
                  required
                  type="number"
                  value={vitals.diastolic_bp}
                  onChange={(e) => setVitals({ ...vitals, diastolic_bp: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs font-medium text-slate-700">SpO₂ (%) *</label>
                <input
                  required
                  type="number"
                  step="0.1"
                  value={vitals.spo2_percent}
                  onChange={(e) => setVitals({ ...vitals, spo2_percent: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="text-xs font-medium text-slate-700">Temperature (°C) *</label>
                <input
                  required
                  type="number"
                  step="0.1"
                  value={vitals.temperature_c}
                  onChange={(e) => setVitals({ ...vitals, temperature_c: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="text-xs font-medium text-slate-700">Measurement Operator</label>
              <input
                placeholder={user?.full_name || "Operator name"}
                value={vitals.measurement_operator_name}
                onChange={(e) => setVitals({ ...vitals, measurement_operator_name: e.target.value })}
                className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <button
              type="submit"
              className="w-full rounded-xl bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700"
            >
              Save Measurements
            </button>
          </form>

          {/* Screening History */}
          <div className="space-y-4">
            <div className="flex items-center gap-2">
              <ClipboardList className="h-5 w-5 text-slate-700" />
              <h2 className="font-bold text-slate-900">Recorded Measurements</h2>
            </div>

            {screenings.length === 0 ? (
              <div className="rounded-2xl bg-white p-6 text-center text-sm text-slate-500 ring-1 ring-slate-200">
                No measurements recorded yet for this participant.
              </div>
            ) : (
              screenings.map((sc) => (
                <div key={sc.id} className="space-y-3 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
                  <div className="flex items-center justify-between">
                    <span className="text-xs text-slate-500">
                      {new Date(sc.screened_at).toLocaleString()} · Operator: {sc.measurement_operator_name}
                    </span>
                    <StatusBadge value="approved" label="Recorded" />
                  </div>

                  <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-xs">
                    <div>
                      <span className="text-slate-500">Height/Weight</span>
                      <p className="font-semibold">{sc.height_cm} cm / {sc.weight_kg} kg</p>
                    </div>
                    <div>
                      <span className="text-slate-500">BMI</span>
                      <p className="font-semibold">{sc.bmi} kg/m²</p>
                    </div>
                    <div>
                      <span className="text-slate-500">BP</span>
                      <p className="font-semibold">{sc.systolic_bp}/{sc.diastolic_bp} mmHg</p>
                    </div>
                    <div>
                      <span className="text-slate-500">SpO₂</span>
                      <p className="font-semibold">{sc.spo2_percent}%</p>
                    </div>
                    <div>
                      <span className="text-slate-500">Temp</span>
                      <p className="font-semibold">{sc.temperature_c} °C</p>
                    </div>
                  </div>
                  {sc.clinical_notes && (
                    <p className="text-xs text-slate-600">Notes: {sc.clinical_notes}</p>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
