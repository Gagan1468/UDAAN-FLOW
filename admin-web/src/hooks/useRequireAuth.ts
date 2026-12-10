"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, apiFetch, UserMe } from "@/lib/api";

export function useRequireAuth(allowedRoles?: string[]) {
  const router = useRouter();
  const [me, setMe] = useState<UserMe | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    apiFetch<UserMe>("/auth/me")
      .then((user) => {
        if (!mounted) return;
        if (!user.role || !["INSTITUTE_OWNER", "ADMINISTRATOR", "ADMISSION_STAFF"].includes(user.role)) {
          router.replace("/login");
          return;
        }
        if (allowedRoles && !allowedRoles.includes(user.role)) {
          router.replace("/dashboard");
          return;
        }
        setMe(user);
      })
      .catch((err) => {
        if (!mounted) return;
        if (err instanceof ApiError && err.code === "IP_ALLOWLIST_BLOCKED") {
          router.replace("/mfa?ip_recovery=1");
          return;
        }
        router.replace("/login");
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [router, allowedRoles]);

  return { me, loading };
}
