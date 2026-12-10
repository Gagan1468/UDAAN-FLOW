"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Sparkles } from "lucide-react";
import { ApiError, apiFetch, LoginResult } from "@/lib/api";
import { GlossyButton, GlossyCard } from "@/components/Y2KUI";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<LoginResult>("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: email.trim(),
          password,
          client_type: "WEB",
        }),
      });

      if (res.status === "MFA_REQUIRED" && res.challenge_token) {
        sessionStorage.setItem("udaan_mfa_challenge", res.challenge_token);
        router.push("/mfa");
        return;
      }
      if (res.status === "MFA_SETUP_REQUIRED") {
        router.push("/mfa?setup=1");
        return;
      }
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <GlossyCard className="w-full max-w-md space-y-6 p-7">
        <div className="flex items-center gap-3">
          <img
            src="/logo.png"
            alt="Udaan Flow Logo"
            className="h-12 w-12 rounded-2xl border border-white/25 object-cover shadow-lg"
          />
          <div>
            <h1 className="text-2xl font-extrabold text-white">Udaan Flow</h1>
            <p className="text-xs font-bold uppercase tracking-wider text-blue-400">
              Restricted Institute Admin Portal
            </p>
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-2xl border border-rose-500/60 bg-rose-950/60 px-4 py-3 text-sm font-semibold text-rose-200">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="block text-sm font-bold text-slate-200 mb-1">
              Institute Email
            </label>
            <input
              id="email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-2xl border-2 border-slate-300 bg-white px-4 py-2.5 text-slate-900 focus:border-blue-600 focus:outline-none"
              placeholder="owner@institute.in"
            />
          </div>

          <div>
            <label htmlFor="password" className="block text-sm font-bold text-slate-200 mb-1">
              Password
            </label>
            <input
              id="password"
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-2xl border-2 border-slate-300 bg-white px-4 py-2.5 text-slate-900 focus:border-blue-600 focus:outline-none"
              placeholder="••••••••••••"
            />
          </div>

          <GlossyButton type="submit" disabled={submitting} className="w-full flex items-center justify-center gap-2">
            <Lock className="h-4 w-4" />
            {submitting ? "Signing in..." : "Sign In Securely"}
          </GlossyButton>
        </form>

        <p className="text-xs text-slate-400 text-center">
          Protected by Argon2id, HttpOnly session cookies, CSRF tokens, and mandatory MFA for Owners &amp; Admins.
        </p>
        <div className="text-center pt-1">
          <Link href="/developer" className="text-xs font-semibold text-cyan-300/80 hover:text-cyan-200 underline underline-offset-4">
            Developer Panel (Provision Institutes)
          </Link>
        </div>
      </GlossyCard>
    </div>
  );
}
