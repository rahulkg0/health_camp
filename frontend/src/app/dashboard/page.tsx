"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Activity, CheckCircle2, Clock, FileText, MessageSquare, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { DashboardAnalytics } from "@/lib/types";
import { useAuth } from "@/components/AuthProvider";

export default function DashboardOverviewPage() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardAnalytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<DashboardAnalytics>("/api/analytics/overview")
      .then(setStats)
      .catch((e) => setError(e.message));
  }, []);

  const cards = stats
    ? [
        { label: "Total Registrations", value: stats.total_registrations, icon: Users, tone: "bg-slate-900 text-white" },
        { label: "Pending Verification", value: stats.pending_verification, icon: Clock, tone: "bg-amber-50 text-amber-900 ring-1 ring-amber-200" },
        { label: "Verified Students", value: stats.verified_students, icon: CheckCircle2, tone: "bg-emerald-50 text-emerald-900 ring-1 ring-emerald-200" },
        { label: "Screened Students", value: stats.screened_students, icon: Activity, tone: "bg-teal-50 text-teal-900 ring-1 ring-teal-200" },
        { label: "Pending Screenings", value: stats.pending_screenings, icon: Clock, tone: "bg-white text-slate-900 ring-1 ring-slate-200" },
        { label: "Reports Generated", value: stats.reports_generated, icon: FileText, tone: "bg-white text-slate-900 ring-1 ring-slate-200" },
        { label: "Messages Sent", value: stats.messages_sent, icon: MessageSquare, tone: "bg-white text-slate-900 ring-1 ring-slate-200" },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Camp Overview</h1>
        <p className="text-sm text-slate-500">
          Welcome, {user?.full_name}. Live metrics across registration, screening, and reporting.
        </p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">{error}</div>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className={`rounded-2xl p-4 shadow-sm ${c.tone}`}>
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium opacity-80">{c.label}</span>
                <Icon className="h-4 w-4 opacity-70" />
              </div>
              <p className="mt-2 text-2xl font-bold">{c.value}</p>
            </div>
          );
        })}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Link
          href="/dashboard/students"
          className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:ring-teal-500"
        >
          <h2 className="font-bold text-slate-900">Manual Registration &amp; Directory</h2>
          <p className="mt-1 text-xs text-slate-500">
            Register walk-in students, search by class/section, or inspect student QR badges.
          </p>
        </Link>
        <Link
          href="/dashboard/screening"
          className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:ring-teal-500"
        >
          <h2 className="font-bold text-slate-900">Health Screening &amp; Review</h2>
          <p className="mt-1 text-xs text-slate-500">
            Capture height, weight, BP, SpO₂, and temperature with automatic BMI calculation.
          </p>
        </Link>
        <Link
          href="/dashboard/reports"
          className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200 transition hover:ring-teal-500"
        >
          <h2 className="font-bold text-slate-900">PDF Reports &amp; WhatsApp</h2>
          <p className="mt-1 text-xs text-slate-500">
            Generate ReportLab PDFs, export CSV/Excel, and send to verified guardians.
          </p>
        </Link>
      </div>
    </div>
  );
}
