"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ApiError, apiFetch, Enquiry, StaffMember } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

interface FollowUp {
  id: string;
  channel: string;
  summary: string;
  outcome: string;
  created_at: string;
}

export default function EnquiryDetailPage() {
  const params = useParams<{ id: string }>();
  const { me, loading } = useRequireAuth();
  const [enquiry, setEnquiry] = useState<Enquiry | null>(null);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [assignedId, setAssignedId] = useState("");
  const [newStatus, setNewStatus] = useState("CONTACTED");
  const [fuSummary, setFuSummary] = useState("");
  const [demoTitle, setDemoTitle] = useState("");
  const [demoAt, setDemoAt] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(() => {
    if (!params?.id) return;
    apiFetch<Enquiry>(`/enquiries/${params.id}`)
      .then((e) => {
        setEnquiry(e);
        setAssignedId(e.assigned_staff_id || "");
        setNewStatus(e.status);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Unable to load enquiry."));
    apiFetch<FollowUp[]>(`/follow-ups?enquiry_id=${params.id}`).then(setFollowUps).catch(() => {});
  }, [params?.id]);

  useEffect(() => {
    if (!me) return;
    loadData();
    if (me.permissions.includes("staff:manage")) {
      apiFetch<StaffMember[]>("/staff").then(setStaff).catch(() => {});
    }
  }, [me, loadData]);

  async function handleAssign(e: React.FormEvent) {
    e.preventDefault();
    if (!assignedId || !enquiry) return;
    setError(null);
    try {
      await apiFetch(`/enquiries/${enquiry.id}/assign`, {
        method: "POST",
        body: JSON.stringify({ staff_user_id: assignedId }),
      });
      setMessage("Enquiry assigned.");
      loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Assignment failed.");
    }
  }

  async function handleStatusUpdate(e: React.FormEvent) {
    e.preventDefault();
    if (!enquiry) return;
    setError(null);
    try {
      await apiFetch(`/enquiries/${enquiry.id}/status`, {
        method: "POST",
        body: JSON.stringify({ status: newStatus }),
      });
      setMessage("Status updated.");
      loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Status update failed.");
    }
  }

  async function handleFollowUp(e: React.FormEvent) {
    e.preventDefault();
    if (!enquiry) return;
    setError(null);
    try {
      await apiFetch("/follow-ups", {
        method: "POST",
        body: JSON.stringify({
          enquiry_id: enquiry.id,
          channel: "PHONE",
          summary: fuSummary.trim(),
          outcome: "CONNECTED",
        }),
      });
      setFuSummary("");
      setMessage("Follow-up logged.");
      loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to log follow-up.");
    }
  }

  async function handleScheduleDemo(e: React.FormEvent) {
    e.preventDefault();
    if (!enquiry || !demoTitle || !demoAt) return;
    setError(null);
    try {
      await apiFetch("/demo-classes", {
        method: "POST",
        body: JSON.stringify({
          enquiry_id: enquiry.id,
          course_id: enquiry.course_id,
          title: demoTitle.trim(),
          scheduled_at: new Date(demoAt).toISOString(),
          mode: "OFFLINE",
        }),
      });
      setDemoTitle("");
      setDemoAt("");
      setMessage("Demo class scheduled.");
      loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to schedule demo.");
    }
  }

  async function handleFinalizeAdmission() {
    if (!enquiry) return;
    setError(null);
    try {
      await apiFetch("/admissions", {
        method: "POST",
        body: JSON.stringify({ enquiry_id: enquiry.id }),
      });
      setMessage("Admission finalized!");
      loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to finalize admission.");
    }
  }

  if (loading || !me) return <div className="p-8 text-center font-bold">Loading...</div>;

  return (
    <PortalShell me={me}>
      {error && (
        <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-2xl border-2 border-green-400 bg-green-50 px-4 py-3 text-sm font-semibold text-green-900">
          {message}
        </div>
      )}

      {enquiry && (
        <>
          <GlossyCard className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h1 className="text-2xl font-extrabold text-white">{enquiry.student_name}</h1>
              <p className="text-sm text-slate-300">
                {enquiry.contact_phone} {enquiry.contact_email ? `• ${enquiry.contact_email}` : ""}
              </p>
              {enquiry.notes && <p className="text-sm text-slate-200 mt-2">{enquiry.notes}</p>}
            </div>
            <div className="flex items-center gap-3">
              <StatusPill status={enquiry.status} />
              {me.permissions.includes("admission:approve") && enquiry.status !== "ADMITTED" && (
                <GlossyButton variant="pink" onClick={handleFinalizeAdmission}>
                  Finalize Admission
                </GlossyButton>
              )}
            </div>
          </GlossyCard>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {me.permissions.includes("enquiry:assign") && (
              <GlossyCard>
                <h2 className="text-base font-extrabold text-white mb-3">Assign Staff</h2>
                <form onSubmit={handleAssign} className="flex gap-2">
                  <select
                    value={assignedId}
                    onChange={(e) => setAssignedId(e.target.value)}
                    className="flex-1 rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    <option value="">-- Select Staff --</option>
                    {staff.map((s) => (
                      <option key={s.user_id} value={s.user_id}>
                        {s.full_name} ({s.role})
                      </option>
                    ))}
                  </select>
                  <GlossyButton type="submit">Assign</GlossyButton>
                </form>
              </GlossyCard>
            )}

            <GlossyCard>
              <h2 className="text-base font-extrabold text-white mb-3">Update Status</h2>
              <form onSubmit={handleStatusUpdate} className="flex gap-2">
                <select
                  value={newStatus}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="flex-1 rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                >
                  {["NEW", "ASSIGNED", "CONTACTED", "FOLLOW_UP", "DEMO_SCHEDULED", "ADMITTED", "LOST", "ON_HOLD"].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
                <GlossyButton type="submit">Update</GlossyButton>
              </form>
            </GlossyCard>

            <GlossyCard>
              <h2 className="text-base font-extrabold text-white mb-3">Record Follow-up</h2>
              <form onSubmit={handleFollowUp} className="space-y-3">
                <textarea
                  required
                  minLength={2}
                  value={fuSummary}
                  onChange={(e) => setFuSummary(e.target.value)}
                  placeholder="Call summary..."
                  rows={2}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
                <GlossyButton type="submit">Save Follow-up</GlossyButton>
              </form>
            </GlossyCard>

            <GlossyCard>
              <h2 className="text-base font-extrabold text-white mb-3">Schedule Demo Class</h2>
              <form onSubmit={handleScheduleDemo} className="space-y-3">
                <input
                  required
                  placeholder="Demo class title"
                  value={demoTitle}
                  onChange={(e) => setDemoTitle(e.target.value)}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
                <input
                  required
                  type="datetime-local"
                  value={demoAt}
                  onChange={(e) => setDemoAt(e.target.value)}
                  className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
                />
                <GlossyButton type="submit">Schedule Demo</GlossyButton>
              </form>
            </GlossyCard>
          </div>

          <GlossyCard>
            <h2 className="text-base font-extrabold text-white mb-3">Follow-up History</h2>
            {followUps.length === 0 ? (
              <p className="text-sm text-slate-400">No follow-ups recorded yet.</p>
            ) : (
              <ul className="divide-y divide-slate-800 text-sm">
                {followUps.map((f) => (
                  <li key={f.id} className="py-2.5">
                    <span className="font-bold text-white">{f.channel}</span> •{" "}
                    <span className="text-slate-300">{f.summary}</span>
                  </li>
                ))}
              </ul>
            )}
          </GlossyCard>
        </>
      )}
    </PortalShell>
  );
}
