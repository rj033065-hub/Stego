"use client";

import { useEffect, useRef } from "react";

export interface GenerativeTreeProps {
  /** Wind intensity 0–1 (default 0.55) */
  windStrength?: number;
  /** Wind speed multiplier (default 1) */
  windSpeed?: number;
  /** Overall opacity 0–1 (default 0.72) */
  opacity?: number;
  /** HSL hue for branches (default 36 = golden) */
  hue?: number;
  /** HSL saturation % (default 55) */
  saturation?: number;
  /** HSL brightness % (default 62) */
  brightness?: number;
  /** Number of ambient particles (default 48) */
  particleAmount?: number;
  className?: string;
  style?: React.CSSProperties;
}

/* ─── Types ────────────────────────────────────────────────── */
interface BranchSeed {
  x: number;
  y: number;
  len: number;
  angle: number;
  width: number;
  depth: number;
  /** normalised tip offset for wind bending (0 = trunk, 1 = tip) */
  tipFraction: number;
}

interface Particle {
  x: number;
  y: number;
  vy: number;
  phase: number;
  radius: number;
  alpha: number;
}

/* ─── Deterministic LCG ────────────────────────────────────── */
function makeLcg(seed: number) {
  let v = seed;
  return () => {
    v = (v * 16807) % 2_147_483_647;
    return (v - 1) / 2_147_483_646;
  };
}

