"use client";

import React, { useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  CheckSquare,
  FileBarChart,
  HeartPulse,
  LayoutDashboard,
  LogOut,
  Shield,
  Users,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && user.role !== "admin" && pathname !== "/dashboard/my-report") {
      router.replace("/dashboard/my-report");
    }
  }, [loading, user, router, pathname]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Loading workspace...
      </div>
    );
  }

  const navItems = [
    { href: "/dashboard", label: "Overview", icon: LayoutDashboard, roles: ["admin"] },
    { href: "/dashboard/queue", label: "Verify Queue", icon: CheckSquare, roles: ["admin"] },
    { href: "/dashboard/students", label: "Participants", icon: Users, roles: ["admin"] },
    { href: "/dashboard/screening", label: "Screening", icon: Activity, roles: ["admin"] },
    { href: "/dashboard/reports", label: "Reports", icon: FileBarChart, roles: ["admin"] },
    { href: "/dashboard/admin", label: "Admin", icon: Shield, roles: ["admin"] },
    { href: "/dashboard/my-report", label: "My Camp Report", icon: FileBarChart, roles: ["teacher", "student"] },
  ].filter((item) => item.roles.includes(user.role));

  return (
    <div className="min-h-screen bg-slate-50 pb-20 md:flex md:pb-0">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white md:flex">
        <div className="flex items-center gap-2.5 border-b border-slate-100 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white">
            <HeartPulse className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold text-slate-900">Health Camp</p>
            <p className="text-xs capitalize text-slate-500">{user.role.replace("_", " ")}</p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 p-3">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                  active
                    ? "bg-teal-50 text-teal-800"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-4">
          <p className="truncate text-sm font-semibold text-slate-800">{user.full_name}</p>
          <p className="truncate text-xs text-slate-500">{user.email}</p>
          <button
            onClick={() => {
              logout();
              router.push("/login");
            }}
            className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1">
        {/* Mobile Top Bar */}
        <header className="sticky top-0 z-20 flex items-center justify-between border-b border-slate-200 bg-white/95 px-4 py-3 backdrop-blur md:hidden">
          <div className="flex items-center gap-2">
            <HeartPulse className="h-5 w-5 text-teal-600" />
            <span className="text-sm font-bold text-slate-900">Health Camp</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium capitalize text-slate-700">
              {user.role.replace("_", " ")}
            </span>
            <button
              onClick={() => {
                logout();
                router.push("/login");
              }}
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              aria-label="Sign out"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </header>

        <main className="mx-auto max-w-6xl p-4 sm:p-6">{children}</main>
      </div>

      {/* Mobile Bottom Navigation */}
      <nav className="fixed bottom-0 left-0 right-0 z-30 flex border-t border-slate-200 bg-white md:hidden">
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex flex-1 flex-col items-center justify-center py-2 text-[11px] font-medium ${
                active ? "text-teal-700" : "text-slate-500"
              }`}
            >
              <Icon className="mb-0.5 h-4 w-4" />
              <span className="truncate">{item.label}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
