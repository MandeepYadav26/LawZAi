import { useEffect, useId, useRef } from "react";

export function SnowCap({ variant = 0 }) {
  const gradId = useId();
  const mirror = variant % 2 === 1;

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute -top-[4px] left-3.5 right-3.5 z-10 h-3.5 select-none"
    >
      <svg
        viewBox="0 0 400 16"
        preserveAspectRatio="none"
        className={`h-full w-full drop-shadow-[0_2px_6px_rgba(210,232,255,0.28)] ${
          mirror ? "-scale-x-100" : ""
        }`}
      >
        <defs>
          <linearGradient id={gradId} x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#ffffff" stopOpacity="0.95" />
            <stop offset="55%" stopColor="#e2eeff" stopOpacity="0.82" />
            <stop offset="100%" stopColor="#b8d4ff" stopOpacity="0.45" />
          </linearGradient>
        </defs>
        <path
          fill={`url(#${gradId})`}
          d="M0 5 C35 1, 65 0, 105 3 C145 5, 185 0, 225 2 C265 4, 305 0, 345 3 C370 4, 388 3, 400 5 C386 9, 366 7, 348 10 C324 13, 306 7, 282 9 C254 11, 242 15, 216 10 C188 5, 166 13, 140 9 C110 5, 88 12, 58 9 C34 6, 16 10, 0 7 Z"
        />
      </svg>
    </div>
  );
}

export default function SnowOverlay({ enabled = true }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!enabled) return undefined;
    const canvas = canvasRef.current;
    if (!canvas) return undefined;

    const ctx = canvas.getContext("2d");
    if (!ctx) return undefined;

    let animationId = 0;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    const flakeCount = Math.min(70, Math.max(36, Math.floor(width / 22)));
    const flakes = Array.from({ length: flakeCount }, (_, idx) => ({
      x: Math.random() * width,
      y: Math.random() * height,
      r: 0.9 + Math.random() * 1.9,
      speedY: 0.35 + Math.random() * 0.85,
      drift: (Math.random() - 0.5) * 0.35,
      phase: Math.random() * Math.PI * 2,
      opacity: 0.22 + Math.random() * 0.45,
      tint: idx % 7 === 0 ? "243, 218, 145" : "226, 236, 255",
    }));

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };
    window.addEventListener("resize", handleResize);

    const render = () => {
      ctx.clearRect(0, 0, width, height);
      for (const flake of flakes) {
        flake.phase += 0.012;
        flake.y += flake.speedY;
        flake.x += flake.drift + Math.sin(flake.phase) * 0.25;

        if (flake.y > height + 4) {
          flake.y = -4;
          flake.x = Math.random() * width;
        }
        if (flake.x > width + 4) flake.x = -4;
        if (flake.x < -4) flake.x = width + 4;

        ctx.beginPath();
        ctx.arc(flake.x, flake.y, flake.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${flake.tint}, ${flake.opacity})`;
        ctx.fill();
      }
      animationId = window.requestAnimationFrame(render);
    };

    render();

    return () => {
      window.cancelAnimationFrame(animationId);
      window.removeEventListener("resize", handleResize);
    };
  }, [enabled]);

  if (!enabled) return null;

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-20 h-full w-full"
    />
  );
}
