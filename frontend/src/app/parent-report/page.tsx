"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Download, HeartPulse, IdCard, KeyRound, Phone, ShieldCheck } from "lucide-react";
import { apiFetch, getApiBase } from "@/lib/api";

interface PortalInfo {
  valid: boolean;
  school_name: string;
  camp_name: string;
  expires_at: string;
  otp_provider_configured: boolean;
  otp_provider: string;
  otp_provider_message?: string | null;
}

interface VerifiedReport {
  verified: boolean;
  student_name: string;
  class_name: string;
  section: string;
  screening_date: string;
  download_token: string;
  download_expires_in_seconds: number;
}

function ParentReportContent() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token") || "";

  const [info, setInfo] = useState<PortalInfo | null>(null);
  const [loadingInfo, setLoadingInfo] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [phone, setPhone] = useState("");
  const [studentIdCode, setStudentIdCode] = useState("");
  const [otpSentTo, setOtpSentTo] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [verifiedData, setVerifiedData] = useState<VerifiedReport | null>(null);

  useEffect(() => {
    if (!token) {
      setError("Missing report access token. Please scan the QR code on the student's health card.");
      setLoadingInfo(false);
      return;
    }
    apiFetch<PortalInfo>(`/api/parent-portal/info?token=${encodeURIComponent(token)}`)
      .then(setInfo)
      .catch((e) => setError(e instanceof Error ? e.message : "Invalid or expired report QR link."))
      .finally(() => setLoadingInfo(false));
  }, [token]);

  const handleRequestOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{ sent: boolean; recipient_masked: string }>("/api/parent-portal/request-otp", {
        method: "POST",
        body: JSON.stringify({ token, guardian_whatsapp: phone }),
      });
      setOtpSentTo(res.recipient_masked);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send OTP");
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<VerifiedReport>("/api/parent-portal/verify-otp", {
        method: "POST",
        body: JSON.stringify({ token, guardian_whatsapp: phone, otp_code: otpCode }),
      });
      setVerifiedData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDirectVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<VerifiedReport>("/api/parent-portal/verify-direct", {
        method: "POST",
        body: JSON.stringify({
          token,
          guardian_whatsapp: phone,
          student_id_code: studentIdCode,
        }),
      });
      setVerifiedData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed");
    } finally {
      setSubmitting(false);
    }
  };

  const downloadPdfUrl = verifiedData
    ? `${getApiBase()}/api/parent-portal/download?dl_token=${encodeURIComponent(verifiedData.download_token)}`
    : "#";

  return (
    <div className="min-h-screen bg-slate-50 px-4 py-8">
      <div className="mx-auto max-w-md">
        <div className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-slate-200">
          <div className="bg-slate-900 px-6 py-5 text-white">
            <div className="flex items-center gap-2.5">
              <HeartPulse className="h-5 w-5 text-teal-300" />
              <span className="text-xs font-semibold uppercase tracking-wider text-teal-300">
                {info?.school_name || "School Health Camp"}
              </span>
            </div>
            <h1 className="mt-1.5 text-lg font-bold">Parent Health Report Portal</h1>
            <p className="mt-0.5 text-xs text-slate-300">
              {info?.camp_name || "Confidential Student Health Screening Summary"}
            </p>
          </div>

          <div className="p-6">
            {loadingInfo ? (
              <p className="text-center text-sm text-slate-500">Validating secure link...</p>
            ) : error && !info ? (
              <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">{error}</div>
            ) : verifiedData ? (
              <div className="space-y-4">
                <div className="flex items-center gap-2 rounded-xl bg-emerald-50 p-3 text-xs font-semibold text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>Guardian identity verified.</span>
                </div>

                <div className="space-y-2 rounded-xl bg-slate-50 p-4 text-sm">
                  <div>
                    <span className="text-xs text-slate-500">Student Name</span>
                    <p className="font-bold text-slate-900">{verifiedData.student_name}</p>
                  </div>
                  <div className="grid grid-cols-2 gap-3 pt-1">
                    <div>
                      <span className="text-xs text-slate-500">Class &amp; Section</span>
                      <p className="font-semibold text-slate-800">
                        Class {verifiedData.class_name} - {verifiedData.section}
                      </p>
                    </div>
                    <div>
                      <span className="text-xs text-slate-500">Screening Date</span>
                      <p className="font-semibold text-slate-800">{verifiedData.screening_date}</p>
                    </div>
                  </div>
                </div>

                <a
                  href={downloadPdfUrl}
                  className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-600 px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-teal-700"
                >
                  <Download className="h-4 w-4" />
                  <span>Download Health Report (PDF)</span>
                </a>
                <p className="text-center text-[11px] text-slate-500">
                  This download link expires in {Math.round(verifiedData.download_expires_in_seconds / 60)} minutes.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {error && (
                  <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">{error}</div>
                )}

                {info && !info.otp_provider_configured ? (
                  <form onSubmit={handleDirectVerify} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700">
                        Registered Mobile / WhatsApp Number *
                      </label>
                      <div className="relative mt-1">
                        <Phone className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                        <input
                          required
                          type="tel"
                          value={phone}
                          onChange={(e) => setPhone(e.target.value)}
                          placeholder="+919876543210"
                          className="w-full rounded-xl border border-slate-300 py-2.5 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-slate-700">
                        School Student / Teacher ID *
                      </label>
                      <div className="relative mt-1">
                        <IdCard className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                        <input
                          required
                          value={studentIdCode}
                          onChange={(e) => setStudentIdCode(e.target.value)}
                          placeholder="e.g. SCH-2026-042"
                          className="w-full rounded-xl border border-slate-300 py-2.5 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
                        />
                      </div>
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="w-full rounded-xl bg-teal-600 px-4 py-3 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
                    >
                      {submitting ? "Verifying..." : "Verify & Download Report"}
                    </button>
                  </form>
                ) : !otpSentTo ? (
                  <form onSubmit={handleRequestOtp} className="space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-slate-700">
                        Registered Guardian Mobile Number *
                      </label>
                      <div className="relative mt-1">
                        <Phone className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                        <input
                          required
                          type="tel"
                          value={phone}
                          onChange={(e) => setPhone(e.target.value)}
                          placeholder="+919876543210"
                          className="w-full rounded-xl border border-slate-300 py-2.5 pl-9 pr-3 text-sm focus:border-teal-600 focus:outline-none"
                        />
                      </div>
                      <p className="mt-1 text-xs text-slate-500">
                        Enter the guardian WhatsApp/mobile number registered with the school.
                      </p>
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="w-full rounded-xl bg-slate-900 px-4 py-3 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      {submitting ? "Sending OTP..." : "Send Verification OTP"}
                    </button>
                  </form>
                ) : (
                  <form onSubmit={handleVerifyOtp} className="space-y-4">
                    <div className="rounded-xl bg-teal-50 p-3 text-xs text-teal-900">
                      A 6-digit verification code has been sent to <b>{otpSentTo}</b>.
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-slate-700">Enter 6-Digit OTP *</label>
                      <div className="relative mt-1">
                        <KeyRound className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                        <input
                          required
                          inputMode="numeric"
                          maxLength={6}
                          value={otpCode}
                          onChange={(e) => setOtpCode(e.target.value)}
                          placeholder="123456"
                          className="w-full rounded-xl border border-slate-300 py-2.5 pl-9 pr-3 font-mono text-sm tracking-widest focus:border-teal-600 focus:outline-none"
                        />
                      </div>
                    </div>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="w-full rounded-xl bg-teal-600 px-4 py-3 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-50"
                    >
                      {submitting ? "Verifying..." : "Verify & Access Report"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setOtpSentTo(null);
                        setOtpCode("");
                      }}
                      className="w-full text-center text-xs font-medium text-slate-500 hover:underline"
                    >
                      Change mobile number
                    </button>
                  </form>
                )}

                <div className="flex items-center justify-center gap-1.5 pt-2 text-[11px] text-slate-400">
                  <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                  <span>Protected by OTP verification &amp; short-lived download links</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ParentReportPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
          Loading Parent Health Report Portal...
        </div>
      }
    >
      <ParentReportContent />
    </Suspense>
  );
}
