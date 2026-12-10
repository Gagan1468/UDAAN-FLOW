"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ShieldCheck } from "lucide-react";
import { ApiError, apiFetch } from "@/lib/api";
import { GlossyButton, GlossyCard } from "@/components/Y2KUI";

function MfaContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const isSetup = searchParams.get("setup") === "1";
  const isIpRecovery = searchParams.get("ip_recovery") === "1";

  const [code, setCode] = useState("");
  const [setupSecret, setSetupSecret] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (isSetup) {
      apiFetch<{ secret: string; provisioning_uri: string }>("/auth/mfa/setup", {
        method: "POST",
      })
        .then((res) => setSetupSecret(res.secret))
        .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to initialize MFA."));
    }
  }, [isSetup]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (isSetup) {
        await apiFetch("/auth/mfa/setup/confirm", {
          method: "POST",
          body: JSON.stringify({ totp_code: code.trim() }),
        });
        router.push("/dashboard");
        return;
      }

      if (isIpRecovery) {
        await apiFetch("/auth/recovery/ip-verify", {
          method: "POST",
          body: JSON.stringify({ totp_code: code.trim() }),
        });
        router.push("/dashboard");
        return;
      }

      const challengeToken = sessionStorage.getItem("udaan_mfa_challenge");
      if (!challengeToken) {
        setError("MFA session expired. Please sign in again.");
        return;
      }
      await apiFetch("/auth/mfa/verify", {
        method: "POST",
        body: JSON.stringify({
          challenge_token: challengeToken,
          totp_code: code.trim(),
        }),
      });
      sessionStorage.removeItem("udaan_mfa_challenge");
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Verification failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <GlossyCard className="w-full max-w-md space-y-5 p-7">
        <div className="flex items-center gap-3">
          <div className="h-11 w-11 rounded-2xl y2k-btn-pink flex items-center justify-center">
            <ShieldCheck className="h-6 w-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-extrabold text-white">
              {isSetup
                ? "Set Up Authenticator MFA"
                : isIpRecovery
                  ? "Verify New Network IP"
                  : "Two-Factor Verification"}
            </h1>
            <p className="text-xs font-semibold text-blue-300">
              Udaan Flow Security Gate
            </p>
          </div>
        </div>

        {isSetup && setupSecret && (
          <div className="rounded-2xl border border-blue-500/50 bg-blue-950/60 p-4 text-xs text-slate-200 space-y-1">
            <div className="font-bold">Add this TOTP secret to your Authenticator app:</div>
            <code className="block break-all font-mono text-sm font-bold text-blue-300 select-all">
              {setupSecret}
            </code>
          </div>
        )}

        {isIpRecovery && (
          <div className="rounded-2xl border-2 border-amber-300 bg-amber-50 p-3 text-xs font-semibold text-amber-950">
            Your current IP address is outside the institute allowlist. Enter your authenticator code to authorize this session.
          </div>
        )}

        {error && (
          <div role="alert" className="rounded-2xl border-2 border-rose-400 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-900">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="totp" className="block text-sm font-bold text-slate-200 mb-1">
              6-Digit Authenticator Code
            </label>
            <input
              id="totp"
              type="text"
              inputMode="numeric"
              required
              maxLength={8}
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className="w-full rounded-2xl border-2 border-slate-300 bg-white px-4 py-2.5 text-center text-lg font-mono tracking-widest text-slate-900 focus:border-blue-600 focus:outline-none"
              placeholder="123456"
            />
          </div>
          <GlossyButton type="submit" disabled={submitting} className="w-full">
            {submitting ? "Verifying..." : "Verify & Continue"}
          </GlossyButton>
        </form>
      </GlossyCard>
    </div>
  );
}

export default function MfaPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center font-bold">Loading MFA...</div>}>
      <MfaContent />
    </Suspense>
  );
}
