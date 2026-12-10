"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Search } from "lucide-react";
import { ApiError, apiFetch, Course, Enquiry } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

const STATUSES = ["", "NEW", "ASSIGNED", "CONTACTED", "FOLLOW_UP", "DEMO_SCHEDULED", "ADMITTED", "LOST", "ON_HOLD"];

export default function EnquiriesPage() {
  const { me, loading } = useRequireAuth();
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showCreate, setShowCreate] = useState(false);

  const [studentName, setStudentName] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [courseId, setCourseId] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadEnquiries = useCallback(() => {
    const params = new URLSearchParams({ limit: "50" });
    if (statusFilter) params.set("status", statusFilter);
    if (search.trim()) params.set("search", search.trim());
    apiFetch<Enquiry[]>(`/enquiries?${params.toString()}`)
      .then(setEnquiries)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load enquiries."));
  }, [search, statusFilter]);

  useEffect(() => {
    if (!me) return;
    loadEnquiries();
    apiFetch<Course[]>("/courses").then(setCourses).catch(() => {});
  }, [me, loadEnquiries]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await apiFetch<Enquiry>("/enquiries", {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
        body: JSON.stringify({
          student_name: studentName.trim(),
          contact_phone: contactPhone.trim(),
          contact_email: contactEmail.trim() || null,
          course_id: courseId || null,
          source: "WEB_PORTAL",
          notes: notes.trim(),
        }),
      });
      setStudentName("");
      setContactPhone("");
      setContactEmail("");
      setCourseId("");
      setNotes("");
      setShowCreate(false);
      loadEnquiries();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to create enquiry.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading || !me) {
    return <div className="p-8 text-center font-bold">Loading...</div>;
  }

  return (
    <PortalShell me={me}>
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <h1 className="text-2xl font-extrabold text-white">Admission Enquiries</h1>
        <GlossyButton onClick={() => setShowCreate((v) => !v)} className="flex items-center gap-2">
          <Plus className="h-4 w-4" />
          {showCreate ? "Close Form" : "Add Enquiry"}
        </GlossyButton>
      </div>

      {error && (
        <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
          {error}
        </div>
      )}

      {showCreate && (
        <GlossyCard>
          <h2 className="text-lg font-extrabold text-white mb-4">New Admission Enquiry</h2>
          <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-bold text-slate-300 mb-1">Student Full Name *</label>
              <input
                required
                minLength={2}
                maxLength={140}
                value={studentName}
                onChange={(e) => setStudentName(e.target.value)}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Contact Phone *</label>
              <input
                required
                minLength={8}
                maxLength={20}
                value={contactPhone}
                onChange={(e) => setContactPhone(e.target.value)}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Email (optional)</label>
              <input
                type="email"
                value={contactEmail}
                onChange={(e) => setContactEmail(e.target.value)}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-bold text-slate-700 mb-1">Course of Interest</label>
              <select
                value={courseId}
                onChange={(e) => setCourseId(e.target.value)}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">-- Select Course --</option>
                {courses.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title} ({c.code})
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-bold text-slate-700 mb-1">Notes</label>
              <textarea
                maxLength={2000}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={2}
                className="w-full rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div className="sm:col-span-2">
              <GlossyButton type="submit" disabled={submitting}>
                {submitting ? "Saving..." : "Create Enquiry"}
              </GlossyButton>
            </div>
          </form>
        </GlossyCard>
      )}

      <GlossyCard className="space-y-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 absolute left-3 top-3 text-slate-400" />
            <input
              type="text"
              placeholder="Search student name..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-full border-2 border-slate-300 bg-white pl-9 pr-4 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-full border-2 border-slate-300 bg-white px-4 py-2 text-sm font-semibold"
          >
            {STATUSES.map((st) => (
              <option key={st || "ALL"} value={st}>
                {st || "All Statuses"}
              </option>
            ))}
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-700 text-xs uppercase text-slate-400">
                <th className="py-2.5 pr-4">Student</th>
                <th className="py-2.5 pr-4">Phone</th>
                <th className="py-2.5 pr-4">Source</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {enquiries.map((enq) => (
                <tr key={enq.id} className="hover:bg-slate-800/60">
                  <td className="py-3 pr-4 font-bold text-white">{enq.student_name}</td>
                  <td className="py-3 pr-4 text-slate-300">{enq.contact_phone}</td>
                  <td className="py-3 pr-4 text-xs font-semibold text-slate-400">{enq.source}</td>
                  <td className="py-3 pr-4">
                    <StatusPill status={enq.status} />
                  </td>
                  <td className="py-3 text-right">
                    <Link href={`/enquiries/${enq.id}`} className="font-bold text-blue-400 hover:underline">
                      Manage →
                    </Link>
                  </td>
                </tr>
              ))}
              {enquiries.length === 0 && (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    No matching enquiries found.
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
