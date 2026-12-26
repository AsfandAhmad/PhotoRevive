import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  asError, call, DEFAULT_OPTIONS, download, imageUrl, NO_TRANSFORM, previewUrl, shortName, type ApiError, type Config,
  type Extras, type Options, type Photo, type Transform,
} from "../api";
import CompareViewer from "../CompareViewer";
import CropEditor, { useTransformed } from "../CropEditor";
import { useJob, useMedia, usePhoto } from "../hooks";
import MaskEditor from "../MaskEditor";
import { DropZone, FileButton, Heading, New, Notes, Pick, Problem, Progress, Slider, Toggle, Window } from "../ui";

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

function Feedback({ jobId }: { jobId: string }) {
  const [vote, setVote] = useState<"up" | "down" | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const send = (v: "up" | "down") => { setVote(v); setError(null); call(`/jobs/${jobId}/feedback`, { vote: v }).catch((e) => { setVote(null); setError(asError(e)); }); };
  return (
    <div className="row" role="group" aria-label="Was this good?">
      <span aria-live="polite" className="flex items-center gap-2">{error ? error.message : vote ? "Thank you!" : <>Was this good? <New /></>}</span>
      <span className="flex">
        {(["up", "down"] as const).map((v) => (
          <button key={v} aria-label={v === "up" ? "Good result" : "Bad result"} aria-pressed={vote === v} disabled={vote !== null} onClick={() => send(v)}
            className={`grid size-10 place-items-center rounded-full text-lg ${vote === v ? "bg-sage" : vote ? "opacity-40" : "hover:bg-white/20"}`}>{v === "up" ? "👍" : "👎"}</button>
        ))}
      </span>
    </div>
  );
}

