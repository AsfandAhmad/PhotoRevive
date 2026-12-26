import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { ApiError } from "./api";
import type { Work } from "./hooks";

export const New = () => <span className="rounded-full bg-rust px-2 py-0.5 text-[0.7rem] font-semibold text-white">New</span>;

export function Heading({ title, sub, isNew }: { title: string; sub: string; isNew?: boolean }) {
  return (
    <header className="mb-4">
      <h1 className="flex items-center gap-2 text-2xl sm:text-3xl">{title}{isNew && <New />}</h1>
      <p className="mt-1 text-mist">{sub}</p>
    </header>
  );
}

export function Panel({ title, children, className = "", isNew }: { title: ReactNode; children: ReactNode; className?: string; isNew?: boolean }) {
  return (
    <section className={`glass flex flex-col gap-2.5 p-4 ${className}`}>
      <h2 className="flex items-center gap-2 text-base">{title}{isNew && <New />}</h2>
      {children}
    </section>
  );
}

/** Teal window frame. Minimise folds it, maximise fills the screen, close appears only when it does something. */
export function Window({ title, children, onClose, closeLabel = "Remove", className = "" }: {
  title: string; children: ReactNode; onClose?: () => void; closeLabel?: string; className?: string;
}) {
  const [folded, setFolded] = useState(false);
  const [full, setFull] = useState(false);
  useEffect(() => {
    if (!full) return;
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setFull(false);
    addEventListener("keydown", esc);
    return () => removeEventListener("keydown", esc);
  }, [full]);
  const b = "grid size-9 place-items-center rounded-lg text-night hover:bg-black/15 focus-visible:outline-night";
  return (
    <section aria-label={title} className={`glass flex flex-col overflow-hidden ${full ? "fixed inset-2 z-40 bg-panel!" : className}`}>
      <div className="flex items-center justify-between bg-gradient-to-r from-[#4fbcae] to-[#7dbbaa] py-0.5 pr-1 pl-4 text-night">
        <h2 className="truncate text-sm">{title}</h2>
        <div className="flex shrink-0">
          <button className={b} aria-label={folded ? `Show ${title}` : `Fold ${title}`} aria-expanded={!folded} onClick={() => { setFolded(!folded); setFull(false); }}>−</button>
          <button className={b} aria-label={full ? "Leave full screen" : `Enlarge ${title}`} onClick={() => { setFull(!full); setFolded(false); }}>▢</button>
          {onClose && <button className={b} aria-label={`${closeLabel} ${title}`} onClick={() => { setFull(false); onClose(); }}>✕</button>}
        </div>
      </div>
      {!folded && <div className={`flex min-h-0 flex-1 flex-col p-1.5 ${full ? "overflow-auto" : ""}`}>{children}</div>}
    </section>
  );
}

export function Toggle({ label, on, set, isNew, disabled, hint }: {
  label: string; on: boolean; set: (v: boolean) => void; isNew?: boolean; disabled?: boolean; hint?: string;
}) {
  return (
    <label className={`row ${disabled ? "opacity-50" : ""}`}>
      <span><span className="flex items-center gap-2">{label}{isNew && <New />}</span>{hint && <span className="block text-xs text-mist">{hint}</span>}</span>
      <input type="checkbox" role="switch" className="peer sr-only" checked={on} disabled={disabled} onChange={(e) => set(e.target.checked)} />
      <span aria-hidden className={`relative h-6 w-11 shrink-0 rounded-full transition peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-sage ${on ? "bg-sage" : "bg-white/25"}`}>
        <span className={`absolute top-1 size-4 rounded-full transition-all ${on ? "left-6 bg-night" : "left-1 bg-white"}`} />
      </span>
    </label>
  );
}

export function Slider({ label, value, set, min = 0, max = 1, step = 0.05, unit = "" }: {
  label: string; value: number; set: (v: number) => void; min?: number; max?: number; step?: number; unit?: string;
}) {
  const id = useId();
  return (
    <div className="px-1">
      <div className="flex justify-between text-sm"><label htmlFor={id}>{label}</label><span className="text-mist">{step < 1 ? value.toFixed(2) : value}{unit}</span></div>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => set(Number(e.target.value))} />
    </div>
  );
}

