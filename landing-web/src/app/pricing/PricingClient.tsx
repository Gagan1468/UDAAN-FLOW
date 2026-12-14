"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { initializePaddle, type Environments, type Paddle } from "@paddle/paddle-js";
import { PRICING_TIERS } from "@/config/pricingTiers";
import MagneticButton from "@/components/MagneticButton";

interface PricingClientProps {
  initialCountryCode?: string;
  initialEmail?: string;
}

export default function PricingClient({
  initialCountryCode,
  initialEmail,
}: PricingClientProps) {
  const router = useRouter();
  const [paddle, setPaddle] = useState<Paddle | null>(null);
  const [billing, setBilling] = useState<"month" | "year">("month");
  const [customerEmail, setCustomerEmail] = useState(initialEmail ?? "");
  const [priceMap, setPriceMap] = useState<Record<string, string>>({});
  const [currencyCode, setCurrencyCode] = useState<string>("");
  const [loadingPrices, setLoadingPrices] = useState(true);
  const [configError, setConfigError] = useState<string | null>(null);
  const [checkoutError, setCheckoutError] = useState<string | null>(null);

  const paddleEnv = process.env.NEXT_PUBLIC_PADDLE_ENV;
  const paddleToken = process.env.NEXT_PUBLIC_PADDLE_CLIENT_TOKEN;

  const allPriceItems = useMemo(
    () =>
      PRICING_TIERS.flatMap((t) => [
        { priceId: t.priceId.month, quantity: 1 },
        { priceId: t.priceId.year, quantity: 1 },
      ]),
    []
  );

  useEffect(() => {
    if (paddleEnv !== "sandbox" && paddleEnv !== "production") {
      setConfigError(
        "Missing or invalid NEXT_PUBLIC_PADDLE_ENV. Set it to 'sandbox' or 'production'."
      );
      setLoadingPrices(false);
      return;
    }
    if (!paddleToken) {
      setConfigError(
        "Missing NEXT_PUBLIC_PADDLE_CLIENT_TOKEN. Set your Paddle client-side token."
      );
      setLoadingPrices(false);
      return;
    }

    let cancelled = false;

    initializePaddle({
      environment: paddleEnv as Environments,
      token: paddleToken,
      eventCallback: (event) => {
        if (event.name === "checkout.completed") {
          router.push("/welcome");
        }
      },
    })
      .then(async (instance) => {
        if (!instance || cancelled) return;
        setPaddle(instance);

        const preview = await instance.PricePreview({
          items: allPriceItems,
          ...(initialCountryCode
            ? { address: { countryCode: initialCountryCode } }
            : {}),
        });

        if (cancelled) return;

        const nextPrices: Record<string, string> = {};
        for (const item of preview.data.details.lineItems) {
          nextPrices[item.price.id] = item.formattedTotals.total;
        }
        setPriceMap(nextPrices);
        setCurrencyCode(preview.data.currencyCode);
        setLoadingPrices(false);
      })
      .catch((err) => {
        if (cancelled) return;
        setConfigError(
          err instanceof Error ? err.message : "Failed to initialize Paddle pricing."
        );
        setLoadingPrices(false);
      });

    return () => {
      cancelled = true;
    };
  }, [paddleEnv, paddleToken, initialCountryCode, allPriceItems, router]);

  function handleSubscribe(priceId: string) {
    setCheckoutError(null);
    if (!paddle) {
      setCheckoutError("Paddle Checkout is not ready yet.");
      return;
    }
    const cleanEmail = customerEmail.trim();
    paddle.Checkout.open({
      items: [{ priceId, quantity: 1 }],
      ...(cleanEmail ? { customer: { email: cleanEmail } } : {}),
      settings: {
        displayMode: "overlay",
        variant: "one-page",
        theme: "dark",
        successUrl: `${window.location.origin}/welcome`,
      },
    });
  }

  return (
    <main
      style={{
        minHeight: "100vh",
        background: "#000000",
        color: "#ffffff",
        padding: "clamp(24px, 4vw, 56px) clamp(20px, 5vw, 80px)",
        fontFamily: 'var(--font-display, "Sora", sans-serif)',
      }}
    >
      <header
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "16px",
          marginBottom: "48px",
        }}
      >
        <Link
          href="/"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "12px",
            color: "#ffffff",
            textDecoration: "none",
          }}
        >
          <img
            src="/logo.png"
            alt="Udaan Flow"
            style={{ width: 28, height: 28, borderRadius: 6 }}
          />
          <span style={{ fontWeight: 200, letterSpacing: "0.16em", fontSize: 22 }}>
            UDAAN FLOW
          </span>
        </Link>

        <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
          <Link
            href="/"
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: 12,
              letterSpacing: "0.16em",
              textTransform: "uppercase",
              color: "rgba(255,255,255,0.68)",
              textDecoration: "none",
            }}
          >
            Home
          </Link>
        </div>
      </header>

      <section style={{ maxWidth: 1120, margin: "0 auto" }}>
        <div
          style={{
            display: "inline-block",
            fontFamily: "var(--font-mono)",
            fontSize: 11,
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            background: "rgba(255,255,255,0.09)",
            padding: "10px 16px",
          }}
        >
          [ 7-DAY FREE TRIAL • ALL PLANS ]
        </div>

        <h1
          style={{
            fontWeight: 200,
            fontSize: "clamp(36px, 5vw, 68px)",
            letterSpacing: "0.02em",
            lineHeight: 1.05,
            margin: "20px 0 12px",
          }}
        >
          Choose your plan
        </h1>
        <p
          style={{
            fontFamily: "var(--font-mono)",
            fontSize: 13,
            letterSpacing: "0.08em",
            color: "rgba(255,255,255,0.62)",
            marginBottom: "28px",
          }}
        >
          LOCALIZED PRICING{currencyCode ? ` (${currencyCode})` : ""} •{" "}
          {initialCountryCode ? `REGION: ${initialCountryCode}` : "AUTO-DETECTED BY IP"}
        </p>

        {/* Billing Cycle Toggle + Optional Email Prefill */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "16px",
            marginBottom: "32px",
          }}
        >
          <div
            role="group"
            aria-label="Billing interval"
            style={{
              position: "relative",
              display: "inline-grid",
              gridTemplateColumns: "1fr 1fr",
              border: "1px solid rgba(255,255,255,0.22)",
              overflow: "hidden",
            }}
          >
            <span
              aria-hidden="true"
              style={{
                position: "absolute",
                inset: 0,
                width: "50%",
                background: "rgba(255,255,255,0.16)",
                transform: `translate3d(${billing === "year" ? "100%" : "0%"}, 0, 0)`,
                transition: "transform 420ms cubic-bezier(0.22, 1.18, 0.36, 1)",
                pointerEvents: "none",
              }}
            />
            {(["month", "year"] as const).map((interval) => {
              const active = billing === interval;
              return (
                <button
                  key={interval}
                  type="button"
                  onClick={() => setBilling(interval)}
                  style={{
                    position: "relative",
                    zIndex: 1,
                    fontFamily: "var(--font-mono)",
                    fontSize: 12,
                    letterSpacing: "0.18em",
                    textTransform: "uppercase",
                    padding: "12px 22px",
                    border: "none",
                    cursor: "pointer",
                    background: "transparent",
                    color: active ? "#ffffff" : "rgba(255,255,255,0.58)",
                    transition: "color 200ms ease",
                  }}
                >
                  {interval === "month" ? "Monthly" : "Yearly"}
                </button>
              );
            })}
          </div>

          <input
            type="email"
            aria-label="Customer email (optional)"
            placeholder="Email for checkout (optional)"
            value={customerEmail}
            onChange={(e) => setCustomerEmail(e.target.value)}
            style={{
              width: "min(320px, 100%)",
              background: "transparent",
              border: "none",
              borderBottom: "1px solid rgba(255,255,255,0.28)",
              padding: "10px 4px",
              color: "#ffffff",
              fontSize: 14,
              outline: "none",
            }}
          />
        </div>

        {configError && (
          <div
            role="alert"
            style={{
              border: "1px solid rgba(244,63,94,0.6)",
              background: "rgba(244,63,94,0.12)",
              padding: "16px",
              marginBottom: "24px",
              fontFamily: "var(--font-mono)",
              fontSize: 13,
              color: "#fda4af",
            }}
          >
            {configError}
          </div>
        )}

        {checkoutError && (
          <div
            role="alert"
            style={{
              border: "1px solid rgba(244,63,94,0.6)",
              background: "rgba(244,63,94,0.12)",
              padding: "14px",
              marginBottom: "20px",
              fontFamily: "var(--font-mono)",
              fontSize: 12,
              color: "#fda4af",
            }}
          >
            {checkoutError}
          </div>
        )}

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
            gap: "20px",
          }}
        >
          {PRICING_TIERS.map((tier) => {
            const activePriceId = tier.priceId[billing];
            const formattedTotal = priceMap[activePriceId];
            const isPro = tier.name === "Pro";

            return (
              <article
                key={tier.name}
                style={{
                  border: isPro
                    ? "1px solid rgba(255,255,255,0.45)"
                    : "1px solid rgba(255,255,255,0.16)",
                  background: isPro
                    ? "rgba(255,255,255,0.06)"
                    : "rgba(255,255,255,0.02)",
                  padding: "28px",
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "space-between",
                  gap: "24px",
                }}
              >
                <div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                    }}
                  >
                    <h2 style={{ fontWeight: 300, fontSize: 24, margin: 0 }}>
                      {tier.name}
                    </h2>
                    {isPro && (
                      <span
                        style={{
                          fontFamily: "var(--font-mono)",
                          fontSize: 10,
                          letterSpacing: "0.18em",
                          textTransform: "uppercase",
                          background: "rgba(255,255,255,0.14)",
                          padding: "5px 10px",
                        }}
                      >
                        Popular
                      </span>
                    )}
                  </div>

                  <p
                    style={{
                      color: "rgba(255,255,255,0.62)",
                      fontSize: 14,
                      lineHeight: 1.5,
                      marginTop: 10,
                      minHeight: 42,
                    }}
                  >
                    {tier.description}
                  </p>

                  <div style={{ margin: "24px 0" }}>
                    <div
                      style={{
                        fontSize: 38,
                        fontWeight: 200,
                        letterSpacing: "0.02em",
                      }}
                    >
                      {loadingPrices ? "Loading..." : formattedTotal || "Unavailable"}
                    </div>
                    <div
                      style={{
                        fontFamily: "var(--font-mono)",
                        fontSize: 11,
                        letterSpacing: "0.14em",
                        textTransform: "uppercase",
                        color: "rgba(255,255,255,0.48)",
                        marginTop: 4,
                      }}
                    >
                      per {billing === "month" ? "month" : "year"} • 7-day free trial
                    </div>
                  </div>

                  <ul
                    style={{
                      listStyle: "none",
                      padding: 0,
                      margin: 0,
                      display: "grid",
                      gap: "10px",
                      fontSize: 13,
                      color: "rgba(255,255,255,0.82)",
                    }}
                  >
                    {tier.features.map((f) => (
                      <li key={f}>+ {f}</li>
                    ))}
                  </ul>
                </div>

                <MagneticButton
                  type="button"
                  disabled={loadingPrices || !paddle || !formattedTotal}
                  onClick={() => handleSubscribe(activePriceId)}
                  style={{
                    width: "100%",
                    padding: "16px 20px",
                    border: "1px solid rgba(255,255,255,0.28)",
                    background: isPro
                      ? "rgba(255,255,255,0.14)"
                      : "rgba(255,255,255,0.06)",
                    color: "#ffffff",
                    fontFamily: "var(--font-mono)",
                    fontSize: 12,
                    letterSpacing: "0.2em",
                    textTransform: "uppercase",
                    cursor:
                      loadingPrices || !paddle || !formattedTotal
                        ? "not-allowed"
                        : "pointer",
                    opacity: loadingPrices || !paddle || !formattedTotal ? 0.55 : 1,
                  }}
                >
                  Subscribe
                </MagneticButton>
              </article>
            );
          })}
        </div>
      </section>
    </main>
  );
}
