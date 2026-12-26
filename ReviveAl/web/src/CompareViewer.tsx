import { useEffect, useRef, useState } from "react";

const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

/** Before/after slider with zoom. Drag compares; when zoomed, drag pans and the handle still compares. */
export default function CompareViewer({ before, after, ratio }: { before: string; after: string; ratio: number }) {
  const stage = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState(50);
  const [view, setView] = useState({ z: 1, x: 0, y: 0 });
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const mode = useRef<"split" | "pan">("split");

  const zoomAt = (factor: number, cx?: number, cy?: number) => setView((v) => {
    const r = stage.current!.getBoundingClientRect();
    const px = cx ?? r.width / 2, py = cy ?? r.height / 2;
    const z = clamp(v.z * factor, 1, 8), k = z / v.z;
    return { z, x: clamp(px - (px - v.x) * k, r.width * (1 - z), 0), y: clamp(py - (py - v.y) * k, r.height * (1 - z), 0) };
  });
  const pan = (dx: number, dy: number) => setView((v) => {
    const r = stage.current!.getBoundingClientRect();
    return { ...v, x: clamp(v.x + dx, r.width * (1 - v.z), 0), y: clamp(v.y + dy, r.height * (1 - v.z), 0) };
  });
  useEffect(() => {                      // React's wheel listener is passive, so preventDefault needs a native one
    const el = stage.current!;
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      const r = el.getBoundingClientRect();
      zoomAt(Math.exp(-e.deltaY * 0.01), e.clientX - r.left, e.clientY - r.top);
    };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => el.removeEventListener("wheel", wheel);
  }, []);

  const split = (clientX: number) => {
    const r = stage.current!.getBoundingClientRect();
    setPos(clamp((100 * (clientX - r.left)) / r.width, 0, 100));
  };
  const down = (e: React.PointerEvent) => {
    stage.current!.setPointerCapture(e.pointerId);
    pointers.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    mode.current = view.z > 1 && !(e.target as HTMLElement).closest("[data-handle]") ? "pan" : "split";
    if (mode.current === "split" && pointers.current.size === 1) split(e.clientX);
  };
  const move = (e: React.PointerEvent) => {
    const old = pointers.current.get(e.pointerId);
    if (!old) return;
    const now = { x: e.clientX, y: e.clientY };
    if (pointers.current.size === 2) {
      const other = [...pointers.current].find(([id]) => id !== e.pointerId)![1];
      const dist = (a: typeof now) => Math.hypot(a.x - other.x, a.y - other.y);
      const r = stage.current!.getBoundingClientRect();
      zoomAt(dist(now) / Math.max(dist(old), 1), (now.x + other.x) / 2 - r.left, (now.y + other.y) / 2 - r.top);
    } else if (mode.current === "pan") pan(now.x - old.x, now.y - old.y);
    else split(now.x);
    pointers.current.set(e.pointerId, now);
  };
  const up = (e: React.PointerEvent) => pointers.current.delete(e.pointerId);
  const key = (e: React.KeyboardEvent) => {
    const step: Record<string, () => void> = {
      "+": () => zoomAt(1.4), "=": () => zoomAt(1.4), "-": () => zoomAt(1 / 1.4), "0": () => setView({ z: 1, x: 0, y: 0 }),
      ArrowLeft: () => (view.z > 1 ? pan(40, 0) : setPos((p) => clamp(p - 2, 0, 100))),
      ArrowRight: () => (view.z > 1 ? pan(-40, 0) : setPos((p) => clamp(p + 2, 0, 100))),
      ArrowUp: () => pan(0, 40), ArrowDown: () => pan(0, -40),
    };
    if (step[e.key]) { e.preventDefault(); step[e.key](); }
  };

  const style = { transform: `translate(${view.x}px, ${view.y}px) scale(${view.z})`, transformOrigin: "0 0" };
  const img = "pointer-events-none absolute inset-0 size-full select-none";
  const tag = "pointer-events-none absolute top-2 rounded-md bg-black/70 px-2 py-0.5 text-xs font-semibold";
  return (
    <div className="flex flex-col gap-2">
      <div ref={stage} tabIndex={0} role="group" aria-label="Before and after. Plus and minus zoom, arrow keys move, zero resets."
        className="relative mx-auto w-full touch-none overflow-hidden rounded-lg bg-black/40"
        style={{ aspectRatio: ratio, maxWidth: `calc(72dvh * ${ratio})`, cursor: view.z > 1 ? "grab" : "ew-resize" }}
        onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={key}>
        <img src={after} alt="After restoration" className={img} style={style} draggable={false} />
        <div className="absolute inset-0" style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}>
          <img src={before} alt="Before restoration" className={img} style={style} draggable={false} />
        </div>
        <div data-handle className="absolute inset-y-0 w-11 -translate-x-1/2 cursor-ew-resize" style={{ left: `${pos}%` }}>
          <div className="absolute inset-y-0 left-1/2 w-0.5 -translate-x-1/2 bg-white shadow-[0_0_6px_#000]" />
          <div aria-hidden className="absolute top-1/2 left-1/2 grid size-10 -translate-1/2 place-items-center rounded-full bg-white font-bold text-night shadow-lg">↔</div>
        </div>
        <span className={`${tag} left-2`}>Before</span><span className={`${tag} right-2`}>After</span>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" aria-label="Zoom out" onClick={() => zoomAt(1 / 1.4)}>−</button>
        <span aria-live="polite" className="w-12 text-center tabular-nums">{Math.round(view.z * 100)}%</span>
        <button className="btn" aria-label="Zoom in" onClick={() => zoomAt(1.4)}>+</button>
        <button className="btn" onClick={() => setView({ z: 1, x: 0, y: 0 })}>Reset</button>
        <label className="flex min-w-40 flex-1 items-center gap-2 text-sm text-mist">Compare
          <input type="range" min={0} max={100} value={pos} onChange={(e) => setPos(Number(e.target.value))} /></label>
      </div>
    </div>
  );
}