export default function Restore({ config, incoming, active }: { config: Config; incoming: Photo | null; active: boolean }) {
  const { work, start, cancel, reset, retry } = useJob();
  const [transform, setTransform] = useState<Transform>(NO_TRANSFORM);
  const [mask, setMask] = useState<{ png: string; key: string } | null>(null);
  const [auto, setAuto] = useState(true);
  const [options, setOptions] = useState<Options>({ ...DEFAULT_OPTIONS, engine: config.engines[0].id });
  const [extras, setExtras] = useState<Extras>({ colorize: false, faces: false, upscale: 1 });
  const [slider, setSlider] = useState(false);
  const [dialog, setDialog] = useState<"crop" | "mask" | null>(null);
  const [sheet, setSheet] = useState(false);
  const [format, setFormat] = useState<"PNG" | "JPEG">("PNG");
  const [ran, setRan] = useState<unknown>(null);
  const desktop = useMedia("(min-width: 64rem)");

  const fresh = useCallback(() => { reset(); setTransform(NO_TRANSFORM); setMask(null); setRan(null); }, [reset]);
  const { photo, work: up, add, use, cancel: stopUpload, retry: retryUpload } = usePhoto(fresh);
  useEffect(() => { if (incoming) use(incoming); }, [incoming, use]);

  const src = photo ? previewUrl(photo.id) : null;
  const shown = useTransformed(src, transform);
  const set = <K extends keyof Options>(k: K, v: Options[K]) => setOptions((o) => ({ ...o, [k]: v }));
  const engine = config.engines.find((e) => e.id === options.engine)!;
  const usesMask = auto || (options.remove_damage && options.engine !== "enhance_only");
  // everything that decides the size and content of the picture the mask was painted on
  const maskKey = JSON.stringify([photo?.id, transform, auto, auto ? 0 : [engine.ai, options.max_side]]);
  const maskOk = mask?.key === maskKey && usesMask;
  const base = useMemo(() => ({ upload_id: photo?.id, transform, auto, options }), [photo, transform, auto, options]);
  const body = { ...base, extras, mask: maskOk ? mask!.png : null };

  const busy = work.phase === "running" || up.phase === "uploading";
  const done = work.phase === "done" && work.jobId ? work.jobId : null;
  const stale = done && !same(body, ran);
  const restore = () => { setSheet(false); setRan(body); start("restore", body); if (!desktop) scrollTo(0, 0); };
  const resultBox = useRef<HTMLDivElement>(null);
  useEffect(() => { if (done && !matchMedia("(min-width: 48rem)").matches) resultBox.current?.scrollIntoView({ block: "start" }); }, [done]);
  const remove = () => use(null);
  const label = auto ? "Auto restore" : "Restore photo";
  const ratio = work.result?.width && work.result.height ? work.result.width / work.result.height : 4 / 3;

  const tools = (
    <>
      <Toggle label="One-click auto restore" isNew on={auto} set={setAuto} hint={auto ? "Settings are chosen from your photo" : undefined} />
      {config.features.faces && <Toggle label="Face restoration" isNew on={extras.faces} set={(faces) => setExtras({ ...extras, faces })} />}
      {config.features.upscale && (
        <Pick label="Upscale for printing" isNew value={extras.upscale} set={(upscale) => setExtras({ ...extras, upscale })} options={[[1, "Off"], [2, "2x"], [4, "4x"]]} />
      )}
      {config.features.colorize && <Toggle label="Colorize" isNew on={extras.colorize} set={(colorize) => setExtras({ ...extras, colorize })} />}
      <button className="row" disabled={!photo || busy} onClick={() => setDialog("crop")}><span>Crop and rotate</span><span className="text-sm text-mist">{same(transform, NO_TRANSFORM) ? "" : "Changed"}</span></button>
      <button className="row" disabled={!photo || busy || !usesMask} onClick={() => setDialog("mask")}><span>Edit damage mask</span><span className="text-sm text-mist">{maskOk ? "Edited" : ""}</span></button>
      <Toggle label="Zoom compare slider" on={slider} set={setSlider} disabled={!done} />
      {mask && !maskOk && <p className="text-sm text-[#ffc9a8]">Your edited mask no longer fits these settings and will not be used.</p>}
      {!auto && (
        <details open className="rounded-2xl bg-white/5 p-3">
          <summary className="cursor-pointer font-semibold">Settings</summary>
          <div className="mt-2 flex flex-col gap-2">
            <Pick label="Engine" value={options.engine} set={(v) => set("engine", v)} options={config.engines.map((e) => [e.id, shortName(e.id)])} />
            <p className="px-1 text-xs text-mist">{engine.label}{engine.ai && ". Works at up to 512 px."}</p>
            <Toggle label="Remove scratches" on={options.remove_damage} set={(v) => set("remove_damage", v)} disabled={options.engine === "enhance_only"} />
            {config.ai_detector ? <Slider label="Scratch detector threshold" min={0.05} max={0.95} value={options.detector_threshold} set={(v) => set("detector_threshold", v)} />
              : <Slider label="Scratch sensitivity" value={options.sensitivity} set={(v) => set("sensitivity", v)} />}
            <Slider label="Noise removal" value={options.denoise} set={(v) => set("denoise", v)} />
            <Toggle label="Correct colour cast" on={options.white_balance} set={(v) => set("white_balance", v)} />
            <Slider label="Contrast" value={options.contrast} set={(v) => set("contrast", v)} />
            <Slider label="Brightness" min={-50} max={50} step={1} value={options.brightness} set={(v) => set("brightness", v)} />
            <Slider label="Saturation" min={0.5} max={2} value={options.saturation} set={(v) => set("saturation", v)} />
            <Slider label="Sharpen" value={options.sharpen} set={(v) => set("sharpen", v)} />
            <Slider label="Strength" value={options.strength} set={(v) => set("strength", v)} />
            <Slider label="Working size" min={256} max={1600} step={64} unit=" px" value={options.max_side} set={(v) => set("max_side", v)} />
            <button className="btn" onClick={() => setOptions({ ...DEFAULT_OPTIONS, engine: options.engine })}>Reset settings</button>
          </div>
        </details>
      )}
      <button className="btn-main" disabled={!photo || busy} onClick={restore}>{label}</button>
      {(config.features.faces || config.features.colorize) && (
        <p className="px-2 text-center text-sm text-mist">Face restoration may slightly change how a person looks. Colorize guesses the colours.</p>
      )}
      {done && (
        <>
          <Feedback key={done} jobId={done} />
          <Pick label="File type" value={format} set={setFormat} options={[["PNG", "PNG, best quality"], ["JPEG", "JPEG, smaller"]]} />
          <button className="btn-main" onClick={() => download(imageUrl(done, "after", `format=${format}&download=true`))}>Download</button>
        </>
      )}
      {photo && <button className="btn text-sm" disabled={busy} onClick={remove}>Delete my photo now</button>}
      <p className="px-2 text-center text-xs text-mist">Photos are deleted automatically after {config.limits.ttl_minutes} minutes.</p>
    </>
  );

  return (
    <>
      <Heading title="Bring old photos back to life" sub="Upload, fix and download your photo." />
      <div className="grid items-start gap-4 lg:grid-cols-[1fr_1fr_20rem]">
        <div className="flex flex-col gap-4 empty:hidden lg:col-span-2">
          {up.phase === "uploading" && <Progress work={up} cancel={stopUpload} />}
          {up.phase === "error" && <Problem error={up.error!} retry={retryUpload} dismiss={stopUpload} />}
          {work.phase === "running" && <Progress work={work} cancel={cancel} />}
          {work.phase === "error" && <Problem error={work.error!} retry={retry} dismiss={reset} />}
          {stale && <p role="status" className="rounded-xl bg-white/10 p-3 text-sm">You changed something. Press “{label}” to update the result.</p>}
          <Notes items={photo?.notes} />
          {done && slider ? (
            <Window title="Before and after"><CompareViewer before={imageUrl(done, "before")} after={imageUrl(done, "after")} ratio={ratio} /></Window>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              <Window title="Original" onClose={photo && !busy ? remove : undefined}>
                {photo ? shown && <img src={shown} alt="Your original photo" className="w-full rounded-lg" />
                  : <DropZone title="Start with one photo" text={`Drop it here or choose a file. JPEG, PNG, TIFF, WEBP and more, up to ${config.limits.file_mb} MB.`} button="Choose photo" onFiles={([f]) => add(f)} />}
              </Window>
              <div ref={resultBox} className="flex scroll-mt-3 flex-col">
              <Window title="Restored" className="flex-1">
                {done ? (
                  <div className="relative overflow-hidden rounded-lg">
                    <img src={imageUrl(done, "before")} alt="" className="w-full" />
                    <img key={done} src={imageUrl(done, "after")} alt="Your restored photo" className="wipe absolute inset-0 size-full" />
                  </div>
                ) : (
                  <div className="grid min-h-64 flex-1 place-items-center p-6 text-center text-mist">
                    {busy ? "Working on it…" : photo ? `Ready. Press “${label}”.` : "Your restored photo will appear here."}
                  </div>
                )}
              </Window>
              </div>
            </div>
          )}
          {done && (
            <details className="glass p-4">
              <summary className="cursor-pointer font-semibold">What was done</summary>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{work.result?.steps?.map((s) => <li key={s}>{s}</li>)}</ul>
              <div className="mt-3"><Notes items={work.result?.notes} /></div>
            </details>
          )}
          {photo && !busy && <div><FileButton onFiles={([f]) => add(f)}>Choose another photo</FileButton></div>}
        </div>

        {desktop ? <aside aria-label="Tools" className="glass flex flex-col gap-2.5 p-4"><h2 className="text-base">Tools</h2>{tools}</aside> : (
          <>
            {sheet && <div className="fixed inset-0 z-20 bg-black/60" onClick={() => setSheet(false)} />}
            <aside aria-label="Tools" inert={!sheet} onKeyDown={(e) => e.key === "Escape" && setSheet(false)}
              className={`sheet fixed inset-x-0 bottom-0 z-30 flex max-h-[82dvh] flex-col gap-2.5 overflow-y-auto rounded-t-3xl border-t border-white/25 bg-panel p-4 pb-[calc(1.5rem+env(safe-area-inset-bottom))] ${sheet ? "" : "translate-y-full"}`}>
              <div className="flex items-center justify-between"><h2 className="text-base">Tools</h2><button className="btn" onClick={() => setSheet(false)}>Close</button></div>
              {tools}
            </aside>
            {!sheet && active && (
              <div className="fixed inset-x-0 bottom-0 z-10 flex gap-2 border-t border-white/20 bg-night/95 p-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))]">
                <button className="btn" aria-expanded={sheet} onClick={() => setSheet(true)}>Tools</button>
                {!photo ? <FileButton className="btn-main flex-1" disabled={busy} onFiles={([f]) => add(f)}>Choose photo</FileButton>
                  : done && !stale ? <button className="btn-main flex-1" onClick={() => download(imageUrl(done, "after", `format=${format}&download=true`))}>Download</button>
                    : <button className="btn-main flex-1" disabled={busy} onClick={restore}>{label}</button>}
              </div>
            )}
          </>
        )}
      </div>
      {dialog === "crop" && src && <CropEditor src={src} value={transform} close={() => setDialog(null)} apply={(t) => { setTransform(t); setDialog(null); }} />}
      {dialog === "mask" && <MaskEditor request={base} current={maskOk ? mask!.png : null} close={() => setDialog(null)}
        apply={(png) => { setMask(png ? { png, key: maskKey } : null); setDialog(null); }} />}
    </>
  );
}
