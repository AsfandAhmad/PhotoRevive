import { useEffect, useState } from "react";
import { NO_TRANSFORM, type Transform } from "./api";
import { Handles } from "./Handles";
import { Dialog } from "./ui";

/** The preview turned, flipped and (optionally) cropped in the browser, in the same order as the server does it. */
export function useTransformed(src: string | null, t: Transform, crop = true): string | null {
  const [url, setUrl] = useState<string | null>(null);
  const plain = JSON.stringify(crop ? t : { ...t, keep_x: [0, 100], keep_y: [0, 100] }) === JSON.stringify(NO_TRANSFORM);
  useEffect(() => {
    if (!src || plain) return;
    let live = true, made = "";
    const img = new Image();
    img.onload = () => {
      const odd = t.quarter_turns % 2 === 1;
      const w = odd ? img.height : img.width, h = odd ? img.width : img.height;
      const [x0, x1] = crop ? t.keep_x : [0, 100], [y0, y1] = crop ? t.keep_y : [0, 100];
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round((w * (x1 - x0)) / 100));
      c.height = Math.max(1, Math.round((h * (y1 - y0)) / 100));
      const g = c.getContext("2d")!;
      g.translate(-(w * x0) / 100, -(h * y0) / 100);
      g.translate(w / 2, h / 2);
      g.scale(t.flip_h ? -1 : 1, t.flip_v ? -1 : 1);
      g.rotate((t.quarter_turns * Math.PI) / 2);
      g.drawImage(img, -img.width / 2, -img.height / 2);
      c.toBlob((b) => { if (live && b) setUrl((made = URL.createObjectURL(b))); }, "image/jpeg", 0.92);
    };
    img.src = src;
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
  }, [src, plain, crop, JSON.stringify(t)]);
  return plain ? src : url;
}

export default function CropEditor({ src, value, apply, close }: { src: string; value: Transform; apply: (t: Transform) => void; close: () => void }) {
  const [t, setT] = useState(value);
  const shown = useTransformed(src, t, false);
  const [[x0, x1], [y0, y1]] = [t.keep_x, t.keep_y];
  const turn = (by: number) => setT({ ...t, quarter_turns: (t.quarter_turns + by + 4) % 4, keep_x: [0, 100], keep_y: [0, 100] });
  const move = (i: number, x: number, y: number) => {
    const px = Math.round(x * 100), py = Math.round(y * 100), min = 10;
    setT({
      ...t,
      keep_x: i === 0 || i === 3 ? [Math.min(px, x1 - min), x1] : [x0, Math.max(px, x0 + min)],
      keep_y: i < 2 ? [Math.min(py, y1 - min), y1] : [y0, Math.max(py, y0 + min)],
    });
  };
  return (
    <Dialog wide title="Crop and rotate" close={close}>
      <div className="mb-3 flex flex-wrap gap-2">
        <button className="btn" onClick={() => turn(-1)}>↺ Left</button>
        <button className="btn" onClick={() => turn(1)}>↻ Right</button>
        <button className="btn" aria-pressed={t.flip_h} onClick={() => setT({ ...t, flip_h: !t.flip_h, keep_x: [100 - x1, 100 - x0] })}>Flip sideways</button>
        <button className="btn" aria-pressed={t.flip_v} onClick={() => setT({ ...t, flip_v: !t.flip_v, keep_y: [100 - y1, 100 - y0] })}>Flip upside down</button>
        <button className="btn" onClick={() => setT(NO_TRANSFORM)}>Reset</button>
      </div>
      <div className="grid place-items-center rounded-xl bg-black/40 p-5">
        {shown && (
          <Handles src={shown} points={[[x0, y0], [x1, y0], [x1, y1], [x0, y1]].map(([x, y]) => [x / 100, y / 100])} move={move} />
        )}
      </div>
      <p className="mt-2 text-sm text-mist">Drag the corners, or select one and use the arrow keys.</p>
      <div className="mt-3 flex justify-end gap-2">
        <button className="btn" onClick={close}>Cancel</button>
        <button className="btn-main" onClick={() => apply(t)}>Apply</button>
      </div>
    </Dialog>
  );
}
