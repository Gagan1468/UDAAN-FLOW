"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, CheckCircle2, Lock, Palette, Smartphone } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { GlossyButton, GlossyCard } from "@/components/Y2KUI";

interface InstituteUiConfig {
  brand_title: string;
  welcome_banner: string;
  accent_hex: string;
  hero_badge: string;
  custom_notice: string;
  custom_cta_label: string;
  custom_cta_url: string;
  show_courses: boolean;
  show_demos: boolean;
  show_autopay: boolean;
}

interface DevInstituteDetail {
  id: string;
  name: string;
  slug: string;
  city: string;
  contact_email: string;
  contact_phone: string;
  daily_fee_inr: number;
  settlement_upi_vpa: string;
  ui_config: InstituteUiConfig;
}

const DEFAULT_UI: InstituteUiConfig = {
  brand_title: "",
  welcome_banner: "",
  accent_hex: "#2563EB",
  hero_badge: "",
  custom_notice: "",
  custom_cta_label: "",
  custom_cta_url: "",
  show_courses: true,
  show_demos: true,
  show_autopay: true,
};

export default function InstituteUiCustomizePage() {
  const params = useParams<{ id: string }>();
  const instituteId = params?.id ?? "";

  const [devKey, setDevKey] = useState("");
  const [unlocked, setUnlocked] = useState(false);
  const [institute, setInstitute] = useState<DevInstituteDetail | null>(null);
  const [ui, setUi] = useState<InstituteUiConfig>(DEFAULT_UI);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const loadInstitute = useCallback(
    async (keyToUse: string) => {
      if (!instituteId) return;
      setError(null);
      try {
        const data = await apiFetch<DevInstituteDetail>(`/developer/institutes/${instituteId}`, {
          headers: { "X-Developer-Key": keyToUse },
        });
        setInstitute(data);
        setUi(data.ui_config || DEFAULT_UI);
        setUnlocked(true);
        sessionStorage.setItem("udaan_dev_key", keyToUse);
      } catch (err) {
        setUnlocked(false);
        setError(err instanceof ApiError ? err.message : "Failed to load institute.");
      }
    },
    [instituteId]
  );

  useEffect(() => {
    const saved = sessionStorage.getItem("udaan_dev_key");
    if (saved) {
      setDevKey(saved);
      loadInstitute(saved);
    }
  }, [loadInstitute]);

  async function handleUnlock(e: React.FormEvent) {
    e.preventDefault();
    await loadInstitute(devKey.trim());
  }

  async function handleSaveUi(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    setSaving(true);
    try {
      const res = await apiFetch<{ institute_id: string; ui_config: InstituteUiConfig }>(
        `/developer/institutes/${instituteId}/ui`,
        {
          method: "PUT",
          headers: { "X-Developer-Key": devKey.trim() },
          body: JSON.stringify(ui),
        }
      );
      setUi(res.ui_config);
      setMsg("Saved! Only users registered to this institute ID will see these UI changes in their Android app.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save UI configuration.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="min-h-screen relative isolate p-6">
      <div className="uf-motion-bg" aria-hidden="true">
        <div className="uf-motion-grid" />
        <div className="uf-motion-orb uf-motion-orb--cyan" />
        <div className="uf-motion-orb uf-motion-orb--indigo" />
      </div>

      <div className="max-w-6xl mx-auto space-y-6">
        <header className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              href="/developer"
              className="rounded-xl border border-white/15 bg-white/5 px-3 py-2 text-xs font-semibold text-white hover:bg-white/10 inline-flex items-center gap-1.5"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to Developer Panel
            </Link>
            <div>
              <h1 className="text-xl font-extrabold text-white">
                {institute ? `${institute.name} — Institute App UI` : "Institute App UI Customizer"}
              </h1>
              <p className="text-xs text-slate-400 font-mono">
                Institute ID: {instituteId} • Scoped strictly to users registered under this institute
              </p>
            </div>
          </div>
        </header>

        {error && (
          <div className="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>
        )}
        {msg && (
          <div className="rounded-2xl border border-emerald-400/40 bg-emerald-500/10 p-3 text-xs text-emerald-200 flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" /> {msg}
          </div>
        )}

        {!unlocked ? (
          <GlossyCard className="max-w-md mx-auto">
            <h2 className="text-base font-extrabold text-white flex items-center gap-2 mb-2">
              <Lock className="h-4 w-4 text-cyan-400" /> Unlock Developer Console
            </h2>
            <form onSubmit={handleUnlock} className="space-y-3">
              <input
                type="password"
                required
                placeholder="DEVELOPER_PANEL_KEY"
                value={devKey}
                onChange={(e) => setDevKey(e.target.value)}
                className="w-full rounded-xl border px-3 py-2.5 text-sm"
              />
              <GlossyButton type="submit" className="w-full">
                Unlock &amp; Load Institute UI
              </GlossyButton>
            </form>
          </GlossyCard>
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            <GlossyCard className="lg:col-span-7">
              <h2 className="text-base font-extrabold text-white mb-1 flex items-center gap-2">
                <Palette className="h-4 w-4 text-cyan-400" /> Customize App UI for {institute?.name}
              </h2>
              <p className="text-xs text-slate-400 mb-4">
                Default Udaan Flow features (admissions, attendance, UPI autopay) remain intact. Changes here apply only
                to the mobile app of users registered to <strong>{institute?.slug}</strong>.
              </p>

              <form onSubmit={handleSaveUi} className="space-y-3 text-xs">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-slate-300 mb-1">Custom Header Title</label>
                    <input
                      placeholder={institute?.name || "e.g. Apex Coaching"}
                      value={ui.brand_title}
                      onChange={(e) => setUi({ ...ui, brand_title: e.target.value })}
                      className="w-full rounded-xl border px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 mb-1">Accent Color (Hex)</label>
                    <div className="flex gap-2">
                      <input
                        type="color"
                        value={ui.accent_hex}
                        onChange={(e) => setUi({ ...ui, accent_hex: e.target.value })}
                        className="h-10 w-12 rounded-lg border bg-transparent cursor-pointer"
                      />
                      <input
                        pattern="^#[0-9A-Fa-f]{6}$"
                        value={ui.accent_hex}
                        onChange={(e) => setUi({ ...ui, accent_hex: e.target.value })}
                        className="flex-1 rounded-xl border px-3 py-2 text-sm font-mono"
                      />
                    </div>
                  </div>
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-slate-300 mb-1">Hero Badge</label>
                    <input
                      placeholder="e.g. JEE / NEET 2026"
                      value={ui.hero_badge}
                      onChange={(e) => setUi({ ...ui, hero_badge: e.target.value })}
                      className="w-full rounded-xl border px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 mb-1">Welcome Banner</label>
                    <input
                      placeholder="e.g. Welcome to Rankers Batch!"
                      value={ui.welcome_banner}
                      onChange={(e) => setUi({ ...ui, welcome_banner: e.target.value })}
                      className="w-full rounded-xl border px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-slate-300 mb-1">Institute Notice Card</label>
                  <textarea
                    rows={2}
                    placeholder="Custom announcement shown only on this institute's app Home screen..."
                    value={ui.custom_notice}
                    onChange={(e) => setUi({ ...ui, custom_notice: e.target.value })}
                    className="w-full rounded-xl border px-3 py-2 text-sm"
                  />
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="block text-slate-300 mb-1">Custom Action Button Label</label>
                    <input
                      placeholder="e.g. Download Test Syllabus"
                      value={ui.custom_cta_label}
                      onChange={(e) => setUi({ ...ui, custom_cta_label: e.target.value })}
                      className="w-full rounded-xl border px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-slate-300 mb-1">Custom Action URL</label>
                    <input
                      placeholder="https://..."
                      value={ui.custom_cta_url}
                      onChange={(e) => setUi({ ...ui, custom_cta_url: e.target.value })}
                      className="w-full rounded-xl border px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="flex flex-wrap gap-4 pt-1 text-slate-200">
                  <label className="inline-flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={ui.show_courses}
                      onChange={(e) => setUi({ ...ui, show_courses: e.target.checked })}
                    />
                    Show Courses Section
                  </label>
                  <label className="inline-flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={ui.show_demos}
                      onChange={(e) => setUi({ ...ui, show_demos: e.target.checked })}
                    />
                    Show Demo Schedule Card
                  </label>
                  <label className="inline-flex items-center gap-2 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={ui.show_autopay}
                      onChange={(e) => setUi({ ...ui, show_autopay: e.target.checked })}
                    />
                    Show Autopay Hub
                  </label>
                </div>

                <GlossyButton type="submit" disabled={saving} className="w-full">
                  {saving ? "Saving Institute UI..." : "Save Custom UI for This Institute"}
                </GlossyButton>
              </form>
            </GlossyCard>

            {/* Live Mobile App Preview */}
            <GlossyCard className="lg:col-span-5">
              <h2 className="text-base font-extrabold text-white mb-3 flex items-center gap-2">
                <Smartphone className="h-4 w-4 text-emerald-400" /> Live App Preview ({institute?.slug})
              </h2>
              <div className="rounded-3xl border border-white/15 bg-slate-950 p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-white">
                    {ui.brand_title.trim() || institute?.name || "Institute Home"}
                  </span>
                  {ui.hero_badge.trim() && (
                    <span
                      className="text-[10px] font-bold px-2.5 py-1 rounded-full text-white"
                      style={{ backgroundColor: ui.accent_hex }}
                    >
                      {ui.hero_badge}
                    </span>
                  )}
                </div>

                {ui.welcome_banner.trim() && (
                  <div
                    className="rounded-2xl p-3 text-xs font-semibold text-white"
                    style={{ backgroundColor: ui.accent_hex }}
                  >
                    {ui.welcome_banner}
                  </div>
                )}

                {ui.custom_notice.trim() && (
                  <div className="rounded-2xl border border-white/10 bg-white/5 p-3 text-xs text-slate-200">
                    <div className="text-[10px] uppercase tracking-wider text-slate-400 mb-1">Institute Notice</div>
                    {ui.custom_notice}
                  </div>
                )}

                {ui.custom_cta_label.trim() && (
                  <div
                    className="rounded-xl py-2.5 px-3 text-center text-xs font-bold text-white"
                    style={{ backgroundColor: ui.accent_hex }}
                  >
                    {ui.custom_cta_label}
                  </div>
                )}

                <div className="rounded-2xl border border-white/10 bg-white/5 p-3 text-[11px] text-slate-400">
                  Core Udaan Flow Modules (Always Active):
                  <div className="mt-1.5 flex flex-wrap gap-1.5 text-[10px] text-slate-200">
                    <span className="px-2 py-0.5 rounded bg-white/10">Admissions</span>
                    {ui.show_courses && <span className="px-2 py-0.5 rounded bg-white/10">Courses</span>}
                    {ui.show_demos && <span className="px-2 py-0.5 rounded bg-white/10">Demos</span>}
                    {ui.show_autopay && <span className="px-2 py-0.5 rounded bg-white/10">Attendance &amp; UPI</span>}
                  </div>
                </div>
              </div>
            </GlossyCard>
          </div>
        )}
      </div>
    </div>
  );
}