/* ─── Main component ───────────────────────────────────────── */
export function GenerativeTree({
  windStrength = 0.55,
  windSpeed = 1,
  opacity = 0.72,
  hue = 36,
  saturation = 55,
  brightness = 62,
  particleAmount = 48,
  className,
  style,
}: GenerativeTreeProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const container = canvas.parentElement;
    if (!container) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frameId = 0;
    let startTime = 0;
    let visible = false;
    let W = 0;
    let H = 0;
    let dpr = 1;
    let particles: Particle[] = [];

    /* ── build & draw the tree ──────────────────────────────── */
    function buildBranches(w: number, h: number): BranchSeed[] {
      const rand = makeLcg(291);
      const trunk: BranchSeed = {
        x: w * 0.5,
        y: h * 0.97,
        len: Math.min(h * 0.52, w * 0.68) * 0.58,
        angle: -Math.PI / 2,
        width: Math.max(1.6, Math.min(6, w / 180)),
        depth: 0,
        tipFraction: 0,
      };
      const stack: BranchSeed[] = [trunk];
      const result: BranchSeed[] = [];

      while (stack.length) {
        const b = stack.pop()!;
        result.push(b);
        if (b.depth >= 10 || b.len < 1.8) continue;

        const childLen = b.len * (0.68 + rand() * 0.1);
        const spread = 0.32 + rand() * 0.26;
        // slight rightward lean (matches the reference image)
        const lean = 0.04 + rand() * 0.06;

        stack.push(
          {
            x: b.x + Math.cos(b.angle) * b.len,
            y: b.y + Math.sin(b.angle) * b.len,
            len: childLen,
            angle: b.angle - spread + lean,
            width: b.width * 0.70,
            depth: b.depth + 1,
            tipFraction: b.tipFraction + (1 - b.tipFraction) * 0.5,
          },
          {
            x: b.x + Math.cos(b.angle) * b.len,
            y: b.y + Math.sin(b.angle) * b.len,
            len: childLen,
            angle: b.angle + spread + lean,
            width: b.width * 0.70,
            depth: b.depth + 1,
            tipFraction: b.tipFraction + (1 - b.tipFraction) * 0.5,
          }
        );
      }
      return result;
    }

    let branches: BranchSeed[] = [];

    function resize() {
      const rect = container!.getBoundingClientRect();
      W = Math.max(1, rect.width);
      H = Math.max(1, rect.height);
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas!.width = Math.round(W * dpr);
      canvas!.height = Math.round(H * dpr);
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
      branches = buildBranches(W, H);

      const rand = makeLcg(7919);
      particles = Array.from({ length: Math.max(0, Math.min(200, particleAmount)) }, () => ({
        x: rand() * W,
        y: rand() * H,
        vy: 0.06 + rand() * 0.22,
        phase: rand() * Math.PI * 2,
        radius: 0.5 + rand() * 1.4,
        alpha: 0.3 + rand() * 0.5,
      }));
    }

    /* ── render one frame ───────────────────────────────────── */
    function draw(t: number) {
      ctx!.clearRect(0, 0, W, H);

      /* Soft radial glow at base */
      const glow = ctx!.createRadialGradient(W * 0.5, H * 0.9, 0, W * 0.5, H * 0.9, Math.min(W, H) * 0.55);
      glow.addColorStop(0, `hsla(${hue},${saturation}%,${brightness}%,${opacity * 0.09})`);
      glow.addColorStop(1, "transparent");
      ctx!.fillStyle = glow;
      ctx!.fillRect(0, 0, W, H);

      /* Wind: smooth sine that affects tips more than roots */
      const windPhase = t * windSpeed * 0.0008;
      // primary + secondary harmonic for organic feel
      const windValue =
        Math.sin(windPhase) * 0.7 +
        Math.sin(windPhase * 2.3 + 1.1) * 0.3;

      /* Draw branches */
      ctx!.lineCap = "round";
      ctx!.lineJoin = "round";

      for (const b of branches) {
        // Wind bends the canopy while the trunk remains rooted.
        const bendScale = b.tipFraction * (0.35 + b.depth / 12);
        const angleDelta = windValue * windStrength * 0.42 * bendScale;
        const bentAngle = b.angle + angleDelta;
        const ex = b.x + Math.cos(bentAngle) * b.len;
        const ey = b.y + Math.sin(bentAngle) * b.len;
        const sway = windValue * windStrength * b.tipFraction * b.len * 0.16;
        const normalX = -Math.sin(bentAngle);
        const normalY = Math.cos(bentAngle);
        const cx = b.x + (ex - b.x) * 0.5 + normalX * sway;
        const cy = b.y + (ey - b.y) * 0.5 + normalY * sway;

        const fade = Math.max(0.08, 1 - b.depth * 0.085);
        ctx!.beginPath();
        ctx!.moveTo(b.x, b.y);
        ctx!.quadraticCurveTo(cx, cy, ex, ey);
        ctx!.strokeStyle = `hsla(${hue},${saturation}%,${brightness}%,${fade * opacity})`;
        ctx!.lineWidth = b.width;
        ctx!.shadowBlur = b.depth > 6 ? 2 : 9;
        ctx!.shadowColor = `hsla(${hue},${saturation}%,${brightness + 10}%,0.35)`;
        ctx!.stroke();
      }
      ctx!.shadowBlur = 0;

      /* Floating particles */
      for (const p of particles) {
        const drift = Math.sin(t * 0.0003 * windSpeed + p.phase) * 3.5;
        const x = (p.x + drift + W) % W;
        const y = ((p.y - p.vy * (t / 60)) % H + H) % H;
        const pulse = 0.5 + Math.sin(t * 0.001 + p.phase) * 0.25;
        ctx!.beginPath();
        ctx!.arc(x, y, p.radius, 0, Math.PI * 2);
        ctx!.fillStyle = `hsla(${hue},${saturation}%,${Math.min(96, brightness + 20)}%,${p.alpha * pulse * opacity})`;
        ctx!.shadowBlur = 7;
        ctx!.shadowColor = `hsla(${hue},${saturation}%,${brightness}%,0.4)`;
        ctx!.fill();
      }
      ctx!.shadowBlur = 0;
    }

    function loop(ts: number) {
      if (!startTime) startTime = ts;
      draw(ts - startTime);
      if (visible && !document.hidden && !reduced.matches) {
        frameId = requestAnimationFrame(loop);
      }
    }

    function start() {
      cancelAnimationFrame(frameId);
      startTime = 0;
      frameId = requestAnimationFrame(loop);
    }

    /* Intersection observer — pause when off screen */
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      cancelAnimationFrame(frameId);
      if (visible && !document.hidden && !reduced.matches) start();
    });
    io.observe(container);

    const ro = new ResizeObserver(resize);
    ro.observe(container);

    const onVis = () => {
      cancelAnimationFrame(frameId);
      if (!document.hidden && visible && !reduced.matches) start();
    };
    const onMotion = () => {
      cancelAnimationFrame(frameId);
      if (!reduced.matches && visible && !document.hidden) start();
      else draw(0);
    };
    document.addEventListener("visibilitychange", onVis);
    reduced.addEventListener("change", onMotion);

    resize();

    return () => {
      cancelAnimationFrame(frameId);
      io.disconnect();
      ro.disconnect();
      document.removeEventListener("visibilitychange", onVis);
      reduced.removeEventListener("change", onMotion);
    };
  }, [brightness, hue, opacity, particleAmount, saturation, windSpeed, windStrength]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className={`pointer-events-none absolute inset-0 h-full w-full ${className ?? ""}`}
      style={style}
    />
  );
}
