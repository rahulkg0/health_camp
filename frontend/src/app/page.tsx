import Link from "next/link";
import { HeartPulse, QrCode, ShieldCheck, Stethoscope, Users } from "lucide-react";

export default function HomePage() {
  return (
    <main className="min-h-screen bg-gradient-to-b from-slate-900 via-slate-900 to-teal-950 text-white">
      <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 lg:py-20">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-500/20 text-teal-300 ring-1 ring-teal-400/30">
            <HeartPulse className="h-6 w-6" />
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-teal-300">
              CM Shri Yamuna Vihar · Student-Organised Activity
            </p>
            <h1 className="text-xl font-bold tracking-tight sm:text-2xl">
              Annual Student Health &amp; Wellness Camp 2026
            </h1>
          </div>
        </div>

        <p className="mt-6 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
          A mobile-first, privacy-protected platform for CM Shri Yamuna Vihar&apos;s student-led school health camp—supporting
          QR registration, vital sign recording, and confidential PDF health summaries.
        </p>

        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          <Link
            href="/register"
            className="group rounded-2xl bg-white p-6 text-slate-900 shadow-xl transition hover:-translate-y-0.5 hover:shadow-2xl"
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
              <QrCode className="h-6 w-6" />
            </div>
            <h2 className="mt-4 text-lg font-bold">Parent / Student QR Registration</h2>
            <p className="mt-2 text-sm text-slate-600">
              Scan the camp QR code or open the public form to submit student details and guardian WhatsApp consent.
              Submissions enter a staff verification queue before approval.
            </p>
            <span className="mt-4 inline-flex items-center text-sm font-semibold text-teal-700 group-hover:underline">
              Open Registration Form →
            </span>
          </Link>

          <Link
            href="/login"
            className="group rounded-2xl bg-slate-800/80 p-6 text-white ring-1 ring-white/15 backdrop-blur transition hover:-translate-y-0.5 hover:bg-slate-800"
          >
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-teal-500/20 text-teal-300">
              <Stethoscope className="h-6 w-6" />
            </div>
            <h2 className="mt-4 text-lg font-bold">Camp Organiser, Teacher &amp; Student Portal</h2>
            <p className="mt-2 text-sm text-slate-300">
              Sign in as a Student Organiser (Admin) to manage the camp, or as a Teacher or Student to view your own
              screening measurements and download your PDF report.
            </p>
            <span className="mt-4 inline-flex items-center text-sm font-semibold text-teal-300 group-hover:underline">
              Sign In to Dashboard →
            </span>
          </Link>
        </div>

        <div className="mt-12 grid gap-4 rounded-2xl bg-white/5 p-5 ring-1 ring-white/10 sm:grid-cols-3">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-teal-300" />
            <div>
              <p className="text-sm font-semibold">Children&apos;s Privacy First</p>
              <p className="text-xs text-slate-300">
                No medical records exposed in QR codes or public URLs. Consent &amp; staff approval enforced.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Stethoscope className="mt-0.5 h-5 w-5 shrink-0 text-teal-300" />
            <div>
              <p className="text-sm font-semibold">Informational &amp; Pediatric-Safe</p>
              <p className="text-xs text-slate-300">
                Automatic BMI calculation without adult thresholds or automatic diagnosis; supervised school camp records.
              </p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Users className="mt-0.5 h-5 w-5 shrink-0 text-teal-300" />
            <div>
              <p className="text-sm font-semibold">Student-Led Organisation</p>
              <p className="text-xs text-slate-300">
                Built for 100–300 participants with fast mobile-first workflows for student organisers, teachers, and students.
              </p>
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
