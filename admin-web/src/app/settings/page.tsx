"use client";

import React, { useEffect, useState } from "react";
import { ApiError, apiFetch } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell } from "@/components/Y2KUI";

interface InstituteInfo {
  id: string;
  name: string;
  slug: string;
  city: string;
  contact_email: string;
  contact_phone: string;
  ip_allowlist_enabled: boolean;
  ip_allowlist_cidrs: string[];
  data_retention_days: number;
}

export default function SettingsPage() {
  const { me, loading } = useRequireAuth(["INSTITUTE_OWNER"]);
  const [inst, setInst] = useState<InstituteInfo | null>(null);
  const [ipEnabled, setIpEnabled] = useState(false);
  const [cidrsText, setCidrsText] = useState("");
  const [retentionDays, setRetentionDays] = useState(730);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!me) return;
    apiFetch<InstituteInfo>("/institutes/me")
      .then((data) => {
        setInst(data);
        setIpEnabled(data.ip_allowlist_enabled);
        setCidrsText(data.ip_allowlist_cidrs.join(", "));
        setRetentionDays(data.data_retention_days);
      })
      .catch(() => {});
  }, [me]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!inst) return;
    setError(null);
    setMessage(null);
    try {
      const cidrs = cidrsText
        .split(",")
        .map((c) => c.trim())
        .filter(Boolean);
      await apiFetch("/institutes/me", {
        method: "PATCH",
        body: JSON.stringify({
          name: inst.name,
          city: inst.city,
          contact_phone: inst.contact_phone,
          ip_allowlist_enabled: ipEnabled,
          ip_allowlist_cidrs: cidrs,
          data_retention_days: Number(retentionDays),
        }),
      });
      setMessage("Institute settings saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save settings.");
    }
  }

  if (loading || !me) return <div className="p-8 text-center font-bold">Loading...</div>;

  return (
    <PortalShell me={me}>
      <h1 className="text-2xl font-extrabold text-white">Institute &amp; Retention Settings</h1>

      {error && <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">{error}</div>}
      {message && <div className="rounded-2xl border-2 border-green-400 bg-green-50 px-4 py-3 text-sm font-semibold text-green-900">{message}</div>}

      {inst && (
        <GlossyCard>
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Institute Name</label>
                <input
                  value={inst.name}
                  onChange={(e) => setInst({ ...inst, name: e.target.value })}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">City</label>
                <input
                  value={inst.city}
                  onChange={(e) => setInst({ ...inst, city: e.target.value })}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Admission Contact Phone</label>
                <input
                  value={inst.contact_phone}
                  onChange={(e) => setInst({ ...inst, contact_phone: e.target.value })}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">Data Retention (days)</label>
                <input
                  type="number"
                  min={30}
                  max={3650}
                  value={retentionDays}
                  onChange={(e) => setRetentionDays(Number(e.target.value))}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="rounded-2xl border border-blue-500/40 bg-blue-950/50 p-4 space-y-2">
              <label className="flex items-center gap-2 text-sm font-bold text-white">
                <input
                  type="checkbox"
                  checked={ipEnabled}
                  onChange={(e) => setIpEnabled(e.target.checked)}
                  className="h-4 w-4"
                />
                Enable Additive IP Allowlist for Admin Dashboard
              </label>
              <p className="text-xs text-slate-300">
                IP allowlisting never replaces MFA. Authorised users on changed networks can recover access via MFA verification.
              </p>
              <input
                placeholder="Comma-separated CIDRs (e.g. 203.0.113.0/24)"
                value={cidrsText}
                onChange={(e) => setCidrsText(e.target.value)}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>

            <GlossyButton type="submit">Save Settings</GlossyButton>
          </form>
        </GlossyCard>
      )}
    </PortalShell>
  );
}
