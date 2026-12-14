"use client";

import React, { useEffect, useRef } from "react";

function stepSpring(
  state: { x: number; v: number },
  target: number,
  stiffness: number,
  damping: number,
  dt: number
): number {
  const steps = Math.max(1, Math.ceil(dt / (1 / 120)));
  const h = dt / steps;
  for (let i = 0; i < steps; i++) {
    const force = -stiffness * (state.x - target) - damping * state.v;
    state.v += force * h;
    state.x += state.v * h;
  }
  return state.x;
}

export default function MagneticButton({
  children,
  disabled,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  const btnRef = useRef<HTMLButtonElement | null>(null);
  const labelRef = useRef<HTMLSpanElement | null>(null);

  useEffect(() => {
    const btn = btnRef.current;
    const label = labelRef.current;
    if (!btn || !label) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    const sx = { x: 0, v: 0 };
    const sy = { x: 0, v: 0 };
    let tx = 0;
    let ty = 0;
    let hovering = false;
    let raf = 0;
    let last = performance.now();

    function tick(now: number) {
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      const stiffness = hovering ? 900 : 280;
      const damping = hovering ? 50 : 22;
      const x = stepSpring(sx, tx, stiffness, damping, dt);
      const y = stepSpring(sy, ty, stiffness, damping, dt);
      if (btn && label) {
        btn.style.transform = `translate3d(${(x * 0.35).toFixed(2)}px, ${(y * 0.35).toFixed(2)}px, 0)`;
        label.style.transform = `translate3d(${(x * 0.15).toFixed(2)}px, ${(y * 0.15).toFixed(2)}px, 0)`;
      }
      if (!hovering && Math.abs(sx.x) < 0.05 && Math.abs(sy.x) < 0.05) {
        raf = 0;
        if (btn && label) {
          btn.style.transform = "";
          label.style.transform = "";
        }
      } else {
        raf = requestAnimationFrame(tick);
      }
    }

    function start() {
      if (!raf) {
        last = performance.now();
        raf = requestAnimationFrame(tick);
      }
    }

    function onMove(e: PointerEvent) {
      if (!btn || disabled) return;
      const r = btn.getBoundingClientRect();
      tx = Math.max(-24, Math.min(24, e.clientX - (r.left + r.width / 2)));
      ty = Math.max(-14, Math.min(14, e.clientY - (r.top + r.height / 2)));
      hovering = true;
      start();
    }

    function onLeave() {
      hovering = false;
      tx = 0;
      ty = 0;
      start();
    }

    btn.addEventListener("pointermove", onMove);
    btn.addEventListener("pointerleave", onLeave);
    return () => {
      btn.removeEventListener("pointermove", onMove);
      btn.removeEventListener("pointerleave", onLeave);
      if (raf) cancelAnimationFrame(raf);
    };
  }, [disabled]);

  return (
    <button ref={btnRef} disabled={disabled} {...props}>
      <span ref={labelRef} style={{ display: "inline-block", willChange: "transform" }}>
        {children}
      </span>
    </button>
  );
}
