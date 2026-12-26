import { useEffect, useRef, useState } from "react";
import { ApiError, asError, call } from "./api";
import { Dialog, Problem } from "./ui";

type Mask = { width: number; height: number; image: string; mask: string; detector: string };
const load = (src: string) => new Promise<HTMLImageElement>((ok, no) => {
  const i = new Image();
  i.onload = () => ok(i);
  i.onerror = () => no(new ApiError("The damage mask could not be shown."));
  i.src = src;
});
const UNDO = 12;

/** Paint (or erase) the damaged areas. The mask is kept as a red layer whose alpha means "damage". */
export default function MaskEditor({ request, current, apply, close }: {
  request: unknown; current: string | null; apply: (png: string | null) => void; close: () => void;
}) {
  const [info, setInfo] = useState<Mask | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [tool, setTool] = useState<"add" | "erase">("add");
  const [size, setSize] = useState(18);
  const [zoom, setZoom] = useState(1);
  const [steps, setSteps] = useState(0);
  const canvas = useRef<HTMLCanvasElement>(null);
  const history = useRef<ImageData[]>([]);
  const last = useRef<{ x: number; y: number } | null>(null);
  const ctx = () => canvas.current!.getContext("2d", { willReadFrequently: true })!;

  const draw = async (src: string) => {
    const img = await load(src);
    const c = ctx();
    c.globalCompositeOperation = "copy";
    c.drawImage(img, 0, 0);
    c.globalCompositeOperation = "source-over";
    const d = c.getImageData(0, 0, c.canvas.width, c.canvas.height);
    for (let i = 0; i < d.data.length; i += 4) {
      const on = d.data[i] > 127;
      d.data.set([255, 50, 50, on ? 255 : 0], i);
    }
    c.putImageData(d, 0, 0);
  };
  useEffect(() => {
    let live = true;
    setError(null);
    call<Mask>("/mask", request).then((m) => { if (live) setInfo(m); }).catch((e) => { if (live) setError(asError(e)); });
    return () => { live = false; };
  }, [attempt]);
  useEffect(() => { if (info) draw(current ?? info.mask).catch((e) => setError(asError(e))); }, [info]);

  const remember = () => {
    const c = ctx();
    history.current = [...history.current, c.getImageData(0, 0, c.canvas.width, c.canvas.height)].slice(-UNDO);
    setSteps(history.current.length);
  };
  const undo = () => {
    const d = history.current.pop();
    if (d) ctx().putImageData(d, 0, 0);
    setSteps(history.current.length);
  };
  const at = (e: React.PointerEvent) => {
    const r = canvas.current!.getBoundingClientRect();
    return { x: ((e.clientX - r.left) * info!.width) / r.width, y: ((e.clientY - r.top) * info!.height) / r.height };
  };
  const stroke = (to: { x: number; y: number }) => {
    const c = ctx(), from = last.current ?? to;
    c.globalCompositeOperation = tool === "add" ? "source-over" : "destination-out";
    c.strokeStyle = "rgb(255,50,50)";
    c.lineWidth = size;
    c.lineCap = "round";
    c.beginPath();
    c.moveTo(from.x, from.y);
    c.lineTo(to.x + 0.01, to.y);
    c.stroke();
    c.globalCompositeOperation = "source-over";
    last.current = to;
  };
  const save = () => {
    const c = ctx(), { width, height } = c.canvas;
    const d = c.getImageData(0, 0, width, height);
    for (let i = 0; i < d.data.length; i += 4) {
      const v = d.data[i + 3] > 127 ? 255 : 0;
      d.data.set([v, v, v, 255], i);
    }
    const out = document.createElement("canvas");
    out.width = width;
    out.height = height;
    out.getContext("2d")!.putImageData(d, 0, 0);
    apply(out.toDataURL("image/png"));
  };
  const key = (e: React.KeyboardEvent) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "z") { e.preventDefault(); undo(); }
    else if (e.key === "b") setTool("add");
    else if (e.key === "e") setTool("erase");
    else if (e.key === "[") setSize((s) => Math.max(2, s - 4));
    else if (e.key === "]") setSize((s) => Math.min(100, s + 4));
  };
  const toolClass = (on: boolean) => `btn ${on ? "bg-sage! text-night" : ""}`;
  return (
    <Dialog wide title="Edit damage mask" close={close}>
      <div onKeyDown={key} className="flex flex-col gap-3">
        <p className="text-sm text-mist">Red areas will be repaired. Paint over missed scratches, or erase red from things that are not damage.</p>
        {error && <Problem error={error} retry={() => setAttempt((a) => a + 1)} />}
        {!info && !error && <p role="status" className="p-10 text-center">Finding scratches…</p>}
        {info && (
          <>
            <div role="toolbar" aria-label="Mask tools" className="flex flex-wrap items-center gap-2">
              <button className={toolClass(tool === "add")} aria-pressed={tool === "add"} onClick={() => setTool("add")}>Paint</button>
              <button className={toolClass(tool === "erase")} aria-pressed={tool === "erase"} onClick={() => setTool("erase")}>Erase</button>
              <label className="flex items-center gap-2 text-sm">Brush <input className="w-28!" type="range" min={2} max={100} value={size} onChange={(e) => setSize(Number(e.target.value))} /></label>
              <button className="btn" onClick={() => setZoom(zoom === 3 ? 1 : zoom + 1)}>Zoom {zoom}x</button>
              <button className="btn" disabled={!steps} onClick={undo}>Undo</button>
              <button className="btn" onClick={() => { remember(); draw(info.mask); }}>Reset</button>
              <button className="btn" onClick={() => { remember(); ctx().clearRect(0, 0, info.width, info.height); }}>Clear</button>
            </div>
            <div className="max-h-[58dvh] overflow-auto rounded-xl bg-black/40">
              <div className="relative mx-auto" style={{ width: `${zoom * 100}%`, maxWidth: zoom === 1 ? `calc(56dvh * ${info.width / info.height})` : undefined, aspectRatio: info.width / info.height }}>
                <img src={info.image} alt="Your photo" className="absolute inset-0 size-full" />
                <canvas ref={canvas} width={info.width} height={info.height} aria-label="Damage mask. Paint with a mouse, pen or finger."
                  className="absolute inset-0 size-full cursor-crosshair touch-none opacity-60"
                  onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); remember(); last.current = null; stroke(at(e)); }}
                  onPointerMove={(e) => { if (last.current && e.buttons) stroke(at(e)); }}
                  onPointerUp={() => { last.current = null; }} onPointerCancel={() => { last.current = null; }} />
              </div>
            </div>
            <div className="flex flex-wrap justify-end gap-2">
              {current && <button className="btn" onClick={() => apply(null)}>Use the automatic mask</button>}
              <button className="btn-main" onClick={save}>Use this mask</button>
            </div>
          </>
        )}
      </div>
    </Dialog>
  );
}
