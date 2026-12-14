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
import { MagneticButton } from "@/components/D3MotionPrimitives";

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
    <MagneticButton
      {...props}
      className={`${variantClass} rounded-lg px-4 py-2 text-sm font-medium transition-colors active:scale-[0.98] disabled:opacity-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 ${className}`}
    >
      {children}
    </MagneticButton>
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
    <div className="min-h-screen flex flex-col">
      <header className="y2k-chrome-bar sticky top-0 z-30 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <img
            src="/logo.png"
            alt="Udaan Flow Logo"
            className="h-9 w-9 rounded-lg border border-zinc-800 object-cover"
          />
          <div>
            <div className="text-base font-semibold tracking-tight text-white">
              Udaan Flow
            </div>
            <div className="text-xs text-zinc-400">
              {me.role?.replace("_", " ")} Portal
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <a
            href={process.env.NEXT_PUBLIC_LANDING_URL || "https://udaan-flow.vercel.app"}
            className="y2k-btn-chrome rounded-lg px-3 py-1.5 text-xs font-medium flex items-center gap-1.5"
          >
            <ExternalLink className="h-3.5 w-3.5" /> Website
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
                  className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    active
                      ? "bg-zinc-800 text-white"
                      : "text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200"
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
