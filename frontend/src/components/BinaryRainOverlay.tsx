import { useEffect, useRef, useState } from "react";
import "./BinaryRainOverlay.css";
import { ProgressStatusBoxes } from "./ProgressStatusBoxes";

interface BinaryRainOverlayProps {
  active: boolean;
}

interface Drop {
  y: number;
  speed: number;
  char: string;
  brightness: number;
}

interface Column {
  stack: number;
  drops: Drop[];
  nextSpawn: number;
}

const FADE_MS = 1600;
const COL_WIDTH = 14;
const ROW_HEIGHT = 18;

function randomBit() {
  return Math.random() < 0.5 ? "0" : "1";
}

function bitAt(col: number, row: number) {
  return (col * 31 + row * 17) % 2 === 0 ? "0" : "1";
}

type OverlayPhase = "hidden" | "running" | "fading";

export function BinaryRainOverlay({ active }: BinaryRainOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [phase, setPhase] = useState<OverlayPhase>("hidden");
  const startRef = useRef(0);
  const columnsRef = useRef<Column[]>([]);
  const rafRef = useRef(0);

  useEffect(() => {
    if (active) {
      startRef.current = performance.now();
      columnsRef.current = [];
      setPhase("running");
      return;
    }
    setPhase((prev) => (prev === "running" ? "fading" : prev));
  }, [active]);

  useEffect(() => {
    if (phase !== "fading") return;
    const timer = window.setTimeout(() => setPhase("hidden"), FADE_MS);
    return () => window.clearTimeout(timer);
  }, [phase]);

  useEffect(() => {
    if (phase === "hidden") return;

    const canvas = canvasRef.current;
    if (!canvas) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = 0;
    let height = 0;

    function resize() {
      width = window.innerWidth;
      height = window.innerHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas!.width = width * dpr;
      canvas!.height = height * dpr;
      canvas!.style.width = `${width}px`;
      canvas!.style.height = `${height}px`;
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);

      const colCount = Math.ceil(width / COL_WIDTH);
      const prev = columnsRef.current;
      columnsRef.current = Array.from({ length: colCount }, (_, i) => {
        const existing = prev[i];
        if (existing) return existing;
        return {
          stack: 0,
          drops: [],
          nextSpawn: Math.random() * 400,
        };
      });
    }

    resize();
    window.addEventListener("resize", resize);

    function spawnDrop(col: Column) {
      col.drops.push({
        y: -ROW_HEIGHT * (1 + Math.random() * 3),
        speed: 2.5 + Math.random() * 4.5,
        char: randomBit(),
        brightness: 0.45 + Math.random() * 0.55,
      });
    }

    function drawFrame(now: number) {
      if (!ctx) return;

      const elapsed = now - startRef.current;
      const targetFill = Math.min(height, (elapsed / 4200) * height * 1.05);
      const cols = columnsRef.current;
      const colCount = cols.length;

      ctx.clearRect(0, 0, width, height);

      const bgAlpha = Math.min(0.92, 0.25 + (elapsed / 5000) * 0.67);
      ctx.fillStyle = `rgba(4, 8, 16, ${bgAlpha})`;
      ctx.fillRect(0, 0, width, height);

      for (let i = 0; i < colCount; i++) {
        const col = cols[i];
        const colX = i * COL_WIDTH;
        const colTarget = targetFill * (0.82 + (i % 7) * 0.03);
        col.stack = Math.min(height, Math.max(col.stack, colTarget * (0.92 + (i % 5) * 0.02)));

        if (col.stack > 0) {
          const rows = Math.ceil(col.stack / ROW_HEIGHT);
          ctx.font = "13px ui-monospace, SFMono-Regular, Menlo, monospace";
          for (let r = 0; r < rows; r++) {
            const y = height - (r + 1) * ROW_HEIGHT;
            const alpha = 0.12 + (r / rows) * 0.35;
            ctx.fillStyle = `rgba(79, 140, 255, ${alpha})`;
            ctx.fillText(bitAt(i, r), colX + 1, y + ROW_HEIGHT - 4);
          }
          ctx.fillStyle = `rgba(79, 140, 255, 0.06)`;
          ctx.fillRect(colX, height - col.stack, COL_WIDTH - 1, col.stack);
        }

        if (reducedMotion) continue;

        col.nextSpawn -= 16;
        if (col.nextSpawn <= 0 && col.stack < height - ROW_HEIGHT) {
          spawnDrop(col);
          col.nextSpawn = 80 + Math.random() * 220;
        }

        for (let d = col.drops.length - 1; d >= 0; d--) {
          const drop = col.drops[d];
          drop.y += drop.speed;
          if (Math.random() < 0.08) drop.char = randomBit();

          const floor = height - col.stack;
          if (drop.y >= floor) {
            col.stack = Math.min(height, col.stack + drop.speed * 0.35);
            col.drops.splice(d, 1);
            continue;
          }

          const trailAlpha = drop.brightness * (1 - drop.y / height);
          ctx.font = "bold 14px ui-monospace, SFMono-Regular, Menlo, monospace";
          ctx.fillStyle = `rgba(124, 220, 255, ${trailAlpha})`;
          ctx.fillText(drop.char, colX + 1, drop.y);
          ctx.fillStyle = `rgba(79, 140, 255, ${trailAlpha * 0.35})`;
          ctx.fillText(bitAt(i, Math.floor(drop.y / ROW_HEIGHT)), colX + 1, drop.y - ROW_HEIGHT);
        }
      }

      ctx.font = "600 15px DM Sans, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillStyle = "rgba(238, 243, 251, 0.75)";
      ctx.fillText("Kjører undersøkelse…", width / 2, height / 2);
      ctx.textAlign = "start";

      rafRef.current = requestAnimationFrame(drawFrame);
    }

    rafRef.current = requestAnimationFrame(drawFrame);

    return () => {
      window.removeEventListener("resize", resize);
      cancelAnimationFrame(rafRef.current);
    };
  }, [phase]);

  if (phase === "hidden") return null;

  return (
    <div
      className={`binary-overlay${phase === "fading" ? " binary-overlay--fading" : ""}`}
      aria-hidden="true"
      aria-busy={phase === "running"}
    >
      <canvas ref={canvasRef} className="binary-overlay__canvas" />
      <div className="binary-overlay__vignette" />
      <ProgressStatusBoxes active={phase === "running"} fading={phase === "fading"} />
    </div>
  );
}
