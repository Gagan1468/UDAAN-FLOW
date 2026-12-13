"use client";

import React, { useEffect, useRef, useState } from "react";

const VIDEO_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_133255_956f653f-5d80-4b06-abd5-0f46c98b60fa.mp4";
const POSTER_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_132328_5f9029c8-218f-4489-82b6-29ff2849920e.png";

const rawAdminUrl = process.env.NEXT_PUBLIC_ADMIN_URL || "";
const ADMIN_URL = (
  !rawAdminUrl || rawAdminUrl.includes("localhost")
    ? "https://preview-2awr--udaan-flow-admin.amplify.app"
    : rawAdminUrl
).replace(/\/$/, "");

type ModalKey = "story" | "platforms" | "identity" | "invite" | "privacy" | "contract" | null;

const MODAL_CONTENT: Record<Exclude<ModalKey, null>, { title: string; body: string }> = {
  story: {
    title: "Story — Udaan Flow",
    body: "Udaan Flow is built for coaching institutes across India to unify admission enquiries, demo class scheduling, staff accountability, and attendance-gated daily fee autopay under one secure multi-tenant platform.",
  },
  platforms: {
    title: "Platforms",
    body: "Available on Android (Jetpack Compose + Keystore security) for students and parents, and on the Restricted Web Admin Portal (port 3000) for institute owners, administrators, and admission staff.",
  },
  identity: {
    title: "Security & Identity",
    body: "Protected by Argon2id hashing, mandatory TOTP MFA for owners and administrators, PostgreSQL Row-Level Security tenant isolation, 50m GPS + Wi-Fi BSSID check-in, and DPDP Act minor-privacy controls.",
  },
  invite: {
    title: "Institute Invite Key",
    body: "Institute staff and administrators are onboarded via formal Owner appointment. Download the Udaan Flow Android app to join your institute as a student or guardian, or sign in to the Admin Portal.",
  },
  privacy: {
    title: "Privacy Notice",
    body: "Udaan Flow collects only information necessary for coaching admissions and attendance-verified fee processing. We never collect Aadhaar numbers and never use student data for advertising or unrelated model training.",
  },
  contract: {
    title: "Service Contract",
    body: "Each institute's data is strictly isolated. Attendance-gated daily autopay (e.g. ₹35.61/day) requires explicit student or guardian consent and automatically skips Owner-approved holidays and absent days.",
  },
};

