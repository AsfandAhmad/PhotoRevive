import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, asError, call, forget, upload, type JobEvent, type JobResult, type Photo } from "./api";

export type Work = {
  phase: "idle" | "uploading" | "running" | "done" | "error";
  percent: number; label: string; message: string; error?: ApiError; event?: JobEvent; jobId?: string; result?: JobResult;
};
const IDLE: Work = { phase: "idle", percent: 0, label: "", message: "" };

/** One server job at a time: start, follow its events, cancel, retry. */
export function useJob() {
  const [work, setWork] = useState<Work>(IDLE);
  const source = useRef<EventSource | null>(null);
  const run = useRef(0);
  const last = useRef<{ kind: string; body: unknown } | null>(null);
  const jobId = useRef<string | undefined>(undefined);

  const stop = () => { run.current++; source.current?.close(); source.current = null; };
  useEffect(() => stop, []);

  const start = useCallback(async (kind: string, body: unknown) => {
    stop();
    const mine = run.current;
    forget("jobs", jobId.current);
    jobId.current = undefined;
    last.current = { kind, body };
    setWork({ ...IDLE, phase: "running", label: "Waiting", message: "Starting" });
    const fail = (error: ApiError) => { if (mine === run.current) { stop(); setWork({ ...IDLE, phase: "error", error }); } };
    try {
      const { job_id } = await call<{ job_id: string }>(`/jobs/${kind}`, body);
      if (mine !== run.current) return forget("jobs", job_id);
      jobId.current = job_id;
      const es = (source.current = new EventSource(`/api/jobs/${job_id}/events`));
      es.addEventListener("progress", async (raw) => {
        if (mine !== run.current) return;
        const event: JobEvent = JSON.parse((raw as MessageEvent).data);
        if (event.state === "error") return fail(new ApiError(event.message, event.advice));
        if (event.state === "cancelled") { stop(); return setWork(IDLE); }
        if (event.state !== "done")
          return setWork({ phase: "running", percent: event.percent, label: event.label, message: event.message, event, jobId: job_id });
        es.close();
        try {
          const { result } = await call<{ result: JobResult }>(`/jobs/${job_id}`);
          if (mine === run.current) setWork({ phase: "done", percent: 100, label: "Done", message: "", event, jobId: job_id, result });
        } catch (e) { fail(asError(e)); }
      });
      es.onerror = () => { if (es.readyState === EventSource.CLOSED) fail(new ApiError("The connection to the server was lost.")); };
    } catch (e) { fail(asError(e)); }
  }, []);

  const cancel = useCallback(() => {
    if (jobId.current) call(`/jobs/${jobId.current}/cancel`, {}).catch(() => undefined);
    stop();
    setWork(IDLE);
  }, []);
  const reset = useCallback(() => { stop(); forget("jobs", jobId.current); jobId.current = undefined; setWork(IDLE); }, []);
  const retry = useCallback(() => { if (last.current) start(last.current.kind, last.current.body); }, [start]);
  return { work, start, cancel, reset, retry };
}

/** One photo: upload with real progress, cancel, retry. The server copy is deleted when it is replaced. */
export function usePhoto(onNew?: () => void) {
  const [photo, setPhoto] = useState<Photo | null>(null);
  const [work, setWork] = useState<Work>(IDLE);
  const abort = useRef<AbortController | null>(null);
  const last = useRef<File | null>(null);
  const current = useRef<Photo | null>(null);

  const use = useCallback((p: Photo | null) => {
    if (current.current?.id !== p?.id) forget("uploads", current.current?.id);
    current.current = p;
    setPhoto(p);
    setWork(IDLE);
    onNew?.();
  }, [onNew]);
  const add = useCallback(async (file: File) => {
    abort.current?.abort();
    const ctl = (abort.current = new AbortController());
    last.current = file;
    setWork({ ...IDLE, phase: "uploading", label: "Uploading" });
    try {
      const p = await upload(file, file.name, (percent) => setWork({
        ...IDLE, phase: "uploading", label: "Uploading", percent, message: percent >= 100 ? "Checking the photo" : "",
      }), ctl.signal);
      if (!ctl.signal.aborted) use(p);
      else forget("uploads", p.id);
    } catch (e) {
      if (!ctl.signal.aborted) setWork({ ...IDLE, phase: "error", error: asError(e) });
    }
  }, [use]);
  const cancel = useCallback(() => { abort.current?.abort(); setWork(IDLE); }, []);
  const retry = useCallback(() => { if (last.current) add(last.current); }, [add]);
  return { photo, work, add, use, cancel, retry };
}

export function useMedia(query: string) {
  const [on, setOn] = useState(() => matchMedia(query).matches);
  useEffect(() => {
    const m = matchMedia(query);
    const f = () => setOn(m.matches);
    m.addEventListener("change", f);
    return () => m.removeEventListener("change", f);
  }, [query]);
  return on;
}
