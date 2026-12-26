import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, asError, call, previewUrl, type Photo } from "../api";
import { Handles } from "../Handles";
import { usePhoto } from "../hooks";
import { FileButton, Heading, Panel, Problem, Progress, Toggle, Window } from "../ui";

const WHOLE = [[0.04, 0.04], [0.96, 0.04], [0.96, 0.96], [0.04, 0.96]];

export default function Scan({ active, send }: { active: boolean; send: (p: Photo) => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [wanted, setWanted] = useState(false);
  const [live, setLive] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [corners, setCorners] = useState<number[][] | null>(null);
  const [found, setFound] = useState<boolean | null>(null);
  const [crop, setCrop] = useState(true);
  const [straighten, setStraighten] = useState(true);
  const [glare, setGlare] = useState(true);
  const [busy, setBusy] = useState(false);
  const clear = useCallback(() => { setCorners(null); setFound(null); setError(null); }, []);
  const { photo, work, add, use, cancel, retry } = usePhoto(clear);

  useEffect(() => {                      // the camera runs only while this page is open and has no picture yet
    if (!wanted || !active || photo) return;
    let stream: MediaStream | null = null, stopped = false;
    const start = navigator.mediaDevices?.getUserMedia({ video: { facingMode: "environment", width: { ideal: 2560 }, height: { ideal: 1440 } }, audio: false });
    if (!start) {
      setWanted(false);
      setError(new ApiError("The camera is not available here.", "Browsers allow it only on HTTPS or localhost. You can choose a picture instead."));
      return;
    }
    start.then((s) => {
      stream = s;
      if (stopped) return s.getTracks().forEach((t) => t.stop());
      if (video.current) { video.current.srcObject = s; video.current.play().catch(() => undefined); }
      setLive(true);
    }).catch((e: DOMException) => {
      if (stopped) return;
      setWanted(false);
      setError(new ApiError(e.name === "NotAllowedError" ? "The camera is blocked." : "No camera could be started.",
        e.name === "NotAllowedError" ? "Allow the camera in your browser's site settings, or choose a picture instead." : "Choose a picture instead."));
    });
    return () => { stopped = true; setLive(false); stream?.getTracks().forEach((t) => t.stop()); };
  }, [wanted, active, photo]);

  useEffect(() => {
    if (!photo) return;
    let current = true;
    call<{ corners: number[][] | null }>("/scan/detect", { upload_id: photo.id })
      .then((r) => { if (current) { setFound(!!r.corners); setCorners(r.corners ?? WHOLE); } })
      .catch((e) => { if (current) { setCorners(WHOLE); setError(asError(e)); } });
    return () => { current = false; };
  }, [photo]);

  const shoot = () => {
    const v = video.current!;
    const c = document.createElement("canvas");
    c.width = v.videoWidth;
    c.height = v.videoHeight;
    c.getContext("2d")!.drawImage(v, 0, 0);
    c.toBlob((b) => { if (b) add(new File([b], "scan.jpg", { type: "image/jpeg" })); }, "image/jpeg", 0.95);
  };
  const finish = async () => {
    setBusy(true);
    setError(null);
    try {
      const p = await call<Omit<Photo, "name">>("/scan", { upload_id: photo!.id, corners, auto_crop: crop, straighten, remove_glare: glare });
      send({ ...p, name: photo!.name });
      setWanted(false);
      use(null);
    } catch (e) { setError(asError(e)); }
    setBusy(false);
  };
  return (
    <>
      <Heading title="Scan a printed photo" isNew sub="Use your camera to capture an old print." />
      <div className="grid items-start gap-4 lg:grid-cols-[1fr_20rem]">
        <div className="flex flex-col gap-4">
          {work.phase === "uploading" && <Progress work={work} cancel={cancel} />}
          {work.phase === "error" && <Problem error={work.error!} retry={retry} dismiss={cancel} />}
          {error && <Problem error={error} dismiss={() => setError(null)} />}
          <Window title="Camera" onClose={photo ? () => use(null) : wanted ? () => setWanted(false) : undefined} closeLabel="Close">
            {photo ? (
              <div className="grid place-items-center rounded-lg bg-black/40 p-5">
                {corners && (crop || straighten)
                  ? <Handles src={previewUrl(photo.id)} points={corners} move={(i, x, y) => setCorners(corners.map((p, j) => (j === i ? [x, y] : p)))} />
                  : <img src={previewUrl(photo.id)} alt="Your picture" className="max-h-[56dvh]" />}
              </div>
            ) : wanted ? (
              <div className="relative overflow-hidden rounded-lg bg-black">
                <video ref={video} playsInline muted aria-label="Camera picture" className="max-h-[64dvh] w-full object-contain" />
                <div aria-hidden className="absolute inset-[7%] rounded-xl border-3 border-dashed border-ember" />
                {!live && <p role="status" className="absolute inset-0 grid place-items-center">Starting the camera…</p>}
              </div>
            ) : (
              <div className="grid min-h-72 place-items-center p-6 text-center">
                <div className="flex flex-col items-center gap-3">
                  <p className="text-lg font-semibold">Lay the print on a plain, darker surface</p>
                  <p className="max-w-sm text-sm text-mist">Soft daylight works best. Turn the flash off to avoid glare, and keep the whole print in view.</p>
                  <button className="btn-main" onClick={() => { setError(null); setWanted(true); }}>Open camera</button>
                  <FileButton onFiles={([f]) => add(f)}>Choose a picture</FileButton>
                </div>
              </div>
            )}
          </Window>
          {found !== null && <p role="status" className="text-sm text-mist">{found ? "Print found. Drag the corners if they are not exact." : "The edges were not found. Drag the corners onto the print."}</p>}
        </div>
        <Panel title="Capture">
          <Toggle label="Auto-crop" on={crop} set={setCrop} />
          <Toggle label="Straighten" on={straighten} set={setStraighten} />
          <Toggle label="Remove glare" on={glare} set={setGlare} hint="Fills small reflections with a guess" />
          {photo ? <button className="btn" disabled={busy} onClick={() => { use(null); setWanted(true); }}>Take again</button>
            : <button className="btn-main" disabled={wanted && !live} onClick={() => (live ? shoot() : (setError(null), setWanted(true)))}>Take photo</button>}
          <button className="btn-main" disabled={!photo || !corners || busy} onClick={finish}>{busy ? "Preparing…" : "Send to Restore"}</button>
        </Panel>
      </div>
    </>
  );
}
