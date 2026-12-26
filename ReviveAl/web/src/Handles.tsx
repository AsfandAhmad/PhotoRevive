import { useRef } from "react";

const NAMES = ["Top left", "Top right", "Bottom right", "Bottom left"];
const clamp = (v: number) => Math.min(1, Math.max(0, v));

/** A picture with four draggable corners; points are shares of its width and height, clockwise from the top left. */
export function Handles({ src, points, move }: { src: string; points: number[][]; move: (i: number, x: number, y: number) => void }) {
  const box = useRef<HTMLDivElement>(null);
  const path = points.map(([x, y]) => `${x * 100},${y * 100}`).join(" ");
  const drag = (i: number) => (e: React.PointerEvent) => {
    if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
    const r = box.current!.getBoundingClientRect();
    move(i, clamp((e.clientX - r.left) / r.width), clamp((e.clientY - r.top) / r.height));
  };
  const key = (i: number) => (e: React.KeyboardEvent) => {
    const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (!d) return;
    e.preventDefault();
    move(i, clamp(points[i][0] + d[0] * 0.01), clamp(points[i][1] + d[1] * 0.01));
  };
  return (
    <div ref={box} className="relative inline-block select-none">
      <img src={src} alt="Your picture" className="block max-h-[56dvh] max-w-full" draggable={false} />
      <svg aria-hidden viewBox="0 0 100 100" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 size-full">
        <path fillRule="evenodd" fill="#000a" d={`M0,0H100V100H0Z M${path.replaceAll(" ", " L")}Z`} />
        <polygon points={path} fill="none" stroke="#ff6a2c" strokeWidth="3" strokeDasharray="7 5" vectorEffect="non-scaling-stroke" />
      </svg>
      {points.map(([x, y], i) => (
        <button key={i} type="button" aria-label={`${NAMES[i]} corner`} onKeyDown={key(i)} onPointerMove={drag(i)}
          onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
          className="absolute grid size-11 -translate-1/2 touch-none place-items-center" style={{ left: `${x * 100}%`, top: `${y * 100}%` }}>
          <span className="size-5 rounded-full border-2 border-white bg-ember shadow" />
        </button>
      ))}
    </div>
  );
}
