"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  AdminAppointment,
  ApiError,
  apiFetch,
  AuditLogEntry,
  TrustedDevice,
} from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

interface ActiveSession {
  id: string;
  user_id: string;
  ip_address: string;
  mfa_verified: boolean;
  created_at: string;
}

interface GuardianLinkItem {
  id: string;
  guardian_name: string;
  guardian_email: string;
  student_name: string;
  student_email: string;
  relationship: string;
  verification_status: string;
  created_at: string;
}

export default function OwnerSecurityPage() {
  const { me, loading } = useRequireAuth(["INSTITUTE_OWNER"]);
  const [appointments, setAppointments] = useState<AdminAppointment[]>([]);
  const [devices, setDevices] = useState<TrustedDevice[]>([]);
  const [sessions, setSessions] = useState<ActiveSession[]>([]);
  const [audits, setAudits] = useState<AuditLogEntry[]>([]);
  const [guardianLinks, setGuardianLinks] = useState<GuardianLinkItem[]>([]);

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [tempPassword, setTempPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(() => {
    apiFetch<AdminAppointment[]>("/admin-appointments").then(setAppointments).catch(() => {});
    apiFetch<TrustedDevice[]>("/devices").then(setDevices).catch(() => {});
    apiFetch<ActiveSession[]>("/security/sessions").then(setSessions).catch(() => {});
    apiFetch<AuditLogEntry[]>("/audit-logs?limit=25").then(setAudits).catch(() => {});
    apiFetch<GuardianLinkItem[]>("/guardians/links").then(setGuardianLinks).catch(() => {});
  }, []);

  useEffect(() => {
    if (me) loadAll();
  }, [me, loadAll]);

  async function handleAppoint(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/admin-appointments", {
        method: "POST",
        body: JSON.stringify({
          appointee_email: email.trim(),
          appointee_full_name: fullName.trim(),
          temporary_password: tempPassword,
          scoped_permissions: [
            "enquiry:read_all",
            "enquiry:update",
            "enquiry:assign",
            "followup:manage",
            "demo:manage",
          ],
        }),
      });
      setEmail("");
      setFullName("");
      setTempPassword("");
      loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create appointment.");
    }
  }

  async function handleApprove(id: string) {
    await apiFetch(`/admin-appointments/${id}/approve`, { method: "POST" });
    loadAll();
  }

  async function handleRevoke(id: string) {
    await apiFetch(`/admin-appointments/${id}/revoke`, { method: "POST" });
    loadAll();
  }

  async function handleApproveDevice(id: string) {
    await apiFetch(`/devices/${id}/approve`, { method: "POST" });
    loadAll();
  }

  async function handleRevokeDevice(id: string) {
    await apiFetch(`/devices/${id}`, { method: "DELETE" });
    loadAll();
  }

  if (loading || !me) return <div className="p-8 text-center font-bold">Loading...</div>;

  return (
    <PortalShell me={me}>
      <h1 className="text-2xl font-extrabold text-white">Owner Security Panel</h1>

      {error && (
        <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
          {error}
        </div>
      )}

      <GlossyCard className="space-y-4">
        <h2 className="text-base font-extrabold text-white">Appoint Administrator</h2>
        <form onSubmit={handleAppoint} className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <input
            required
            type="email"
            placeholder="Admin Email"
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
            placeholder="Temporary Password"
            value={tempPassword}
            onChange={(e) => setTempPassword(e.target.value)}
            className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <GlossyButton type="submit">Create Appointment</GlossyButton>
        </form>

        <div className="divide-y divide-slate-800">
          {appointments.map((a) => (
            <div key={a.id} className="py-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-sm">
              <div>
                <div className="font-bold text-white">Appointee: {a.appointee_user_id}</div>
                <div className="text-xs text-slate-400">Permissions: {a.scoped_permissions.join(", ")}</div>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill status={a.status} />
                {a.status === "PENDING_OWNER_APPROVAL" && (
                  <GlossyButton onClick={() => handleApprove(a.id)} className="px-3 py-1 text-xs">
                    Approve
                  </GlossyButton>
                )}
                {a.status !== "REVOKED" && (
                  <GlossyButton variant="pink" onClick={() => handleRevoke(a.id)} className="px-3 py-1 text-xs">
                    Revoke Immediately
                  </GlossyButton>
                )}
              </div>
            </div>
          ))}
        </div>
      </GlossyCard>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <GlossyCard>
          <h2 className="text-base font-extrabold text-white mb-3">Registered Devices</h2>
          <div className="divide-y divide-slate-800 text-sm">
            {devices.map((d) => (
              <div key={d.id} className="py-2.5 flex items-center justify-between gap-2">
                <div>
                  <div className="font-bold">{d.device_label} ({d.platform})</div>
                  <div className="text-xs text-slate-500">{d.device_registration_id}</div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusPill status={d.status} />
                  {d.status === "PENDING" && (
                    <GlossyButton onClick={() => handleApproveDevice(d.id)} className="px-2.5 py-1 text-xs">
                      Approve
                    </GlossyButton>
                  )}
                  {d.status !== "REVOKED" && (
                    <GlossyButton variant="pink" onClick={() => handleRevokeDevice(d.id)} className="px-2.5 py-1 text-xs">
                      Revoke
                    </GlossyButton>
                  )}
                </div>
              </div>
            ))}
            {devices.length === 0 && <p className="text-slate-500 py-2">No devices registered.</p>}
          </div>
        </GlossyCard>

        <GlossyCard>
          <h2 className="text-base font-extrabold text-white mb-3">Active Sessions ({sessions.length})</h2>
          <div className="divide-y divide-slate-800 text-xs">
            {sessions.map((s) => (
              <div key={s.id} className="py-2 flex items-center justify-between">
                <div>
                  <div className="font-bold text-slate-200">IP: {s.ip_address}</div>
                  <div className="text-slate-400">MFA: {s.mfa_verified ? "Verified" : "Pending"}</div>
                </div>
                <span className="text-slate-400">{new Date(s.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </GlossyCard>
      </div>

      <GlossyCard>
        <h2 className="text-base font-extrabold text-white mb-3">
          Parent / Guardian Link Requests ({guardianLinks.length})
        </h2>
        <div className="divide-y divide-slate-800 text-xs">
          {guardianLinks.map((gl) => (
            <div key={gl.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="font-bold text-white">
                  {gl.guardian_name} ({gl.guardian_email}) → {gl.student_name} ({gl.student_email})
                </div>
                <div className="text-slate-400">
                  Relationship: {gl.relationship} • Requested: {new Date(gl.created_at).toLocaleString()}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <StatusPill status={gl.verification_status} />
                {gl.verification_status !== "VERIFIED" && (
                  <GlossyButton
                    onClick={() => apiFetch(`/guardians/${gl.id}/verify`, { method: "POST" }).then(loadAll)}
                    className="px-3 py-1 text-xs"
                  >
                    Verify & Approve
                  </GlossyButton>
                )}
              </div>
            </div>
          ))}
          {guardianLinks.length === 0 && (
            <p className="text-slate-500 py-2">No parent/guardian link requests yet.</p>
          )}
        </div>
      </GlossyCard>

      <GlossyCard>
        <h2 className="text-base font-extrabold text-white mb-3">Recent Audit Logs</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-700 text-slate-400 uppercase">
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Resource</th>
                <th className="py-2 pr-3">IP</th>
                <th className="py-2">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {audits.map((a) => (
                <tr key={a.id}>
                  <td className="py-2 pr-3 font-bold text-white">{a.action}</td>
                  <td className="py-2 pr-3 text-slate-300">{a.resource_type}</td>
                  <td className="py-2 pr-3 text-slate-400">{a.ip_address}</td>
                  <td className="py-2 text-slate-400">{new Date(a.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </GlossyCard>
    </PortalShell>
  );
}
