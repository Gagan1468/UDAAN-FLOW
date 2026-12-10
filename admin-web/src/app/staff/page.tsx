"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch, StaffMember } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

export default function StaffPage() {
  const { me, loading } = useRequireAuth(["INSTITUTE_OWNER", "ADMINISTRATOR"]);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [tempPassword, setTempPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadStaff = useCallback(() => {
    apiFetch<StaffMember[]>("/staff")
      .then(setStaff)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load staff."));
  }, []);

  useEffect(() => {
    if (me) loadStaff();
  }, [me, loadStaff]);

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/staff/invite", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          full_name: fullName.trim(),
          temporary_password: tempPassword,
        }),
      });
      setEmail("");
      setFullName("");
      setTempPassword("");
      loadStaff();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to invite staff.");
    }
  }

  async function updateStatus(userId: string, status: "ACTIVE" | "SUSPENDED" | "REVOKED") {
    setError(null);
    try {
      await apiFetch(`/staff/${userId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      loadStaff();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to update status.");
    }
  }

  if (loading || !me) return <div className="p-8 text-center font-bold">Loading...</div>;

  return (
    <PortalShell me={me}>
      <h1 className="text-2xl font-extrabold text-white">Staff Management</h1>

      {error && (
        <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
          {error}
        </div>
      )}

      <GlossyCard>
        <h2 className="text-base font-extrabold text-white mb-3">Invite Admission Staff</h2>
        <form onSubmit={handleInvite} className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <input
            required
            type="email"
            placeholder="Staff Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <input
            required
            placeholder="Full Name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <input
            required
            type="password"
            minLength={10}
            placeholder="Temporary Password (10+ chars)"
            value={tempPassword}
            onChange={(e) => setTempPassword(e.target.value)}
            className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <GlossyButton type="submit">Invite Staff</GlossyButton>
        </form>
      </GlossyCard>

      <GlossyCard>
        <div className="divide-y divide-slate-800">
          {staff.map((s) => (
            <div key={s.user_id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
              <div>
                <div className="font-bold text-white">{s.full_name}</div>
                <div className="text-xs text-slate-400">{s.email} • {s.role}</div>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill status={s.status} />
                {s.role !== "INSTITUTE_OWNER" && (
                  <>
                    <GlossyButton variant="chrome" onClick={() => updateStatus(s.user_id, "SUSPENDED")} className="px-3 py-1 text-xs">
                      Suspend
                    </GlossyButton>
                    <GlossyButton variant="pink" onClick={() => updateStatus(s.user_id, "REVOKED")} className="px-3 py-1 text-xs">
                      Revoke
                    </GlossyButton>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </GlossyCard>
    </PortalShell>
  );
}
