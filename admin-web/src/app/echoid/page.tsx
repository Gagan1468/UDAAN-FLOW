"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import "./echoid.css";

const VIDEO_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_133255_956f653f-5d80-4b06-abd5-0f46c98b60fa.mp4";
const POSTER_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_132328_5f9029c8-218f-4489-82b6-29ff2849920e.png";

export default function EchoIdHero() {
  const router = useRouter();
  const [menuOpen, setMenuOpen] = useState(false);
  const [email, setEmail] = useState("");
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
    if (menuOpen) {
      el.removeAttribute("inert");
    } else {
      el.setAttribute("inert", "");
    }
  }, [menuOpen]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && menuOpen) {
        setMenuOpen(false);
        toggleRef.current?.focus();
      }
    }
    function onResize() {
      if (window.innerWidth >= 901 && menuOpen) {
        setMenuOpen(false);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("resize", onResize);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("resize", onResize);
    };
  }, [menuOpen]);

  function handleFormSubmit(e: React.FormEvent) {
    e.preventDefault();
    router.push("/login");
  }

  return (
    <section className="hero">
      <div className="hero__media" aria-hidden="true">
        <video
          autoPlay
          muted
          loop
          playsInline
          preload="auto"
          poster={POSTER_URL}
        >
          <source src={VIDEO_URL} type="video/mp4" />
        </video>
      </div>

      <div className="hero__scrim" aria-hidden="true" />

      <nav className="nav" aria-label="Primary">
        <a href="#top" className="nav__logo">
          ECHOID
        </a>

        <div className="nav__cluster">
          <div className="nav__links">
            <a href="#story" className="nav__link">Story</a>
            <a href="#platforms" className="nav__link">Platforms</a>
            <a href="#identity" className="nav__link">Identity</a>
            <a href="#contact" className="nav__link">Contact</a>
          </div>

          <a
            href="#join"
            className="nav__cta"
            onClick={(e) => {
              e.preventDefault();
              router.push("/login");
            }}
          >
            Join up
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
        {["Story", "Platforms", "Identity", "Contact"].map((label, idx) => (
          <a
            key={label}
            href={`#${label.toLowerCase()}`}
            className="mobile-menu__link mobile-menu__item"
            style={{ "--i": idx } as React.CSSProperties}
            onClick={() => setMenuOpen(false)}
          >
            {label}
          </a>
        ))}
        <a
          href="#join"
          className="mobile-menu__cta mobile-menu__item"
          style={{ "--i": 4 } as React.CSSProperties}
          onClick={(e) => {
            e.preventDefault();
            setMenuOpen(false);
            router.push("/login");
          }}
        >
          Join up
        </a>
      </div>

      <div className="hero__body">
        <div className="panel">
          <div className="chip">[ Voice entry ]</div>
          <h1 className="panel__title">ECHOID</h1>
          <p className="panel__tagline">Your voice ID to the E network.</p>

          <form
            action="#"
            method="post"
            noValidate
            className="panel__form"
            onSubmit={handleFormSubmit}
          >
            <label htmlFor="echoid-email" className="sr-only">
              Email
            </label>
            <input
              id="echoid-email"
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="panel__input"
            />
            <button type="submit" className="btn btn--ghost">
              Proceed using email
            </button>
            <button
              type="button"
              className="btn btn--solid"
              onClick={() => router.push("/login")}
            >
              Access
            </button>
          </form>

          <a
            href="#invite"
            className="panel__referral"
            onClick={(e) => {
              e.preventDefault();
              router.push("/login");
            }}
          >
            I&apos;ve got an invite key
          </a>
        </div>
      </div>

      <footer className="legal">
        Opening an e.xyz account signals that you accept our{" "}
        <a href="#privacy-notice">Privacy Notice</a> and{" "}
        <a href="#service-contract">Service Contract</a>.
      </footer>
    </section>
  );
}
