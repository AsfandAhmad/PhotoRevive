import { useEffect, useRef, useState } from "react";
import { asError, DEFAULT_OPTIONS, download, forget, imageUrl, shortName, upload, type Config, type Extras } from "../api";
import { useJob } from "../hooks";
import { DropZone, FileButton, Heading, Panel, Pick, Problem, Progress, Toggle } from "../ui";

type Item = { key: number; file: File; id?: string; percent: number; error?: string };

export default function Batch({ config }: { config: Config }) {
  const max = config.limits.batch;
  const { work, start, cancel, reset, retry } = useJob();
  const [items, setItems] = useState<Item[]>([]);
  const [sent, setSent] = useState<number[]>([]);          // keys in the order the job received them
  const [skipped, setSkipped] = useState(0);
  const [auto, setAuto] = useState(true);
  const [engine, setEngine] = useState(config.engines[0].id);
  const [extras, setExtras] = useState<Extras>({ colorize: false, faces: false, upscale: 1 });
  const [format, setFormat] = useState<"JPEG" | "PNG">("JPEG");
  const next = useRef(0);
  const uploading = useRef(false);
  const tried = useRef(new Set<number>());
  const gone = useRef(new Set<number>());
  const patch = (key: number, p: Partial<Item>) => setItems((all) => all.map((i) => (i.key === key ? { ...i, ...p } : i)));

  useEffect(() => {                      // one upload at a time, in order
    const item = items.find((i) => !i.id && !i.error && !tried.current.has(i.key));
    if (!item || uploading.current) return;
    uploading.current = true;
    tried.current.add(item.key);          // an effect can run once more with old items; never send a file twice
    upload(item.file, item.file.name, (percent) => patch(item.key, { percent }))
      .then((p) => { uploading.current = false; if (gone.current.has(item.key)) forget("uploads", p.id); patch(item.key, { id: p.id }); })
      .catch((e) => { uploading.current = false; patch(item.key, { error: asError(e).message }); });
  }, [items]);

  const add = (files: File[]) => {
    const room = max - items.length;
    setSkipped(Math.max(0, files.length - room));
    if (work.phase === "done") reset();
    setSent([]);
    setItems([...items, ...files.slice(0, room).map((file) => ({ key: next.current++, file, percent: 0 }))]);
  };
  const remove = (i: Item) => { gone.current.add(i.key); forget("uploads", i.id); setItems(items.filter((x) => x.key !== i.key)); };
  const clear = () => { items.forEach((i) => { gone.current.add(i.key); forget("uploads", i.id); }); reset(); setItems([]); setSent([]); setSkipped(0); };
  const ready = items.filter((i) => i.id);
  const waiting = items.some((i) => !i.id && !i.error);
  const running = work.phase === "running";
  const rows = work.result?.rows ?? work.event?.rows ?? [];

  const status = (i: Item): [string, string?] => {
    if (i.error) return ["Not added", i.error];
    if (!i.id) return [i.percent ? `Uploading ${Math.round(i.percent)}%` : "Waiting to upload"];
    const at = sent.indexOf(i.key);
    if (at < 0 || !(running || work.phase === "done")) return ["Ready"];
    const row = rows.find((r) => r.index === at);
    if (row) return [row.status === "done" ? "Done" : "Failed", row.detail];
    return [work.event?.item === at ? work.label : "Waiting"];
  };
  const go = () => {
    setSent(ready.map((i) => i.key));
    start("batch", { upload_ids: ready.map((i) => i.id), auto, options: { ...DEFAULT_OPTIONS, engine }, extras, format });
  };
  return (
    <>
      <Heading title="Batch restore" sub={`Up to ${max} photos at once, downloaded as a ZIP.`} />
      <div className="grid items-start gap-4 lg:grid-cols-[1fr_20rem]">
        <div className="flex flex-col gap-4">
          {running && <Progress work={{ ...work, message: work.event?.item === undefined ? work.message : `Photo ${work.event.item + 1} of ${sent.length}. ${work.message}` }} cancel={cancel} />}
          {work.phase === "error" && <Problem error={work.error!} retry={retry} dismiss={reset} />}
          <Panel title={`Queue${items.length ? ` (${items.length})` : ""}`} className="min-h-80">
            {!items.length && <DropZone multiple title="Your queue is empty" text="Add a whole album page at once. Each photo gets its own settings when auto restore is on." button="Add photos" onFiles={add} />}
            {skipped > 0 && <p role="status" className="text-sm text-[#ffc9a8]">{skipped} not added: the limit is {max} photos.</p>}
            <ul className="flex flex-col gap-2">
              {items.map((i) => {
                const [text, detail] = status(i);
                return (
                  <li key={i.key} className="row">
                    <span className="min-w-0"><span className="block truncate">{i.file.name}</span>{detail && <span className="block text-xs text-[#ffc9a8]">{detail}</span>}</span>
                    <span className="flex shrink-0 items-center gap-1"><span className="text-sm">{text}</span>
                      {!running && <button className="grid size-9 place-items-center rounded-full hover:bg-white/20" aria-label={`Remove ${i.file.name}`} onClick={() => remove(i)}>✕</button>}</span>
                  </li>
                );
              })}
            </ul>
          </Panel>
        </div>
        <Panel title="Batch settings">
          <Toggle label="Auto restore" isNew on={auto} set={setAuto} />
          {!auto && <Pick label="Engine" value={engine} set={setEngine} options={config.engines.map((e) => [e.id, shortName(e.id)])} />}
          {config.features.upscale && <Pick label="Upscale" isNew value={extras.upscale} set={(upscale) => setExtras({ ...extras, upscale })} options={[[1, "Off"], [2, "2x"], [4, "4x"]]} />}
          {config.features.faces && <Toggle label="Face restoration" isNew on={extras.faces} set={(faces) => setExtras({ ...extras, faces })} hint="May change how people look" />}
          {config.features.colorize && <Toggle label="Colorize" isNew on={extras.colorize} set={(colorize) => setExtras({ ...extras, colorize })} hint="Colours are a guess" />}
          <Pick label="File type" value={format} set={setFormat} options={[["JPEG", "JPEG"], ["PNG", "PNG"]]} />
          <FileButton multiple disabled={running || items.length >= max} className={items.length ? "btn" : "btn-main"} onFiles={add}>Add photos</FileButton>
          {items.length > 0 && work.phase !== "done" && <button className="btn-main" disabled={running || waiting || !ready.length} onClick={go}>Restore all</button>}
          {work.phase === "done" && <button className="btn-main" onClick={() => download(imageUrl(work.jobId!, "zip", ""))}>Download ZIP</button>}
          {items.length > 0 && !running && <button className="btn text-sm" onClick={clear}>Delete all now</button>}
        </Panel>
      </div>
    </>
  );
}
