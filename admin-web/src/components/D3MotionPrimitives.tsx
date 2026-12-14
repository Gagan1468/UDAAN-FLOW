"use client";

import React, { useEffect, useRef, useState } from "react";
import { D3_SPRINGS, d3Soft, d3Spring, stepSpring } from "@/lib/d3motion";

declare global {
  interface Window {
    __D3_EXPORTING__?: boolean;
    d3Motion?: {
      duration: number;
      fps: number;
      width: number;
      height: number;
      renderAt: (t: number, canvas?: HTMLCanvasElement | null) => boolean;
    };
  }
}

export function MagneticButton({
  children,
  className = "",
  onClick,
  type = "button",
  disabled = false,
  ...rest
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
    let targetX = 0;
    let targetY = 0;
    let hovering = false;
    let rafId = 0;
    let last = performance.now();

    function tick(now: number) {
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      const preset = hovering ? D3_SPRINGS.follow : D3_SPRINGS.settle;
      const x = stepSpring(sx, targetX, preset.stiffness, preset.damping, dt);
      const y = stepSpring(sy, targetY, preset.stiffness, preset.damping, dt);

      if (btn && label) {
        btn.style.transform = `translate3d(${(x * 0.35).toFixed(2)}px, ${(y * 0.35).toFixed(2)}px, 0)`;
        label.style.transform = `translate3d(${(x * 0.15).toFixed(2)}px, ${(y * 0.15).toFixed(2)}px, 0)`;
      }

      const settled =
        !hovering &&
        Math.abs(sx.x) < 0.05 &&
        Math.abs(sy.x) < 0.05 &&
        Math.abs(sx.v) < 0.05 &&
        Math.abs(sy.v) < 0.05;
      if (!settled) {
        rafId = requestAnimationFrame(tick);
      } else {
        rafId = 0;
        if (btn && label) {
          btn.style.transform = "";
          label.style.transform = "";
        }
      }
    }

    function startLoop() {
      if (!rafId) {
        last = performance.now();
        rafId = requestAnimationFrame(tick);
      }
    }

    function onMove(e: PointerEvent) {
      if (!btn || disabled) return;
      const rect = btn.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      targetX = Math.max(-24, Math.min(24, e.clientX - cx));
      targetY = Math.max(-16, Math.min(16, e.clientY - cy));
      hovering = true;
      startLoop();
    }

    function onLeave() {
      hovering = false;
      targetX = 0;
      targetY = 0;
      startLoop();
    }

    btn.addEventListener("pointermove", onMove);
    btn.addEventListener("pointerleave", onLeave);
    return () => {
      btn.removeEventListener("pointermove", onMove);
      btn.removeEventListener("pointerleave", onLeave);
      if (rafId) cancelAnimationFrame(rafId);
    };
  }, [disabled]);

  return (
    <button
      ref={btnRef}
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={className}
      {...rest}
    >
      <span ref={labelRef} className="inline-flex items-center justify-center gap-2 will-change-transform">
        {children}
      </span>
    </button>
  );
}

export function SpringNumber({ value, prefix = "" }: { value: number; prefix?: string }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setDisplay(value);
      return;
    }
    const startVal = display;
    const startTime = performance.now();
    const durMs = 680;
    let raf = 0;

    function frame(now: number) {
      const p = Math.min(1, (now - startTime) / durMs);
      const eased = d3Spring(p);
      setDisplay(Math.round(startVal + (value - startVal) * eased));
      if (p < 1) {
        raf = requestAnimationFrame(frame);
      }
    }
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  return (
    <span style={{ fontVariantNumeric: "tabular-nums" }}>
      {prefix}
      {display}
    </span>
  );
}

export interface ChartDatum {
  label: string;
  value: number;
}

export function DeterministicMetricsChart({
  title,
  subtitle,
  data,
  accentHex = "#2563EB",
}: {
  title: string;
  subtitle: string;
  data: ChartDatum[];
  accentHex?: string;
}) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const W = 960;
    const H = 260;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    canvas.width = W * dpr;
    canvas.height = H * dpr;

    const maxVal = Math.max(1, ...data.map((d) => d.value));

    function drawAt(t: number, targetCanvas?: HTMLCanvasElement | null) {
      const c = targetCanvas || canvas;
      if (!c) return false;
      const g = c.getContext("2d");
      if (!g) return false;

      g.save();
      g.scale(dpr, dpr);
      g.clearRect(0, 0, W, H);

      // Subtle horizontal gridlines
      g.strokeStyle = "#27272a";
      g.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = 26 + ((H - 66) * i) / 4;
        g.beginPath();
        g.moveTo(40, y);
        g.lineTo(W - 24, y);
        g.stroke();
      }

      const count = Math.max(1, data.length);
      const slotW = (W - 80) / count;
      const barW = Math.min(64, slotW * 0.54);

      data.forEach((d, idx) => {
        const stagger = idx * 0.08;
        const p = Math.max(0, Math.min(1, (t - stagger) / 0.75));
        const eased = d3Spring(p);
        const hRatio = (d.value / maxVal) * eased;
        const barH = Math.max(2, (H - 70) * hRatio);
        const x = 44 + idx * slotW + (slotW - barW) / 2;
        const y = H - 38 - barH;

        // Crisp concentric rounded bar
        const r = Math.min(8, barW / 2, barH / 2);
        g.fillStyle = accentHex;
        g.beginPath();
        g.roundRect(x, y, barW, barH, [r, r, 3, 3]);
        g.fill();

        // Value label (soft crossfade)
        const labelAlpha = d3Soft(Math.max(0, Math.min(1, (t - stagger - 0.2) / 0.35)));
        g.fillStyle = `rgba(250, 250, 250, ${labelAlpha.toFixed(3)})`;
        g.font = '600 12px "Inter", sans-serif';
        g.textAlign = "center";
        g.fillText(String(d.value), x + barW / 2, y - 8);

        // X-axis label
        g.fillStyle = "#a1a1aa";
        g.font = '500 11px "Inter", sans-serif';
        g.fillText(d.label, x + barW / 2, H - 14);
      });

      g.restore();
      return true;
    }

    // Expose deterministic Tier-1 D3 Motion hook
    window.d3Motion = {
      duration: 6.0,
      fps: 60,
      width: W,
      height: H,
      renderAt(t: number, targetCanvas?: HTMLCanvasElement | null) {
        return drawAt(t, targetCanvas);
      },
    };

    const start = performance.now();
    let raf = 0;

    function loop(now: number) {
      if (window.__D3_EXPORTING__) return;
      const elapsed = Math.min(2.2, (now - start) / 1000);
      drawAt(elapsed);
      if (elapsed < 2.2) {
        raf = requestAnimationFrame(loop);
      }
    }

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      drawAt(2.2);
    } else {
      raf = requestAnimationFrame(loop);
    }

    return () => {
      if (raf) cancelAnimationFrame(raf);
    };
  }, [data, accentHex]);

  return (
    <div className="y2k-bevel-card p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h2 className="text-base font-semibold text-white">{title}</h2>
          <p className="text-xs text-zinc-400">{subtitle}</p>
        </div>
        <span
          className="rounded-md border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-[11px] font-medium text-zinc-400"
          style={{ fontVariantNumeric: "tabular-nums" }}
        >
          60 FPS
        </span>
      </div>
      <canvas
        ref={canvasRef}
        className="w-full h-[220px] block"
        aria-label={title}
      />
    </div>
  );
}
