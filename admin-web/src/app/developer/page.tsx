"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, Building2, CheckCircle2, Code2, Lock, PlusCircle, Trash2 } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { GlossyButton, GlossyCard, StatusPill } from "@/components/Y2KUI";
import { DeterministicMetricsChart, SpringNumber } from "@/components/D3MotionPrimitives";

interface DevInstitute {
  id: string;
  name: string;
  slug: string;
  city: string;
  contact_email: string;
  contact_phone: string;
  is_active: boolean;
  daily_fee_inr: number;
  settlement_upi_vpa: string;
  student_count: number;
  enquiry_count: number;
  created_at: string;
}

interface AppErrorReport {
  id: string;
  institute_id: string | null;
  error_type: string;
  error_message: string;
  stack_trace: string;
  user_note: string;
  screen_route: string;
  app_version: string;
  device_model: string;
  os_version: string;
  user_email: string;
  status: "OPEN" | "RESOLVED";
  ip_address: string;
  created_at: string;
}

export default function DeveloperPanelPage() {
  const [devKey, setDevKey] = useState("");
  const [unlocked, setUnlocked] = useState(false);
  const [institutes, setInstitutes] = useState<DevInstitute[]>([]);
  const [errorReports, setErrorReports] = useState<AppErrorReport[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const [instituteName, setInstituteName] = useState("");
  const [slug, setSlug] = useState("");
  const [city, setCity] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("+9198");
  const [ownerFullName, setOwnerFullName] = useState("");
  const [ownerEmail, setOwnerEmail] = useState("");
  const [ownerPassword, setOwnerPassword] = useState("");
  const [settlementUpi, setSettlementUpi] = useState("");
  const [dailyFee, setDailyFee] = useState("35.61");

  const loadInstitutes = useCallback(async (keyToUse: string) => {
    setError(null);
    try {
      const [list, reports] = await Promise.all([
        apiFetch<DevInstitute[]>("/developer/institutes", {
          headers: { "X-Developer-Key": keyToUse },
        }),
        apiFetch<AppErrorReport[]>("/developer/error-reports", {
          headers: { "X-Developer-Key": keyToUse },
        }).catch(() => []),
      ]);
      setInstitutes(list);
      setErrorReports(reports);
      setUnlocked(true);
      sessionStorage.setItem("udaan_dev_key", keyToUse);
    } catch (err) {
      setUnlocked(false);
      setError(err instanceof ApiError ? err.message : "Invalid developer key.");
    }
  }, []);

  useEffect(() => {
    const saved = sessionStorage.getItem("udaan_dev_key");
    if (saved) {
      setDevKey(saved);
      loadInstitutes(saved);
    }
  }, [loadInstitutes]);

  async function handleUnlock(e: React.FormEvent) {
    e.preventDefault();
    await loadInstitutes(devKey.trim());
  }

  async function handleCreateInstitute(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const created = await apiFetch<{ name: string; slug: string; owner_email: string }>(
        "/developer/institutes",
        {
          method: "POST",
          headers: { "X-Developer-Key": devKey.trim() },
          body: JSON.stringify({
            institute_name: instituteName.trim(),
            slug: slug.trim(),
            city: city.trim(),
            contact_email: contactEmail.trim(),
            contact_phone: contactPhone.trim(),
            owner_full_name: ownerFullName.trim(),
            owner_email: ownerEmail.trim(),
            owner_password: ownerPassword,
            settlement_upi_vpa: settlementUpi.trim(),
            daily_fee_inr: Number(dailyFee),
          }),
        }
      );
      setMsg(
        `Created "${created.name}" (${created.slug})! Owner ${created.owner_email} can log in now and students can join via the Android app.`
      );
      setInstituteName("");
      setSlug("");
      setCity("");
      setContactEmail("");
      setOwnerFullName("");
      setOwnerEmail("");
      setOwnerPassword("");
      await loadInstitutes(devKey.trim());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create institute.");
    }
  }

  async function handleToggleStatus(inst: DevInstitute) {
    setError(null);
    setMsg(null);
    try {
      const nextActive = !inst.is_active;
      await apiFetch(`/developer/institutes/${inst.id}/status`, {
        method: "PATCH",
        headers: { "X-Developer-Key": devKey.trim() },
        body: JSON.stringify({ is_active: nextActive }),
      });
      setMsg(`${inst.name} is now ${nextActive ? "ACTIVE" : "DEACTIVATED"}.`);
      await loadInstitutes(devKey.trim());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update institute status.");
    }
  }

  async function handleDeleteInstitute(inst: DevInstitute) {
    if (!window.confirm(`Permanently delete "${inst.name}" (${inst.slug}) and all its data?`)) return;
    setError(null);
    setMsg(null);
    try {
      await apiFetch(`/developer/institutes/${inst.id}`, {
        method: "DELETE",
        headers: { "X-Developer-Key": devKey.trim() },
      });
      setMsg(`Deleted institute "${inst.name}".`);
      await loadInstitutes(devKey.trim());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete institute.");
    }
  }

  async function handleToggleReportStatus(rep: AppErrorReport) {
    const nextStatus = rep.status === "OPEN" ? "RESOLVED" : "OPEN";
    try {
      await apiFetch(`/developer/error-reports/${rep.id}`, {
        method: "PATCH",
        headers: { "X-Developer-Key": devKey.trim() },
        body: JSON.stringify({ status: nextStatus }),
      });
      await loadInstitutes(devKey.trim());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update report status.");
    }
  }

  async function handleDeleteReport(rep: AppErrorReport) {
    try {
      await apiFetch(`/developer/error-reports/${rep.id}`, {
        method: "DELETE",
        headers: { "X-Developer-Key": devKey.trim() },
      });
      await loadInstitutes(devKey.trim());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete report.");
    }
  }

  return (
    <div className="min-h-screen relative isolate p-6">
      <div className="uf-motion-bg" aria-hidden="true">
        <div className="uf-motion-grid" />
        <div className="uf-motion-orb uf-motion-orb--cyan" />
        <div className="uf-motion-orb uf-motion-orb--indigo" />
        <div className="uf-scanline" />
      </div>

      <div className="max-w-6xl mx-auto space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-11 w-11 rounded-2xl y2k-btn-blue flex items-center justify-center">
              <Code2 className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Udaan Flow — Developer Panel</h1>
              <p className="text-xs text-cyan-300" style={{ fontFamily: "var(--font-mono)" }}>
                Multi-Institute Onboarding & Platform Provisioning
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link href="/dashboard">
              <GlossyButton variant="chrome">Back to Dashboard</GlossyButton>
            </Link>
            <Link href="/login">
              <GlossyButton variant="chrome">Admin Login</GlossyButton>
            </Link>
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-rose-500/50 bg-rose-500/15 px-4 py-3 text-sm font-semibold text-rose-200">
            {error}
          </div>
        )}
        {msg && (
          <div className="rounded-xl border border-emerald-500/50 bg-emerald-500/15 px-4 py-3 text-sm font-semibold text-emerald-200 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" /> {msg}
          </div>
        )}

        {!unlocked ? (
          <GlossyCard className="max-w-md mx-auto">
            <h2 className="text-base font-bold text-white mb-2 flex items-center gap-2">
              <Lock className="h-4 w-4 text-cyan-400" /> Unlock Developer Console
            </h2>
            <p className="text-xs text-slate-400 mb-4">
              Enter your server-side <code className="text-cyan-300">DEVELOPER_PANEL_KEY</code> to add new coaching institutes.
            </p>
            <form onSubmit={handleUnlock} className="space-y-3">
              <input
                required
                type="password"
                placeholder="Developer Access Key"
                value={devKey}
                onChange={(e) => setDevKey(e.target.value)}
                className="w-full rounded-xl border px-3 py-2.5 text-sm"
              />
              <GlossyButton type="submit" className="w-full">
                Unlock Developer Panel
              </GlossyButton>
            </form>
          </GlossyCard>
        ) : (
          <div className="space-y-6">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <GlossyCard>
                <div className="text-xs text-zinc-400">Active Institutes</div>
                <div className="text-2xl font-semibold text-white mt-1">
                  <SpringNumber value={institutes.length} />
                </div>
              </GlossyCard>
              <GlossyCard>
                <div className="text-xs text-zinc-400">Total Enrolled Students</div>
                <div className="text-2xl font-semibold text-white mt-1">
                  <SpringNumber value={institutes.reduce((acc, i) => acc + i.student_count, 0)} />
                </div>
              </GlossyCard>
              <GlossyCard>
                <div className="text-xs text-zinc-400">Total Enquiries</div>
                <div className="text-2xl font-semibold text-white mt-1">
                  <SpringNumber value={institutes.reduce((acc, i) => acc + i.enquiry_count, 0)} />
                </div>
              </GlossyCard>
            </div>

            {institutes.length > 0 && (
              <DeterministicMetricsChart
                title="Students per Institute"
                subtitle="Live multi-tenant distribution across onboarded coaching institutes"
                data={institutes.slice(0, 8).map((i) => ({
                  label: i.slug.slice(0, 14),
                  value: i.student_count,
                }))}
              />
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <GlossyCard>
              <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
                <PlusCircle className="h-4 w-4 text-cyan-400" /> Add New Coaching Institute
              </h2>
              <form onSubmit={handleCreateInstitute} className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <input
                    required
                    placeholder="Institute Name (e.g. Apex Academy)"
                    value={instituteName}
                    onChange={(e) => {
                      setInstituteName(e.target.value);
                      if (!slug) {
                        setSlug(e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""));
                      }
                    }}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    placeholder="Slug (e.g. apex-academy)"
                    value={slug}
                    onChange={(e) => setSlug(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    placeholder="City (e.g. Kota)"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    placeholder="Contact Phone (+91...)"
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    type="email"
                    placeholder="Institute Contact Email"
                    value={contactEmail}
                    onChange={(e) => setContactEmail(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    placeholder="Institute's own UPI ID (e.g. name@bank)"
                    value={settlementUpi}
                    onChange={(e) => setSettlementUpi(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    placeholder="Owner Full Name"
                    value={ownerFullName}
                    onChange={(e) => setOwnerFullName(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    type="email"
                    placeholder="Owner Login Email"
                    value={ownerEmail}
                    onChange={(e) => setOwnerEmail(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    minLength={10}
                    type="password"
                    placeholder="Owner Password (min 10 chars)"
                    value={ownerPassword}
                    onChange={(e) => setOwnerPassword(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                  <input
                    required
                    type="number"
                    step="0.01"
                    min={1}
                    placeholder="Daily Fee (INR)"
                    value={dailyFee}
                    onChange={(e) => setDailyFee(e.target.value)}
                    className="rounded-xl border px-3 py-2 text-sm"
                  />
                </div>
                <GlossyButton type="submit" className="w-full">
                  Create Institute & Owner Account
                </GlossyButton>
              </form>
            </GlossyCard>

            <GlossyCard>
              <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
                <Building2 className="h-4 w-4 text-emerald-400" /> Active Institutes ({institutes.length})
              </h2>
              <div className="divide-y divide-white/10 text-xs max-h-[460px] overflow-y-auto">
                {institutes.map((inst) => (
                  <div key={inst.id} className="py-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-bold text-white text-sm">
                        {inst.name} <span className="text-cyan-300 font-normal">({inst.slug})</span>
                      </div>
                      <div className="text-slate-400">
                        {inst.city} • {inst.contact_email} • ₹{inst.daily_fee_inr.toFixed(2)}/day • UPI: {inst.settlement_upi_vpa}
                      </div>
                      <div className="text-slate-400 mt-0.5">
                        ID: <code className="text-cyan-300">{inst.id}</code> • Students:{" "}
                        <strong className="text-white">{inst.student_count}</strong> • Enquiries:{" "}
                        <strong className="text-white">{inst.enquiry_count}</strong>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 shrink-0">
                      <StatusPill status={inst.is_active ? "ACTIVE" : "SUSPENDED"} />
                      <Link
                        href={`/developer/institutes/${inst.id}`}
                        className="rounded-lg border border-cyan-400/30 bg-cyan-500/10 px-2.5 py-1.5 text-[11px] font-semibold text-cyan-200 hover:bg-cyan-500/20"
                      >
                        Customize UI →
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleToggleStatus(inst)}
                        className="rounded-lg border border-amber-400/30 bg-amber-500/10 px-2.5 py-1.5 text-[11px] font-semibold text-amber-200 hover:bg-amber-500/20"
                      >
                        {inst.is_active ? "Deactivate" : "Activate"}
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteInstitute(inst)}
                        className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-2.5 py-1.5 text-[11px] font-semibold text-rose-200 hover:bg-rose-500/20"
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </GlossyCard>
            </div>

            <GlossyCard>
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                <h2 className="text-base font-extrabold text-white flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-rose-400" /> App Crash &amp; Bug Reports ({errorReports.length})
                </h2>
                <span className="text-[11px] font-mono text-amber-300">
                  Open: {errorReports.filter((r) => r.status === "OPEN").length}
                </span>
              </div>

              {errorReports.length === 0 ? (
                <p className="text-xs text-slate-400 py-4">No crash or bug reports submitted yet.</p>
              ) : (
                <div className="divide-y divide-white/10 text-xs max-h-[520px] overflow-y-auto">
                  {errorReports.map((rep) => (
                    <div key={rep.id} className="py-3 space-y-2">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded bg-rose-500/20 border border-rose-500/40 px-2 py-0.5 font-mono text-[10px] font-bold text-rose-200">
                              {rep.error_type}
                            </span>
                            <StatusPill status={rep.status === "RESOLVED" ? "ACTIVE" : "PENDING"} />
                            <span className="text-slate-400 font-mono text-[10px]">
                              {rep.app_version || "v?"} • {rep.device_model || "Unknown Device"} • {rep.os_version || ""}
                            </span>
                          </div>
                          <div className="text-sm font-semibold text-white">{rep.error_message}</div>
                          {rep.user_note && (
                            <div className="text-cyan-200">User note: &ldquo;{rep.user_note}&rdquo;</div>
                          )}
                          <div className="text-slate-400 text-[11px]">
                            User: {rep.user_email || "Anonymous"} • Screen: {rep.screen_route || "-"} •{" "}
                            {new Date(rep.created_at).toLocaleString()}
                          </div>
                        </div>

                        <div className="flex items-center gap-2 shrink-0">
                          <button
                            type="button"
                            onClick={() => handleToggleReportStatus(rep)}
                            className="rounded-lg border border-emerald-400/30 bg-emerald-500/10 px-2.5 py-1.5 text-[11px] font-semibold text-emerald-200 hover:bg-emerald-500/20"
                          >
                            {rep.status === "OPEN" ? "Mark Resolved" : "Reopen"}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteReport(rep)}
                            className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-2 py-1.5 text-[11px] font-semibold text-rose-200 hover:bg-rose-500/20 inline-flex items-center gap-1"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>

                      {rep.stack_trace && (
                        <details className="rounded-lg border border-white/10 bg-black/40 p-2">
                          <summary className="cursor-pointer font-mono text-[10px] text-slate-300">
                            View Stack Trace / Raw Details
                          </summary>
                          <pre className="mt-2 whitespace-pre-wrap break-all font-mono text-[10px] text-slate-400 max-h-48 overflow-y-auto">
                            {rep.stack_trace}
                          </pre>
                        </details>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </GlossyCard>
          </div>
        )}
      </div>
    </div>
  );
}
