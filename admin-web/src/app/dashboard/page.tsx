"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpRight, CheckCircle2, IndianRupee, Sparkles } from "lucide-react";
import { ApiError, apiFetch, Enquiry } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

interface Summary {
  total_enquiries: number;
  new_enquiries: number;
  follow_ups_due: number;
  demo_classes_scheduled: number;
  admissions_completed: number;
}

interface FeeAccount {
  id: string;
  settlement_upi_vpa: string;
  account_holder_name: string;
  bank_ifsc: string;
  account_last4: string;
  daily_fee_inr: number;
  autopay_enabled: boolean;
  connected_attendance_app: string;
  latitude: number | null;
  longitude: number | null;
  geofence_radius_meters: number;
  wifi_bssid: string;
  payment_qr_data?: string | null;
}

export default function DashboardPage() {
  const { me, loading } = useRequireAuth();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [recent, setRecent] = useState<Enquiry[]>([]);
  const [feeAccount, setFeeAccount] = useState<FeeAccount | null>(null);
  const [feeInput, setFeeInput] = useState("35.61");
  const [feeSaving, setFeeSaving] = useState(false);
  const [feeMsg, setFeeMsg] = useState<string | null>(null);
  const [feeErr, setFeeErr] = useState<string | null>(null);

  useEffect(() => {
    if (!me) return;
    if (me.permissions.includes("enquiry:read_all")) {
      apiFetch<Summary>("/dashboard/summary").then(setSummary).catch(() => {});
    }
    apiFetch<Enquiry[]>("/enquiries?limit=5").then(setRecent).catch(() => {});
    apiFetch<FeeAccount | null>("/autopay/institute-account")
      .then((acct) => {
        if (acct) {
          setFeeAccount(acct);
          setFeeInput(String(acct.daily_fee_inr));
        }
      })
      .catch(() => {});
  }, [me]);

  async function handleUpdateFee(e: React.FormEvent) {
    e.preventDefault();
    setFeeMsg(null);
    setFeeErr(null);
    const parsed = Number(feeInput);
    if (!Number.isFinite(parsed) || parsed < 1 || parsed > 10000) {
      setFeeErr("Enter a valid daily fee between ₹1 and ₹10,000.");
      return;
    }
    setFeeSaving(true);
    try {
      const updated = await apiFetch<FeeAccount>("/autopay/institute-account", {
        method: "PUT",
        body: JSON.stringify({
          settlement_upi_vpa: feeAccount?.settlement_upi_vpa || "chad.gagan@fam",
          account_holder_name: feeAccount?.account_holder_name || "Udaan Flow Institute",
          bank_ifsc: feeAccount?.bank_ifsc || "",
          account_last4: feeAccount?.account_last4 || "0000",
          daily_fee_inr: Number(parsed.toFixed(2)),
          autopay_enabled: feeAccount?.autopay_enabled ?? true,
          connected_attendance_app: feeAccount?.connected_attendance_app || "Udaan Attendance Verifier",
          latitude: feeAccount?.latitude ?? null,
          longitude: feeAccount?.longitude ?? null,
          geofence_radius_meters: feeAccount?.geofence_radius_meters ?? 50,
          wifi_bssid: feeAccount?.wifi_bssid || "",
          payment_qr_data: feeAccount?.payment_qr_data ?? null,
        }),
      });
      setFeeAccount(updated);
      setFeeInput(String(updated.daily_fee_inr));
      setFeeMsg(`Daily fee updated to ₹${updated.daily_fee_inr.toFixed(2)}/day across web & Android.`);
    } catch (err) {
      setFeeErr(err instanceof ApiError ? err.message : "Failed to update daily fee.");
    } finally {
      setFeeSaving(false);
    }
  }

  if (loading || !me) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#030508] text-slate-300 text-sm tracking-widest uppercase" style={{ fontFamily: "var(--font-mono)" }}>
        Initializing Udaan Flow...
      </div>
    );
  }

  return (
    <PortalShell me={me}>
      {/* Motion-Glass Command Center Hero */}
      <div className="y2k-bevel-card relative overflow-hidden p-6 sm:p-7">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-24 h-64 w-64 rounded-full bg-cyan-500/15 blur-3xl"
        />
        <div className="relative flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <div
              className="inline-flex items-center gap-2 border border-white/15 bg-white/5 px-3 py-1 text-[11px] uppercase tracking-[0.2em] text-cyan-300"
              style={{ fontFamily: "var(--font-mono)" }}
            >
              <Sparkles className="h-3 w-3" /> Admission Command Center
            </div>
            <h1 className="text-2xl sm:text-3xl font-light tracking-tight text-white mt-3">
              Welcome back, <span className="font-semibold">{me.full_name}</span>
            </h1>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link href="/enquiries">
              <GlossyButton variant="chrome">View Enquiries</GlossyButton>
            </Link>
            {me.role === "INSTITUTE_OWNER" && (
              <Link href="/security">
                <GlossyButton variant="blue">Owner Security</GlossyButton>
              </Link>
            )}
          </div>
        </div>

        {summary && (
          <div className="relative grid grid-cols-2 sm:grid-cols-5 gap-3 mt-6">
            {[
              { label: "Total Enquiries", val: summary.total_enquiries, accent: "border-cyan-400/30" },
              { label: "New", val: summary.new_enquiries, accent: "border-indigo-400/30" },
              { label: "Follow-ups Due", val: summary.follow_ups_due, accent: "border-amber-400/30" },
              { label: "Demos Scheduled", val: summary.demo_classes_scheduled, accent: "border-purple-400/30" },
              { label: "Admitted", val: summary.admissions_completed, accent: "border-emerald-400/30" },
            ].map((stat) => (
              <div
                key={stat.label}
                className={`rounded-2xl bg-white/[0.04] hover:bg-white/[0.08] transition-all duration-300 hover:-translate-y-0.5 border ${stat.accent} px-4 py-3.5`}
              >
                <div
                  className="text-[10px] uppercase tracking-[0.16em] text-slate-400"
                  style={{ fontFamily: "var(--font-mono)" }}
                >
                  {stat.label}
                </div>
                <div className="text-2xl font-light text-white mt-1">{stat.val}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Owner Daily Fee Control */}
      {me.role === "INSTITUTE_OWNER" && (
        <GlossyCard>
          <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
            <div>
              <div
                className="text-[11px] uppercase tracking-[0.18em] text-emerald-300 flex items-center gap-1.5"
                style={{ fontFamily: "var(--font-mono)" }}
              >
                <IndianRupee className="h-3.5 w-3.5" /> Daily Attendance Fee Control
              </div>
              <h2 className="text-lg font-semibold text-white mt-1">
                Current Rate: ₹{(feeAccount?.daily_fee_inr ?? 35.61).toFixed(2)} / day
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Settlement UPI: <span className="text-slate-200">{feeAccount?.settlement_upi_vpa || "chad.gagan@fam"}</span> • Changes apply immediately to student UPI Autopay & attendance deductions.
              </p>
            </div>

            <form onSubmit={handleUpdateFee} className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center rounded-full border border-white/15 bg-black/50 px-3.5 py-1.5">
                <span className="text-sm font-bold text-emerald-300 mr-1.5">₹</span>
                <input
                  type="number"
                  step="0.01"
                  min="1"
                  max="10000"
                  value={feeInput}
                  onChange={(e) => setFeeInput(e.target.value)}
                  className="w-24 bg-transparent text-sm font-semibold text-white focus:outline-none !border-0 !shadow-none"
                  aria-label="Daily fee in INR"
                />
              </div>
              <GlossyButton type="submit" disabled={feeSaving}>
                {feeSaving ? "Saving..." : "Update Fee"}
              </GlossyButton>
              <Link href="/autopay" className="text-xs text-cyan-300 hover:text-cyan-200 flex items-center gap-1 px-2">
                Full Settings <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            </form>
          </div>

          {feeMsg && (
            <div className="mt-3 flex items-center gap-2 text-xs font-semibold text-emerald-300">
              <CheckCircle2 className="h-4 w-4" /> {feeMsg}
            </div>
          )}
          {feeErr && <div className="mt-3 text-xs font-semibold text-rose-400">{feeErr}</div>}
        </GlossyCard>
      )}

      {/* Recent Enquiries */}
      <GlossyCard>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold tracking-tight text-white">Recent Enquiries</h2>
          <Link
            href="/enquiries"
            className="text-xs uppercase tracking-[0.15em] text-cyan-300 hover:text-cyan-200"
            style={{ fontFamily: "var(--font-mono)" }}
          >
            See all →
          </Link>
        </div>

        {recent.length === 0 ? (
          <p className="text-sm text-slate-400 py-4">No enquiries recorded yet.</p>
        ) : (
          <div className="divide-y divide-white/10">
            {recent.map((enq) => (
              <div
                key={enq.id}
                className="py-3.5 flex items-center justify-between gap-4 transition-colors hover:bg-white/[0.02] px-2 rounded-xl"
              >
                <div>
                  <Link href={`/enquiries/${enq.id}`} className="font-semibold text-white hover:text-cyan-300 transition-colors">
                    {enq.student_name}
                  </Link>
                  <div className="text-xs text-slate-400 mt-0.5">
                    {enq.contact_phone} • Source: {enq.source}
                  </div>
                </div>
                <StatusPill status={enq.status} />
              </div>
            ))}
          </div>
        )}
      </GlossyCard>
    </PortalShell>
  );
}
