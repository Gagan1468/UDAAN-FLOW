"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch, Course } from "@/lib/api";
import { useRequireAuth } from "@/hooks/useRequireAuth";
import { GlossyButton, GlossyCard, PortalShell, StatusPill } from "@/components/Y2KUI";

export default function CoursesPage() {
  const { me, loading } = useRequireAuth();
  const [courses, setCourses] = useState<Course[]>([]);
  const [title, setTitle] = useState("");
  const [code, setCode] = useState("");
  const [duration, setDuration] = useState(12);
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);

  const loadCourses = useCallback(() => {
    apiFetch<Course[]>("/courses?active_only=false").then(setCourses).catch(() => {});
  }, []);

  useEffect(() => {
    if (me) loadCourses();
  }, [me, loadCourses]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/courses", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          code: code.trim().toUpperCase(),
          duration_months: Number(duration),
          description: description.trim(),
        }),
      });
      setTitle("");
      setCode("");
      setDescription("");
      loadCourses();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create course.");
    }
  }

  async function toggleActive(course: Course) {
    try {
      await apiFetch(`/courses/${course.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !course.is_active }),
      });
      loadCourses();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update course.");
    }
  }

  if (loading || !me) return <div className="p-8 text-center font-bold">Loading...</div>;
  const canManage = me.permissions.includes("course:manage");

  return (
    <PortalShell me={me}>
      <h1 className="text-2xl font-extrabold text-white">Courses</h1>

      {error && (
        <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
          {error}
        </div>
      )}

      {canManage && (
        <GlossyCard>
          <h2 className="text-base font-extrabold text-white mb-3">Create Course</h2>
          <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              required
              placeholder="Course title (e.g. JEE Main + Adv)"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Code (e.g. JEE26)"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
            />
            <input
              type="number"
              min={1}
              max={60}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              className="rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
            />
            <input
              placeholder="Short description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="sm:col-span-2 rounded-xl border-2 border-slate-300 bg-white px-3 py-2 text-sm"
            />
            <GlossyButton type="submit">Add Course</GlossyButton>
          </form>
        </GlossyCard>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {courses.map((c) => (
          <GlossyCard key={c.id} className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xs font-bold text-blue-400">{c.code} • {c.duration_months} months</div>
              <h3 className="text-lg font-extrabold text-white">{c.title}</h3>
              {c.description && <p className="text-sm text-slate-300 mt-1">{c.description}</p>}
            </div>
            <div className="flex flex-col items-end gap-2">
              <StatusPill status={c.is_active ? "ACTIVE" : "SUSPENDED"} />
              {canManage && (
                <GlossyButton variant="chrome" onClick={() => toggleActive(c)} className="px-3 py-1 text-xs">
                  {c.is_active ? "Deactivate" : "Activate"}
                </GlossyButton>
              )}
            </div>
          </GlossyCard>
        ))}
      </div>
    </PortalShell>
  );
}