export default function UdaanFlowLandingPage() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [activeModal, setActiveModal] = useState<ModalKey>(null);
  const toggleRef = useRef<HTMLButtonElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (menuOpen) {
      document.body.classList.add("menu-open");
    } else {
      document.body.classList.remove("menu-open");
    }
    return () => {
      document.body.classList.remove("menu-open");
    };
  }, [menuOpen]);

  useEffect(() => {
    const el = menuRef.current;
    if (!el) return;
    if (menuOpen) el.removeAttribute("inert");
    else el.setAttribute("inert", "");
  }, [menuOpen]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        if (activeModal) setActiveModal(null);
        else if (menuOpen) {
          setMenuOpen(false);
          toggleRef.current?.focus();
        }
      }
    }
    function onResize() {
      if (window.innerWidth >= 901 && menuOpen) setMenuOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("resize", onResize);
    };
  }, [menuOpen, activeModal]);

  function goToAdminLogin() {
    window.location.href = `${ADMIN_URL}/login`;
  }

  function handleFormSubmit(e: React.FormEvent) {
    e.preventDefault();
    goToAdminLogin();
  }

  return (
    <section className="hero">
      <div className="hero__media" aria-hidden="true">
        <video autoPlay muted loop playsInline preload="auto" poster={POSTER_URL}>
          <source src={VIDEO_URL} type="video/mp4" />
        </video>
      </div>

      <div className="hero__scrim" aria-hidden="true" />

      <nav className="nav" aria-label="Primary">
        <a href="#top" className="nav__brand">
          <img src="/logo.png" alt="Udaan Flow Logo" className="nav__logo-img" />
          <span className="nav__logo">UDAAN FLOW</span>
        </a>

        <div className="nav__cluster">
          <div className="nav__links">
            <button type="button" className="nav__link" onClick={() => setActiveModal("story")}>
              Story
            </button>
            <button type="button" className="nav__link" onClick={() => setActiveModal("platforms")}>
              Platforms
            </button>
            <button type="button" className="nav__link" onClick={() => setActiveModal("identity")}>
              Identity
            </button>
            <a href="/pricing" className="nav__link">
              Pricing
            </a>
            <a href="/downloads/udaan-flow.apk" download="udaan-flow.apk" className="nav__link">
              Download APK
            </a>
          </div>

          <a href={`${ADMIN_URL}/login`} className="nav__cta">
            Sign In
          </a>

          <button
            ref={toggleRef}
            type="button"
            className="nav__toggle"
            aria-expanded={menuOpen}
            aria-controls="mobileMenu"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            <span className="nav__bar nav__bar--1" />
            <span className="nav__bar nav__bar--2" />
            <span className="nav__bar nav__bar--3" />
          </button>
        </div>
      </nav>

      <div
        ref={menuRef}
        id="mobileMenu"
        role="dialog"
        aria-modal="true"
        aria-label="Site menu"
        aria-hidden={!menuOpen}
        className={`mobile-menu ${menuOpen ? "is-open" : ""}`}
        onClick={(e) => {
          if (e.target === e.currentTarget) {
            setMenuOpen(false);
            toggleRef.current?.focus();
          }
        }}
      >
        {(["story", "platforms", "identity"] as const).map((key, idx) => (
          <button
            key={key}
            type="button"
            className="mobile-menu__link mobile-menu__item"
            style={{ "--i": idx } as React.CSSProperties}
            onClick={() => {
              setMenuOpen(false);
              setActiveModal(key);
            }}
          >
            {key}
          </button>
        ))}
        <a
          href="/downloads/udaan-flow.apk"
          download="udaan-flow.apk"
          className="mobile-menu__link mobile-menu__item"
          style={{ "--i": 3 } as React.CSSProperties}
          onClick={() => setMenuOpen(false)}
        >
          Download APK
        </a>
        <a
          href={`${ADMIN_URL}/login`}
          className="mobile-menu__cta mobile-menu__item"
          style={{ "--i": 4 } as React.CSSProperties}
          onClick={() => setMenuOpen(false)}
        >
          Sign In
        </a>
      </div>

      <div className="hero__body">
        <div className="panel">
          <div className="chip">[ Admission entry ]</div>
          <h1 className="panel__title">UDAAN FLOW</h1>
          <p className="panel__tagline">Smart admissions &amp; attendance autopay.</p>

          <form
            action="#"
            method="post"
            noValidate
            className="panel__form"
            onSubmit={handleFormSubmit}
          >
            <label htmlFor="udaan-email" className="sr-only">
              Email
            </label>
            <input
              id="udaan-email"
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="panel__input"
            />
            <button type="submit" className="btn btn--ghost">
              Proceed using email
            </button>
            <button type="button" className="btn btn--solid" onClick={goToAdminLogin}>
              Access Admin Portal
            </button>
          </form>

          <button
            type="button"
            className="panel__referral"
            onClick={() => setActiveModal("invite")}
          >
            I&apos;ve got an invite key
          </button>
        </div>
      </div>

      <footer className="legal">
        Opening an Udaan Flow account signals that you accept our{" "}
        <button type="button" onClick={() => setActiveModal("privacy")}>
          Privacy Notice
        </button>{" "}
        and{" "}
        <button type="button" onClick={() => setActiveModal("contract")}>
          Service Contract
        </button>
        .
      </footer>

      {activeModal && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          onClick={(e) => {
            if (e.target === e.currentTarget) setActiveModal(null);
          }}
        >
          <div className="modal-dialog">
            <h2 className="modal-dialog__title">{MODAL_CONTENT[activeModal].title}</h2>
            <p className="modal-dialog__body">{MODAL_CONTENT[activeModal].body}</p>
            <button type="button" className="btn btn--solid" onClick={() => setActiveModal(null)}>
              Close
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