export function Pick<T extends string | number>({ label, value, set, options, isNew }: {
  label: string; value: T; set: (v: T) => void; options: [T, string][]; isNew?: boolean;
}) {
  return (
    <label className="row">
      <span className="flex items-center gap-2">{label}{isNew && <New />}</span>
      <select className="max-w-[60%] rounded-lg border border-white/25 bg-panel px-2 py-1.5" value={value}
        onChange={(e) => set(options.find(([v]) => String(v) === e.target.value)![0])}>
        {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
      </select>
    </label>
  );
}

export function Problem({ error, retry, dismiss }: { error: ApiError; retry?: () => void; dismiss?: () => void }) {
  return (
    <div role="alert" className="rounded-2xl border border-[#ff9d7a] bg-[#4a1d10] p-4">
      <p className="font-semibold">{error.message}</p>
      <p className="mt-1 text-sm text-cream/90">{error.advice}</p>
      <div className="mt-3 flex gap-2">
        {retry && <button className="btn" onClick={retry}>Try again</button>}
        {dismiss && <button className="btn" onClick={dismiss}>Close</button>}
      </div>
    </div>
  );
}

/** Always shows numbers that came from the upload or the server, never a timer. */
export function Progress({ work, cancel }: { work: Work; cancel: () => void }) {
  const pct = Math.round(work.percent);
  return (
    <div className="glass p-4">
      <div className="mb-2 flex items-baseline justify-between gap-3">
        <p aria-live="polite" className="font-semibold">{work.label}</p>
        <p className="text-lg font-bold tabular-nums">{pct}%</p>
      </div>
      <div role="progressbar" aria-label={work.label} aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} className="h-3 rounded-full bg-white/15">
        <div className="glow h-full min-w-3 rounded-full bg-gradient-to-r from-ember to-[#ffb27a] transition-[width] duration-300" style={{ width: `${work.percent}%` }} />
      </div>
      <div className="mt-3 flex items-center justify-between gap-3">
        <p className="text-sm text-mist">{work.message}</p>
        <button className="btn" onClick={cancel}>Cancel</button>
      </div>
    </div>
  );
}

export function FileButton({ onFiles, children, className = "btn", multiple, capture, disabled }: {
  onFiles: (f: File[]) => void; children: ReactNode; className?: string; multiple?: boolean; capture?: boolean; disabled?: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <>
      <button type="button" className={className} disabled={disabled} onClick={() => input.current?.click()}>{children}</button>
      <input ref={input} type="file" accept="image/*,.heic,.heif,.tif,.tiff" className="hidden" multiple={multiple} aria-hidden tabIndex={-1}
        {...(capture ? { capture: "environment" as const } : {})}
        onChange={(e) => { const f = [...(e.target.files ?? [])]; e.target.value = ""; if (f.length) onFiles(f); }} />
    </>
  );
}

/** Empty state that also accepts dropped files. */
export function DropZone({ onFiles, title, text, button, multiple, children }: {
  onFiles: (f: File[]) => void; title: string; text: string; button: string; multiple?: boolean; children?: ReactNode;
}) {
  const [over, setOver] = useState(false);
  return (
    <div className={`grid min-h-64 flex-1 place-items-center rounded-xl border-2 border-dashed p-6 text-center ${over ? "border-sage bg-white/15" : "border-white/25"}`}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); const f = [...e.dataTransfer.files]; if (f.length) onFiles(multiple ? f : f.slice(0, 1)); }}>
      <div className="flex flex-col items-center gap-3">
        <p className="text-lg font-semibold">{title}</p>
        <p className="max-w-sm text-sm text-mist">{text}</p>
        <FileButton className="btn-main" multiple={multiple} onFiles={onFiles}>{button}</FileButton>
        {children}
      </div>
    </div>
  );
}

export function Dialog({ title, close, children, wide }: { title: string; close: () => void; children: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const d = ref.current!; if (!d.open) d.showModal(); return () => d.close(); }, []);
  return (
    <dialog ref={ref} onCancel={(e) => { e.preventDefault(); close(); }} aria-label={title}
      className={`m-auto max-h-[96dvh] w-[96vw] overflow-auto rounded-3xl border border-white/25 bg-panel p-4 text-cream backdrop:bg-black/70 ${wide ? "max-w-5xl" : "max-w-lg"}`}>
      <div className="mb-3 flex items-center justify-between gap-3">
        <h2 className="text-lg">{title}</h2>
        <button className="btn" aria-label="Close" onClick={close}>✕</button>
      </div>
      {children}
    </dialog>
  );
}

export const Notes = ({ items }: { items?: string[] }) =>
  items?.length ? <ul className="space-y-1 rounded-xl bg-white/10 p-3 text-sm">{items.map((n) => <li key={n}>{n}</li>)}</ul> : null;
