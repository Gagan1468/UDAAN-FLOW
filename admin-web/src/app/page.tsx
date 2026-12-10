"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, UserMe } from "@/lib/api";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    apiFetch<UserMe>("/auth/me")
      .then(() => router.replace("/dashboard"))
      .catch(() => router.replace("/login"));
  }, [router]);

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <div className="y2k-bevel-card px-8 py-6 text-center font-bold text-slate-200">
        Loading Udaan Flow Admin Portal...
      </div>
    </div>
  );
}
