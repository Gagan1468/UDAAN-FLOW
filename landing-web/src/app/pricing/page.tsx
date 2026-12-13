import React from "react";
import { cookies, headers } from "next/headers";
import PricingClient from "./PricingClient";

export const dynamic = "force-dynamic";

export default async function PricingPage({
  searchParams,
}: {
  searchParams: Promise<{ email?: string }>;
}) {
  const hdrs = await headers();
  const rawCountry = hdrs.get("x-vercel-ip-country")?.trim().toUpperCase();
  const validCountry =
    rawCountry && /^[A-Z]{2}$/.test(rawCountry) ? rawCountry : undefined;

  const params = await searchParams;
  const cookieStore = await cookies();
  const signedInEmail =
    params.email?.trim() ||
    cookieStore.get("udaan_user_email")?.value?.trim() ||
    undefined;

  return (
    <PricingClient
      initialCountryCode={validCountry}
      initialEmail={signedInEmail}
    />
  );
}
