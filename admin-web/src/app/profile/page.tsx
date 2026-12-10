"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, KeyRound, ShieldCheck, UserCircle } from "lucide-react";
import { ApiError, apiFetch, UserMe } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

export default function AdminProfilePage() {
  const { me, loading } = useRequireAuth();
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [profileMsg, setProfileMsg] = useState<string | null>(null);
  const [profileErr, setProfileErr] = useState<string | null>(null);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [pwMsg, setPwMsg] = useState<string | null>(null);
  const [pwErr, setPwErr] = useState<string | null>(null);

  useEffect(() => {
    if (me) {
      setFullName(me.full_name || "");
      setPhone(me.phone || "");
    }
  }, [me]);

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setProfileMsg(null);
    setProfileErr(null);
    try {
      await apiFetch<UserMe>("/auth/me", {
        method: "PATCH",
        body: JSON.stringify({
          full_name: fullName.trim(),
          phone: phone.trim() || null,
        }),
      });
      setProfileMsg("Profile updated successfully.");
    } catch (err) {
      setProfileErr(err instanceof ApiError ? err.message : "Failed to update profile.");
    }
  }

  async function changePassword(e: React.FormEvent) {
    e.preventDefault();
    setPwMsg(null);
    setPwErr(null);
    if (newPassword.length < 10) {
      setPwErr("New password must be at least 10 characters.");
      return;
    }
    try {
      await apiFetch("/auth/password/change", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword("");
      setNewPassword("");
      setPwMsg("Password updated securely.");
    } catch (err) {
      setPwErr(err instanceof ApiError ? err.message : "Failed to change password.");
    }
  }

  if (loading || !me) {
    return <div className="p-8 text-center text-slate-300">Loading Profile...</div>;
  }

  return (
    <PortalShell me={me}>
      <GlossyCard>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="h-12 w-12 rounded-2xl y2k-btn-blue flex items-center justify-center">
              <UserCircle className="h-7 w-7 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">{me.full_name}</h1>
              <p className="text-xs text-slate-400">
                {me.email} • Role: <span className="text-cyan-300">{me.role}</span>
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <StatusPill status={me.mfa_enabled ? "ACTIVE" : "PENDING"} />
            <span className="text-xs text-slate-300">
              {me.mfa_enabled ? "MFA Enabled" : "MFA Setup Pending"}
            </span>
          </div>
        </div>
      </GlossyCard>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlossyCard>
          <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-cyan-400" /> Owner / Admin Details
          </h2>
          {profileMsg && (
            <p className="mb-3 text-xs font-semibold text-emerald-300 flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4" /> {profileMsg}
            </p>
          )}
          {profileErr && <p className="mb-3 text-xs font-semibold text-rose-400">{profileErr}</p>}
          <form onSubmit={saveProfile} className="space-y-3">
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Full Name</label>
              <input
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-xl border px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Phone Number</label>
              <input
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+9198XXXXXXXX"
                className="w-full rounded-xl border px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Email (Verified)</label>
              <input
                disabled
                value={me.email}
                className="w-full rounded-xl border px-3 py-2 text-sm opacity-60"
              />
            </div>
            <GlossyButton type="submit">Save Profile Changes</GlossyButton>
          </form>
        </GlossyCard>

        <GlossyCard>
          <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-pink-400" /> Change Password
          </h2>
          {pwMsg && (
            <p className="mb-3 text-xs font-semibold text-emerald-300 flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4" /> {pwMsg}
            </p>
          )}
          {pwErr && <p className="mb-3 text-xs font-semibold text-rose-400">{pwErr}</p>}
          <form onSubmit={changePassword} className="space-y-3">
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Current Password</label>
              <input
                required
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full rounded-xl border px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">New Password (min 10 chars)</label>
              <input
                required
                minLength={10}
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-xl border px-3 py-2 text-sm"
              />
            </div>
            <GlossyButton type="submit" variant="pink">
              Update Password
            </GlossyButton>
          </form>
        </GlossyCard>
      </div>
    </PortalShell>
  );
}
