"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpen,
  ClipboardList,
  Code2,
  ExternalLink,
  LayoutDashboard,
  LogOut,
  Settings,
  ShieldAlert,
  UserCircle,
  Users,
  Wallet,
} from "lucide-react";
import { apiFetch, UserMe } from "@/lib/api";

export function GlossyCard({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={`y2k-bevel-card p-5 text-slate-100 ${className}`}>{children}</div>;
}

export function GlossyButton({
  variant = "blue",
  className = "",
  children,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "blue" | "pink" | "chrome";
}) {
  const variantClass =
    variant === "pink"
      ? "y2k-btn-pink"
      : variant === "chrome"
        ? "y2k-btn-chrome"
        : "y2k-btn-blue";
  return (
    <button
      {...props}
      className={`${variantClass} rounded-full px-5 py-2.5 text-sm font-bold tracking-wide transition-transform active:scale-[0.98] disabled:opacity-50 focus:outline-none focus-visible:ring-4 focus-visible:ring-blue-400 ${className}`}
    >
      {children}
    </button>
  );
}

export function StatusPill({ status }: { status: string }) {
  const map: Record<string, string> = {
    NEW: "bg-blue-500/20 text-blue-200 border-blue-400/60",
    ASSIGNED: "bg-indigo-500/20 text-indigo-200 border-indigo-400/60",
    CONTACTED: "bg-cyan-500/20 text-cyan-200 border-cyan-400/60",
    FOLLOW_UP: "bg-pink-500/20 text-pink-200 border-pink-400/60",
    DEMO_SCHEDULED: "bg-purple-500/20 text-purple-200 border-purple-400/60",
    ADMITTED: "bg-emerald-500/20 text-emerald-200 border-emerald-400/60",
    LOST: "bg-slate-700/60 text-slate-300 border-slate-500/60",
    ON_HOLD: "bg-amber-500/20 text-amber-200 border-amber-400/60",
    ACTIVE: "bg-emerald-500/20 text-emerald-200 border-emerald-400/60",
    APPROVED: "bg-emerald-500/20 text-emerald-200 border-emerald-400/60",
    REVOKED: "bg-rose-500/25 text-rose-200 border-rose-400/60",
    SUSPENDED: "bg-amber-500/20 text-amber-200 border-amber-400/60",
  };
  const cls = map[status] || "bg-slate-700/60 text-slate-200 border-slate-500";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-bold ${cls}`}>
      {status}
    </span>
  );
}

export function PortalShell({
  me,
  children,
}: {
  me: UserMe;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const isOwner = me.role === "INSTITUTE_OWNER";

  const navItems = [
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, show: true },
    { href: "/enquiries", label: "Enquiries", icon: ClipboardList, show: true },
    { href: "/autopay", label: "Autopay & Attendance", icon: Wallet, show: true },
    { href: "/courses", label: "Courses", icon: BookOpen, show: true },
    {
      href: "/staff",
      label: "Staff",
      icon: Users,
      show: me.permissions.includes("staff:manage"),
    },
    { href: "/settings", label: "Institute", icon: Settings, show: isOwner },
    { href: "/security", label: "Owner Security", icon: ShieldAlert, show: isOwner },
    { href: "/profile", label: "My Profile", icon: UserCircle, show: true },
    { href: "/developer", label: "Developer Panel", icon: Code2, show: true },
  ].filter((item) => item.show);

  async function handleLogout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } finally {
      router.push("/login");
    }
  }

  return (
    <div className="min-h-screen flex flex-col relative isolate">
      <div className="uf-motion-bg" aria-hidden="true">
        <div className="uf-motion-grid" />
        <div className="uf-orbit-ring" />
        <div className="uf-motion-orb uf-motion-orb--cyan" />
        <div className="uf-motion-orb uf-motion-orb--indigo" />
        <div className="uf-motion-orb uf-motion-orb--emerald" />
        <div className="uf-scanline" />
      </div>

      <header className="y2k-chrome-bar sticky top-0 z-30 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <img
            src="/logo.png"
            alt="Udaan Flow Logo"
            className="h-10 w-10 rounded-xl border border-white/25 object-cover shadow-md"
          />
          <div>
            <div className="text-lg font-light tracking-[0.12em] uppercase text-white">
              Udaan Flow
            </div>
            <div
              className="text-[11px] uppercase tracking-[0.16em] text-cyan-300/90"
              style={{ fontFamily: "var(--font-mono)" }}
            >
              Admin Command • {me.role?.replace("_", " ")}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <span
            className="hidden md:inline-flex items-center gap-1.5 rounded-full border border-emerald-400/35 bg-emerald-500/10 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.16em] text-emerald-300"
            style={{ fontFamily: "var(--font-mono)" }}
          >
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" /> AWS LIVE
          </span>
          <a
            href={process.env.NEXT_PUBLIC_LANDING_URL || "https://udaan-flow.vercel.app"}
            className="y2k-btn-chrome rounded-full px-4 py-1.5 text-xs font-bold flex items-center gap-1.5"
          >
            <ExternalLink className="h-3.5 w-3.5" /> Home Page
          </a>
          <Link
            href="/profile"
            className="hidden sm:inline-block rounded-full bg-slate-800/90 hover:bg-slate-700 border border-slate-600 px-3 py-1 text-xs font-bold text-slate-200 transition-colors"
          >
            {me.full_name}
          </Link>
          <GlossyButton variant="chrome" onClick={handleLogout} className="px-4 py-1.5 text-xs flex items-center gap-1.5">
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </GlossyButton>
        </div>
      </header>

      <div className="flex-1 flex flex-col md:flex-row max-w-7xl w-full mx-auto gap-6 p-4 md:p-6">
        <aside className="md:w-60 shrink-0">
          <GlossyCard className="p-3 space-y-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-3 rounded-2xl px-4 py-2.5 text-sm font-bold transition-all ${
                    active
                      ? "y2k-btn-blue text-white"
                      : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </Link>
              );
            })}
          </GlossyCard>
        </aside>

        <main className="flex-1 min-w-0 space-y-6">{children}</main>
      </div>
    </div>
  );
}
