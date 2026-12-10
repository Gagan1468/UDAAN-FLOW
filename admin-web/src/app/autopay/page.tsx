"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CalendarDays, CheckCircle2, ShieldCheck, Wallet, XCircle } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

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

interface DisputeItem {
  id: string;
  student_name: string;
  attendance_date: string;
  reason: string;
  status: string;
}

interface PaymentTxItem {
  id: string;
  student_name: string;
  payment_method: string;
  amount_inr: number;
  gateway: string;
  gateway_order_id: string;
  gateway_payment_id: string | null;
  status: string;
}

interface MandateRow {
  id: string;
  student_user_id: string;
  student_name: string;
  student_email: string;
  payer_upi_vpa: string;
  mandate_ref: string;
  max_daily_inr: number;
  status: string;
}

interface LedgerEntry {
  id: string;
  student_user_id: string;
  student_name: string;
  billing_date: string;
  amount_inr: number;
  status: string;
  settlement_ref: string | null;
}

interface LedgerResponse {
  entries: LedgerEntry[];
  total_debited_inr: number;
  present_days: number;
  absent_skipped_days: number;
  holiday_excluded_days?: number;
}

interface HolidayItem {
  id: string;
  holiday_date: string;
  title: string;
  status: string;
  exclude_for_all_students: boolean;
}

interface ConnectorKeyItem {
  id: string;
  label: string;
  key_prefix: string;
  is_active: boolean;
  created_at: string;
}

