import React from "react";
import Link from "next/link";

export default function WelcomePage() {
  return (
    <main
      style={{
        minHeight: "100vh",
        background: "#000000",
        color: "#ffffff",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "24px",
        fontFamily: 'var(--font-display, "Sora", sans-serif)',
      }}
    >
      <div
        style={{
          maxWidth: 520,
          width: "100%",
          border: "1px solid rgba(255,255,255,0.22)",
          background: "rgba(255,255,255,0.04)",
          padding: "36px",
        }}
      >
        <div
          style={{
            display: "inline-block",
            fontFamily: "var(--font-mono)",
            fontSize: 11,
            letterSpacing: "0.2em",
            textTransform: "uppercase",
            background: "rgba(16,185,129,0.18)",
            color: "#6ee7b7",
            padding: "8px 14px",
            marginBottom: "20px",
          }}
        >
          [ SUBSCRIPTION ACTIVE ]
        </div>
        <h1 style={{ fontWeight: 200, fontSize: 38, margin: "0 0 12px" }}>
          Welcome to Udaan Flow
        </h1>
        <p
          style={{
            color: "rgba(255,255,255,0.68)",
            fontSize: 15,
            lineHeight: 1.6,
            marginBottom: "28px",
          }}
        >
          Your 7-day free trial and subscription checkout completed successfully.
          You can now sign in to your Admin Portal or return to the home page.
        </p>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "12px" }}>
          <a
            href="https://preview-2awr--udaan-flow-admin.amplify.app/login"
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: 12,
              letterSpacing: "0.18em",
              textTransform: "uppercase",
              padding: "14px 24px",
              background: "rgba(255,255,255,0.14)",
              border: "1px solid rgba(255,255,255,0.3)",
              color: "#ffffff",
              textDecoration: "none",
            }}
          >
            Open Admin Portal
          </a>
          <Link
            href="/"
            style={{
              fontFamily: "var(--font-mono)",
              fontSize: 12,
              letterSpacing: "0.18em",
              textTransform: "uppercase",
              padding: "14px 24px",
              border: "1px solid rgba(255,255,255,0.18)",
              color: "rgba(255,255,255,0.75)",
              textDecoration: "none",
            }}
          >
            Back Home
          </Link>
        </div>
      </div>
    </main>
  );
}
