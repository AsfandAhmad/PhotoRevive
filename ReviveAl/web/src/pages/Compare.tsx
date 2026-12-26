import { useState } from "react";
import { DEFAULT_OPTIONS, download, imageUrl, previewUrl, shortName, type Config } from "../api";
import CompareViewer from "../CompareViewer";
import { useJob, usePhoto } from "../hooks";
import { DropZone, FileButton, Heading, Panel, Problem, Progress, Window } from "../ui";

export default function Compare({ config }: { config: Config }) {
  const { work, start, cancel, reset, retry } = useJob();
  const { photo, work: up, add, use, cancel: stopUpload, retry: retryUpload } = usePhoto(reset);
  const [chosen, setChosen] = useState(() => config.engines.map((e) => e.id));
  const [open, setOpen] = useState<string | null>(null);
  const busy = work.phase === "running" || up.phase === "uploading";
  const job = work.phase === "done" ? work.jobId! : null;
  const rows = work.result?.engines ?? [];
  const inspected = rows.find((r) => r.engine === open && !r.error);
  const toggle = (id: string) => setChosen((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]));
  return (
    <>
      <Heading title="Compare engines" sub="Run several engines on one photo, with the same size, mask and colour settings." />
      <div className="flex flex-col gap-4">
        {!photo && up.phase !== "uploading" && (
          <div className="glass flex p-3"><DropZone title="Choose a photo to compare" text="Every engine will restore the same photo, so you can pick the result you like." button="Choose photo" onFiles={([f]) => add(f)} /></div>
        )}
        {up.phase === "uploading" && <Progress work={up} cancel={stopUpload} />}
        {up.phase === "error" && <Problem error={up.error!} retry={retryUpload} dismiss={stopUpload} />}
        {photo && (
          <div className="grid items-start gap-4 md:grid-cols-[1fr_1.4fr]">
            <Window title="Original" onClose={busy ? undefined : () => use(null)}><img src={previewUrl(photo.id)} alt="Your original photo" className="max-h-80 w-full rounded-lg object-contain" /></Window>
            <Panel title="Engines">
              {config.engines.map((e) => (
                <label key={e.id} className="row"><span>{shortName(e.id)}<span className="block text-xs text-mist">{e.label}</span></span>
                  <input type="checkbox" className="size-5 accent-sage" checked={chosen.includes(e.id)} onChange={() => toggle(e.id)} /></label>
              ))}
              {config.engines.length < 6 && <p className="text-sm text-mist">Engines whose model files are not on this server are not listed.</p>}
              <button className="btn-main" disabled={busy || chosen.length < 2} onClick={() => { setOpen(null); start("compare", { upload_id: photo.id, engines: chosen, options: { ...DEFAULT_OPTIONS, engine: chosen[0] } }); }}>Compare</button>
              {chosen.length < 2 && <p role="status" className="text-sm">Choose at least two engines.</p>}
              <FileButton disabled={busy} onFiles={([f]) => add(f)}>Choose another photo</FileButton>
            </Panel>
          </div>
        )}
        {work.phase === "running" && <Progress work={work} cancel={cancel} />}
        {work.phase === "error" && <Problem error={work.error!} retry={retry} dismiss={reset} />}
        {job && inspected && (
          <Window title={`Before and after: ${shortName(inspected.engine)}`} onClose={() => setOpen(null)} closeLabel="Close">
            <CompareViewer before={imageUrl(job, "before")} after={imageUrl(job, inspected.engine)} ratio={photo ? photo.width / photo.height : 4 / 3} />
          </Window>
        )}
        {job && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {rows.map((r) => (
              <Window key={r.engine} title={r.error ? shortName(r.engine) : `${shortName(r.engine)}, ${r.seconds!.toFixed(1)} s`}>
                {r.error ? <p className="p-4">{r.error}</p> : (
                  <>
                    <img src={imageUrl(job, r.engine)} alt={`Result of ${r.label}`} className="wipe w-full rounded-lg" />
                    <div className="mt-2 flex gap-2">
                      <button className="btn flex-1" onClick={() => { setOpen(r.engine); }}>Compare</button>
                      <button className="btn flex-1" onClick={() => download(imageUrl(job, r.engine, "download=true"))}>Download</button>
                    </div>
                  </>
                )}
              </Window>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