export default function AutopayPage() {
  const { me, loading } = useRequireAuth();
  const [account, setAccount] = useState<FeeAccount | null>(null);
  const [mandates, setMandates] = useState<MandateRow[]>([]);
  const [ledger, setLedger] = useState<LedgerResponse>({
    entries: [],
    total_debited_inr: 0,
    present_days: 0,
    absent_skipped_days: 0,
  });

  const [upiVpa, setUpiVpa] = useState("");
  const [holderName, setHolderName] = useState("");
  const [ifsc, setIfsc] = useState("");
  const [last4, setLast4] = useState("0000");
  const [dailyFee, setDailyFee] = useState(35.61);
  const [attendanceApp, setAttendanceApp] = useState("Udaan Attendance Verifier");
  const [autopayEnabled, setAutopayEnabled] = useState(true);
  const [holidays, setHolidays] = useState<HolidayItem[]>([]);
  const [holidayDate, setHolidayDate] = useState("");
  const [holidayTitle, setHolidayTitle] = useState("");
  const [connectorKeys, setConnectorKeys] = useState<ConnectorKeyItem[]>([]);
  const [keyLabel, setKeyLabel] = useState("");
  const [newRawKey, setNewRawKey] = useState<string | null>(null);
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [radiusMeters, setRadiusMeters] = useState(50);
  const [wifiBssid, setWifiBssid] = useState("");
  const [paymentQrData, setPaymentQrData] = useState<string>("");
  const [disputes, setDisputes] = useState<DisputeItem[]>([]);
  const [transactions, setTransactions] = useState<PaymentTxItem[]>([]);
  const [razorpayReady, setRazorpayReady] = useState<boolean | null>(null);

  const [verifyStudentId, setVerifyStudentId] = useState("");
  const [verifyDate, setVerifyDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [verifyStatus, setVerifyStatus] = useState<"PRESENT" | "ABSENT">("PRESENT");

  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(() => {
    apiFetch<FeeAccount | null>("/autopay/institute-account")
      .then((acct) => {
        setAccount(acct);
        if (acct) {
          setUpiVpa(acct.settlement_upi_vpa);
          setHolderName(acct.account_holder_name);
          setIfsc(acct.bank_ifsc);
          setLast4(acct.account_last4);
          setDailyFee(acct.daily_fee_inr);
          setAttendanceApp(acct.connected_attendance_app);
          setAutopayEnabled(acct.autopay_enabled);
          setLatitude(acct.latitude != null ? String(acct.latitude) : "");
          setLongitude(acct.longitude != null ? String(acct.longitude) : "");
          setRadiusMeters(acct.geofence_radius_meters ?? 50);
          setWifiBssid(acct.wifi_bssid || "");
          setPaymentQrData(acct.payment_qr_data || "");
        }
      })
      .catch(() => {});

    apiFetch<LedgerResponse>("/autopay/ledger").then(setLedger).catch(() => {});
    apiFetch<HolidayItem[]>("/autopay/holidays").then(setHolidays).catch(() => {});
    apiFetch<DisputeItem[]>("/attendance/disputes").then(setDisputes).catch(() => {});
    apiFetch<PaymentTxItem[]>("/payments/transactions").then(setTransactions).catch(() => {});
    apiFetch<{ razorpay_configured: boolean }>("/payments/methods")
      .then((m) => setRazorpayReady(m.razorpay_configured))
      .catch(() => {});

    if (me?.role === "INSTITUTE_OWNER") {
      apiFetch<MandateRow[]>("/autopay/mandates")
        .then((rows) => {
          setMandates(rows);
          if (rows.length > 0 && !verifyStudentId) {
            setVerifyStudentId(rows[0].student_user_id);
          }
        })
        .catch(() => {});
      apiFetch<ConnectorKeyItem[]>("/autopay/connector-keys").then(setConnectorKeys).catch(() => {});
    }
  }, [me?.role, verifyStudentId]);

  useEffect(() => {
    if (me) loadAll();
  }, [me, loadAll]);

  async function saveSettlementAccount(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await apiFetch("/autopay/institute-account", {
        method: "PUT",
        body: JSON.stringify({
          settlement_upi_vpa: upiVpa.trim(),
          account_holder_name: holderName.trim(),
          bank_ifsc: ifsc.trim().toUpperCase(),
          account_last4: last4.trim(),
          daily_fee_inr: Number(dailyFee),
          autopay_enabled: autopayEnabled,
          connected_attendance_app: attendanceApp.trim(),
          latitude: latitude.trim() ? Number(latitude) : null,
          longitude: longitude.trim() ? Number(longitude) : null,
          geofence_radius_meters: Number(radiusMeters),
          wifi_bssid: wifiBssid.trim(),
          payment_qr_data: paymentQrData || null,
        }),
      });
      setMessage("Owner settlement account & daily fee rules saved.");
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settlement account.");
    }
  }

  async function verifyAttendance(e: React.FormEvent) {
    e.preventDefault();
    if (!verifyStudentId) return;
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<LedgerEntry>("/attendance/verify", {
        method: "POST",
        body: JSON.stringify({
          student_user_id: verifyStudentId,
          attendance_date: verifyDate,
          status: verifyStatus,
          verified_by_app: attendanceApp || "Udaan Attendance Verifier",
        }),
      });
      setMessage(
        res.status === "DEBITED"
          ? `Verified PRESENT: ₹${res.amount_inr} debited to owner account (${res.settlement_ref}).`
          : `Verified ${res.status}: ₹0 deducted.`
      );
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Attendance verification failed.");
    }
  }

  async function proposeHoliday(e: React.FormEvent) {
    e.preventDefault();
    if (!holidayDate || !holidayTitle.trim()) return;
    setError(null);
    try {
      await apiFetch("/autopay/holidays", {
        method: "POST",
        body: JSON.stringify({ holiday_date: holidayDate, title: holidayTitle.trim() }),
      });
      setHolidayDate("");
      setHolidayTitle("");
      setMessage("Holiday added. Owner approval required to exclude for all students.");
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add holiday.");
    }
  }

  async function decideHoliday(id: string, approve: boolean) {
    setError(null);
    try {
      await apiFetch(`/autopay/holidays/${id}/${approve ? "approve" : "reject"}`, {
        method: "POST",
      });
      setMessage(approve ? "Holiday approved & excluded for ALL students." : "Holiday exclusion rejected.");
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update holiday.");
    }
  }

  async function syncFaceAttendance() {
    setError(null);
    try {
      const res = await apiFetch<{ synced_count: number; matched_files: number; folder_found: boolean }>(
        "/attendance/sync-face-logs",
        { method: "POST" }
      );
      setMessage(
        res.folder_found
          ? `Face Attendance synced: ${res.synced_count} new record(s) processed (${res.matched_files} matched).`
          : "Face Attendance folder not found on server."
      );
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Face Attendance sync failed.");
    }
  }

  async function createConnectorKey(e: React.FormEvent) {
    e.preventDefault();
    if (!keyLabel.trim()) return;
    setError(null);
    try {
      const res = await apiFetch<{ api_key: string }>("/autopay/connector-keys", {
        method: "POST",
        body: JSON.stringify({ label: keyLabel.trim() }),
      });
      setNewRawKey(res.api_key);
      setKeyLabel("");
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create key.");
    }
  }

  async function revokeConnectorKey(id: string) {
    await apiFetch(`/autopay/connector-keys/${id}`, { method: "DELETE" });
    loadAll();
  }

  async function resolveDispute(id: string, decision: "APPROVE" | "REJECT") {
    await apiFetch(`/attendance/disputes/${id}/resolve`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    });
    loadAll();
  }

  if (loading || !me) return <div className="p-8 text-center font-bold text-slate-200">Loading...</div>;

  return (
    <PortalShell me={me}>
      <div className="y2k-bevel-card p-6 bg-gradient-to-r from-blue-600/90 via-indigo-700/90 to-pink-600/90 text-white">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-blue-100">
              <Wallet className="h-4 w-4" /> Attendance-Gated Daily Fee Autopay
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold mt-1">
              ₹{ledger.total_debited_inr} Collected
            </h1>
            <p className="text-xs text-blue-100 mt-1">
              Connected Verifier: {account?.connected_attendance_app || "Udaan Attendance Verifier"} • Present = Auto-Debit • Absent = ₹0
            </p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-2xl bg-black/25 border border-white/25 px-4 py-3">
              <div className="text-xs text-emerald-200 font-semibold flex items-center gap-1">
                <CheckCircle2 className="h-3.5 w-3.5" /> Present Debits
              </div>
              <div className="text-2xl font-extrabold">{ledger.present_days}</div>
            </div>
            <div className="rounded-2xl bg-black/25 border border-white/25 px-4 py-3">
              <div className="text-xs text-pink-200 font-semibold flex items-center gap-1">
                <XCircle className="h-3.5 w-3.5" /> Absent Skipped
              </div>
              <div className="text-2xl font-extrabold">{ledger.absent_skipped_days}</div>
            </div>
          </div>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-2xl border border-rose-500/60 bg-rose-950/60 px-4 py-3 text-sm font-semibold text-rose-200">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-2xl border border-emerald-500/60 bg-emerald-950/60 px-4 py-3 text-sm font-semibold text-emerald-200">
          {message}
        </div>
      )}

      {me.role === "INSTITUTE_OWNER" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <GlossyCard>
            <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-blue-400" /> Owner Settlement Account
            </h2>
            <form onSubmit={saveSettlementAccount} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Settlement UPI VPA"
                  value={upiVpa}
                  onChange={(e) => setUpiVpa(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  required
                  placeholder="Account Holder Name"
                  value={holderName}
                  onChange={(e) => setHolderName(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  placeholder="Bank IFSC"
                  value={ifsc}
                  onChange={(e) => setIfsc(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  required
                  maxLength={4}
                  minLength={4}
                  placeholder="Account Last 4"
                  value={last4}
                  onChange={(e) => setLast4(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  min={1}
                  max={10000}
                  placeholder="Daily Fee (INR, e.g. 35.61)"
                  value={dailyFee}
                  onChange={(e) => setDailyFee(Number(e.target.value))}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  required
                  placeholder="Connected Attendance App"
                  value={attendanceApp}
                  onChange={(e) => setAttendanceApp(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  placeholder="Coaching Latitude (e.g. 28.6139)"
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  placeholder="Coaching Longitude (e.g. 77.2090)"
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  min={10}
                  max={1000}
                  placeholder="Geofence Radius (m)"
                  value={radiusMeters}
                  onChange={(e) => setRadiusMeters(Number(e.target.value))}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <input
                  placeholder="Coaching Wi-Fi BSSID (aa:bb:cc:dd:ee:ff)"
                  value={wifiBssid}
                  onChange={(e) => setWifiBssid(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
              </div>
              <div className="rounded-xl border border-white/15 bg-black/40 p-3 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-200">Institute Payment QR Code (Shown in Android App)</span>
                  {paymentQrData && (
                    <button
                      type="button"
                      onClick={() => setPaymentQrData("")}
                      className="text-xs text-rose-400 hover:underline"
                    >
                      Remove QR
                    </button>
                  )}
                </div>
                <input
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (!file) return;
                    if (file.size > 180 * 1024) {
                      setError("QR image must be under 180 KB.");
                      return;
                    }
                    const reader = new FileReader();
                    reader.onload = () => {
                      if (typeof reader.result === "string") setPaymentQrData(reader.result);
                    };
                    reader.readAsDataURL(file);
                  }}
                  className="block w-full text-xs text-slate-300"
                />
                {paymentQrData && (
                  <img
                    src={paymentQrData}
                    alt="Institute Payment QR"
                    className="h-28 w-28 rounded-xl border border-white/20 object-contain bg-white p-1"
                  />
                )}
              </div>
              <label className="flex items-center gap-2 text-sm font-bold text-slate-200">
                <input
                  type="checkbox"
                  checked={autopayEnabled}
                  onChange={(e) => setAutopayEnabled(e.target.checked)}
                />
                Enable Daily Attendance-Gated Autopay
              </label>
              <GlossyButton type="submit">Save Owner Account</GlossyButton>
            </form>
          </GlossyCard>

          <GlossyCard>
            <h2 className="text-base font-extrabold text-white mb-3">
              Verify Student Attendance (Connected App)
            </h2>
            <div className="mb-3 flex items-center justify-between gap-2 rounded-xl border border-slate-700 bg-slate-900/70 px-3 py-2 text-xs">
              <span className="text-slate-300">External Face Attendance Folder Sync</span>
              <GlossyButton type="button" variant="chrome" onClick={syncFaceAttendance} className="px-3 py-1 text-xs">
                Sync Face Logs
              </GlossyButton>
            </div>
            <form onSubmit={verifyAttendance} className="space-y-3">
              <select
                value={verifyStudentId}
                onChange={(e) => setVerifyStudentId(e.target.value)}
                className="w-full rounded-xl border px-3 py-2 text-sm"
              >
                <option value="">-- Select Student with Mandate --</option>
                {mandates.map((m) => (
                  <option key={m.id} value={m.student_user_id}>
                    {m.student_name} ({m.payer_upi_vpa}) — {m.status}
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="date"
                  required
                  value={verifyDate}
                  onChange={(e) => setVerifyDate(e.target.value)}
                  className="rounded-xl border px-3 py-2 text-sm"
                />
                <select
                  value={verifyStatus}
                  onChange={(e) => setVerifyStatus(e.target.value as "PRESENT" | "ABSENT")}
                  className="rounded-xl border px-3 py-2 text-sm"
                >
                  <option value="PRESENT">PRESENT (Debit Daily Fee)</option>
                  <option value="ABSENT">ABSENT (Skip Fee ₹0)</option>
                </select>
              </div>
              <GlossyButton type="submit" variant={verifyStatus === "PRESENT" ? "blue" : "pink"}>
                Record Verified Attendance
              </GlossyButton>
            </form>
          </GlossyCard>
        </div>
      )}

      <GlossyCard className="space-y-4">
        <h2 className="text-base font-extrabold text-white flex items-center gap-2">
          <CalendarDays className="h-4 w-4 text-blue-400" /> Institute Holiday Calendar (Auto-Exclude Fees)
        </h2>
        <form onSubmit={proposeHoliday} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="date"
            required
            value={holidayDate}
            onChange={(e) => setHolidayDate(e.target.value)}
            className="rounded-xl border px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Holiday Name (e.g. Republic Day)"
            value={holidayTitle}
            onChange={(e) => setHolidayTitle(e.target.value)}
            className="rounded-xl border px-3 py-2 text-sm"
          />
          <GlossyButton type="submit">Add Holiday to Calendar</GlossyButton>
        </form>

        <div className="divide-y divide-slate-800">
          {holidays.map((h) => (
            <div key={h.id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-sm">
              <div>
                <div className="font-bold text-white">{h.title} • {h.holiday_date}</div>
                <div className="text-xs text-slate-400">
                  {h.exclude_for_all_students
                    ? "Excluded for ALL students (₹0.00 fee)"
                    : "Awaiting owner confirmation to exclude for all students"}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill status={h.status} />
                {me.role === "INSTITUTE_OWNER" && h.status === "PENDING_OWNER_APPROVAL" && (
                  <>
                    <GlossyButton onClick={() => decideHoliday(h.id, true)} className="px-3 py-1 text-xs">
                      Exclude for All Students
                    </GlossyButton>
                    <GlossyButton variant="pink" onClick={() => decideHoliday(h.id, false)} className="px-3 py-1 text-xs">
                      Reject
                    </GlossyButton>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </GlossyCard>

      {me.role === "INSTITUTE_OWNER" && (
        <GlossyCard className="space-y-4">
          <h2 className="text-base font-extrabold text-white">
            24/7 Cloud Face Attendance Connector Keys
          </h2>
          <p className="text-xs text-slate-400">
            Use this key in your cloud <code>face-attendance</code> container (<code>ATTENDANCE_API_KEY</code>) to push verified attendance 24/7 to <code>POST /api/v1/attendance/webhook</code>.
          </p>
          {newRawKey && (
            <div className="rounded-xl border border-emerald-500/50 bg-emerald-950/60 p-3 text-xs text-emerald-200">
              Copy this API key now (shown once): <code className="font-mono font-bold select-all">{newRawKey}</code>
            </div>
          )}
          <form onSubmit={createConnectorKey} className="flex flex-col sm:flex-row gap-3">
            <input
              required
              placeholder="Connector label (e.g. Cloud Gate Camera 1)"
              value={keyLabel}
              onChange={(e) => setKeyLabel(e.target.value)}
              className="flex-1 rounded-xl border px-3 py-2 text-sm"
            />
            <GlossyButton type="submit">Generate Cloud Key</GlossyButton>
          </form>
          <div className="divide-y divide-slate-800 text-sm">
            {connectorKeys.map((k) => (
              <div key={k.id} className="py-2.5 flex items-center justify-between gap-2">
                <div>
                  <span className="font-bold text-white">{k.label}</span>{" "}
                  <span className="text-xs font-mono text-slate-400">({k.key_prefix}…)</span>
                </div>
                <div className="flex items-center gap-2">
                  <StatusPill status={k.is_active ? "ACTIVE" : "REVOKED"} />
                  {k.is_active && (
                    <GlossyButton variant="pink" onClick={() => revokeConnectorKey(k.id)} className="px-3 py-1 text-xs">
                      Revoke
                    </GlossyButton>
                  )}
                </div>
              </div>
            ))}
          </div>
        </GlossyCard>
      )}

      <GlossyCard className="space-y-4">
        <h2 className="text-base font-extrabold text-white">
          Student Attendance Requests (At Coaching, Wi-Fi/GPS Issue)
        </h2>
        <div className="divide-y divide-slate-800 text-sm">
          {disputes.map((d) => (
            <div key={d.id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <div>
                <div className="font-bold text-white">{d.student_name} • {d.attendance_date}</div>
                <div className="text-xs text-slate-400">{d.reason}</div>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill status={d.status} />
                {d.status === "PENDING" && (
                  <>
                    <GlossyButton onClick={() => resolveDispute(d.id, "APPROVE")} className="px-3 py-1 text-xs">
                      Approve (Debit Fee)
                    </GlossyButton>
                    <GlossyButton variant="pink" onClick={() => resolveDispute(d.id, "REJECT")} className="px-3 py-1 text-xs">
                      Reject
                    </GlossyButton>
                  </>
                )}
              </div>
            </div>
          ))}
          {disputes.length === 0 && (
            <p className="text-slate-400 py-2">No pending attendance disputes.</p>
          )}
        </div>
      </GlossyCard>

      <GlossyCard className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-extrabold text-white">Real Payment Gateway (Razorpay + UPI)</h2>
          <StatusPill status={razorpayReady ? "ACTIVE" : "PENDING"} />
        </div>
        <p className="text-xs text-slate-400">
          {razorpayReady
            ? "Razorpay live/test API keys are active for Orders, UPI AutoPay, Cards & NetBanking."
            : "Set RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, and RAZORPAY_WEBHOOK_SECRET in .env to enable Razorpay Checkout alongside UPI Intent."}
        </p>
        {transactions.length > 0 && (
          <div className="divide-y divide-slate-800 text-xs">
            {transactions.map((tx) => (
              <div key={tx.id} className="py-2 flex items-center justify-between">
                <div>
                  <span className="font-bold text-white">{tx.student_name}</span> • {tx.payment_method} • ₹{tx.amount_inr}
                  <div className="text-slate-400 font-mono">{tx.gateway_order_id}</div>
                </div>
                <StatusPill status={tx.status} />
              </div>
            ))}
          </div>
        )}
      </GlossyCard>

      <GlossyCard>
        <h2 className="text-base font-extrabold text-white mb-3">Daily Fee &amp; Attendance Ledger</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-700 text-xs uppercase text-slate-400">
                <th className="py-2 pr-4">Date</th>
                <th className="py-2 pr-4">Student</th>
                <th className="py-2 pr-4">Amount</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Settlement Ref</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {ledger.entries.map((row) => (
                <tr key={row.id}>
                  <td className="py-2.5 pr-4 text-slate-300">{row.billing_date}</td>
                  <td className="py-2.5 pr-4 font-bold text-white">{row.student_name}</td>
                  <td className="py-2.5 pr-4 font-bold text-emerald-300">₹{row.amount_inr}</td>
                  <td className="py-2.5 pr-4">
                    <StatusPill status={row.status} />
                  </td>
                  <td className="py-2.5 text-xs font-mono text-slate-400">{row.settlement_ref || "—"}</td>
                </tr>
              ))}
              {ledger.entries.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-400">
                    No attendance-gated fee entries yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </GlossyCard>
    </PortalShell>
  );
}
