"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { apiFetch, Enquiry } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

interface Summary {
  total_enquiries: number;
  new_enquiries: number;
  follow_ups_due: number;
  demo_classes_scheduled: number;
  admissions_completed: number;
}

export default function DashboardPage() {
  const { me, loading } = useRequireAuth();
  const [summary, setSummary] = useState<Summary | null>(null);
  const [recent, setRecent] = useState<Enquiry[]>([]);

  useEffect(() => {
    if (!me) return;
    if (me.permissions.includes("enquiry:read_all")) {
      apiFetch<Summary>("/dashboard/summary").then(setSummary).catch(() => {});
    }
    apiFetch<Enquiry[]>("/enquiries?limit=5").then(setRecent).catch(() => {});
  }, [me]);

  if (loading || !me) {
    return <div className="p-8 text-center font-bold text-slate-700">Loading Udaan Flow...</div>;
  }

  return (
    <PortalShell me={me}>
      <div className="y2k-bevel-card p-6 bg-gradient-to-r from-blue-600 via-indigo-600 to-pink-500 text-white border-white/60">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <p className="text-xs font-bold uppercase tracking-widest text-blue-100">
              Admission Command Center
            </p>
            <h1 className="text-2xl sm:text-3xl font-extrabold mt-1">
              Welcome back, {me.full_name}
            </h1>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/enquiries">
              <GlossyButton variant="chrome">View Enquiries</GlossyButton>
            </Link>
            {me.role === "INSTITUTE_OWNER" && (
              <Link href="/security">
                <GlossyButton variant="pink">Owner Security</GlossyButton>
              </Link>
            )}
          </div>
        </div>

        {summary && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-6">
            {[
              { label: "Total Enquiries", val: summary.total_enquiries },
              { label: "New", val: summary.new_enquiries },
              { label: "Follow-ups Due", val: summary.follow_ups_due },
              { label: "Demos Scheduled", val: summary.demo_classes_scheduled },
              { label: "Admitted", val: summary.admissions_completed },
            ].map((stat) => (
              <div
                key={stat.label}
                className="rounded-2xl bg-white/15 backdrop-blur-sm border border-white/40 px-4 py-3"
              >
                <div className="text-xs font-semibold text-blue-100">{stat.label}</div>
                <div className="text-2xl font-extrabold mt-0.5">{stat.val}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      <GlossyCard>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-extrabold text-white">Recent Enquiries</h2>
          <Link href="/enquiries" className="text-sm font-bold text-blue-400 hover:underline">
            See all →
          </Link>
        </div>

        {recent.length === 0 ? (
          <p className="text-sm text-slate-400 py-4">No enquiries recorded yet.</p>
        ) : (
          <div className="divide-y divide-slate-800">
            {recent.map((enq) => (
              <div key={enq.id} className="py-3 flex items-center justify-between gap-4">
                <div>
                  <Link href={`/enquiries/${enq.id}`} className="font-bold text-white hover:text-blue-400">
                    {enq.student_name}
                  </Link>
                  <div className="text-xs text-slate-400">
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
