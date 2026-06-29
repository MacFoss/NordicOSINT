import { useEffect, useRef, useState } from "react";

const MESSAGES = [
  "Kartlegger sosiale medier",
  "Leter frem hvor brukernavn er benyttet",
  "Leter etter telefonnummer",
  "Sjekker e-post mot kjente tjenester",
  "Kjører Maigret på nettsteder",
  "Søker i Brønnøysundregistrene",
  "Henter data fra Proff.no",
  "Søker i Lovdata",
  "Analyserer bilder og metadata",
  "Sjekker datalekkasjer",
  "Søker nordiske kataloger",
  "Kartlegger markedsplasser",
  "Validerer LinkedIn-profiler",
  "Laster SOCINT-verktøy",
  "Genererer manuelle søkelenker",
  "Søker på tvers av plattformer",
  "Korrelerer funn på tvers av moduler",
  "Sjekker offentlige registre",
];

const POSITIONS = [
  { top: "11%", left: "7%", align: "left" as const },
  { top: "16%", left: "68%", align: "right" as const },
  { top: "34%", left: "5%", align: "left" as const },
  { top: "40%", left: "72%", align: "right" as const },
  { top: "58%", left: "10%", align: "left" as const },
  { top: "62%", left: "66%", align: "right" as const },
  { top: "78%", left: "8%", align: "left" as const },
  { top: "74%", left: "70%", align: "right" as const },
];

interface StatusBox {
  id: string;
  text: string;
  top: string;
  left: string;
  align: "left" | "right";
  phase: "enter" | "visible" | "exit";
}

interface ProgressStatusBoxesProps {
  active: boolean;
  fading: boolean;
}

export function ProgressStatusBoxes({ active, fading }: ProgressStatusBoxesProps) {
  const [boxes, setBoxes] = useState<StatusBox[]>([]);
  const msgIndex = useRef(0);
  const posIndex = useRef(0);
  const timersRef = useRef<number[]>([]);

  useEffect(() => {
    if (!active || fading) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion) {
      setBoxes([
        {
          id: "static",
          text: "Kjører undersøkelse…",
          top: "50%",
          left: "50%",
          align: "left",
          phase: "visible",
        },
      ]);
      return;
    }

    function nextMessage() {
      const text = MESSAGES[msgIndex.current % MESSAGES.length];
      msgIndex.current += 1;
      return text;
    }

    function nextPosition() {
      const pos = POSITIONS[posIndex.current % POSITIONS.length];
      posIndex.current += 1;
      return pos;
    }

    function spawnBox() {
      const pos = nextPosition();
      const id = `box-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      const text = nextMessage();
      const lifetime = 2800 + Math.random() * 1800;

      setBoxes((prev) => {
        const next = [
          ...prev.filter((b) => b.phase !== "exit"),
          { id, text, top: pos.top, left: pos.left, align: pos.align, phase: "enter" as const },
        ];
        return next.slice(-5);
      });

      const t1 = window.setTimeout(() => {
        setBoxes((prev) =>
          prev.map((b) => (b.id === id ? { ...b, phase: "visible" } : b))
        );
      }, 50);

      const t2 = window.setTimeout(() => {
        setBoxes((prev) =>
          prev.map((b) => (b.id === id ? { ...b, phase: "exit" } : b))
        );
      }, lifetime - 400);

      const t3 = window.setTimeout(() => {
        setBoxes((prev) => prev.filter((b) => b.id !== id));
      }, lifetime);

      timersRef.current.push(t1, t2, t3);
    }

    spawnBox();
    const interval = window.setInterval(spawnBox, 1400 + Math.random() * 900);

    return () => {
      window.clearInterval(interval);
      timersRef.current.forEach((t) => window.clearTimeout(t));
      timersRef.current = [];
    };
  }, [active, fading]);

  useEffect(() => {
    if (!active && !fading) {
      setBoxes([]);
    }
  }, [active, fading]);

  if (boxes.length === 0) return null;

  return (
    <div className="progress-boxes" aria-live="polite" aria-atomic="false">
      {boxes.map((box) => (
        <div
          key={box.id}
          className={`progress-box progress-box--${box.phase} progress-box--${box.align}`}
          style={{ top: box.top, left: box.left }}
        >
          <span className="progress-box__pulse" />
          <span className="progress-box__text">{box.text}</span>
        </div>
      ))}
    </div>
  );
}
