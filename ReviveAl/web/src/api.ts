export type Engine = { id: string; label: string; ai: boolean; uses_mask: boolean };
export type Config = {
  engines: Engine[];
  features: { faces: boolean; upscale: boolean; colorize: boolean };
  ai_detector: boolean;
  device: string;
  limits: { file_mb: number; batch: number; ttl_minutes: number };
};
export type Photo = { id: string; width: number; height: number; name: string; notes?: string[] };
export type Transform = { quarter_turns: number; flip_h: boolean; flip_v: boolean; keep_x: [number, number]; keep_y: [number, number] };
export type Extras = { colorize: boolean; faces: boolean; upscale: 1 | 2 | 4 };
export type Options = {
  engine: string; remove_damage: boolean; sensitivity: number; detector_threshold: number; denoise: number;
  white_balance: boolean; contrast: number; brightness: number; saturation: number; sharpen: number; strength: number;
  max_side: number;
};
export type JobEvent = {
  state: "queued" | "running" | "done" | "error" | "cancelled"; stage: string; label: string; percent: number;
  message: string; advice?: string; item?: number; rows?: BatchRow[];
};
export type BatchRow = { index: number; status: "done" | "failed"; detail: string };
export type EngineRow = { engine: string; label: string; seconds?: number; error?: string };
export type JobResult = {
  width?: number; height?: number; steps?: string[]; notes?: string[]; mask_percent?: number | null;
  engines?: EngineRow[]; rows?: BatchRow[];
};
export type Score = { method: string; psnr: number; ssim: number; lpips: number; fid: number; highlight?: boolean };
export type Results = {
  source: string; tables: { title: string; note: string; rows: Score[] }[];
  detector: { f1: number; iou: number; note: string };
};

export const NO_TRANSFORM: Transform = { quarter_turns: 0, flip_h: false, flip_v: false, keep_x: [0, 100], keep_y: [0, 100] };
export const DEFAULT_OPTIONS: Options = {
  engine: "classical", remove_damage: true, sensitivity: 0.5, detector_threshold: 0.3, denoise: 0.3, white_balance: true,
  contrast: 0.2, brightness: 0, saturation: 1, sharpen: 0.15, strength: 1, max_side: 1600,
};
const SHORT: Record<string, string> = {
  ours_full: "Latent C", ours_local: "Latent B", ours_nofuse: "Latent D", pix2pix: "Pix2Pix", classical: "Classical",
  enhance_only: "Enhance only",
};
export const shortName = (id: string) => SHORT[id] ?? id;

export class ApiError extends Error {
  constructor(message: string, public advice = "Check your connection and try again.") { super(message); }
}
export const asError = (e: unknown) => (e instanceof ApiError ? e : new ApiError("Something went wrong in the app.", "Reload the page and try again."));

function toError(body: string): ApiError {
  try {
    const { message, advice } = JSON.parse(body).error;
    return new ApiError(message, advice);
  } catch {
    return new ApiError("The server gave an unexpected answer.", "Try again in a moment.");
  }
}

export async function call<T>(path: string, body?: unknown, method = body === undefined ? "GET" : "POST"): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method, headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("The server could not be reached.");
  }
  const text = await res.text();
  if (!res.ok) throw toError(text);
  return (text ? JSON.parse(text) : undefined) as T;
}

/** Upload with the real number of bytes sent. */
export function upload(file: Blob, name: string, onProgress: (percent: number) => void, signal?: AbortSignal): Promise<Photo> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/uploads");
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress((100 * e.loaded) / e.total);
    xhr.onload = () => (xhr.status === 201 ? resolve({ ...JSON.parse(xhr.responseText), name }) : reject(toError(xhr.responseText)));
    xhr.onerror = () => reject(new ApiError("The upload was interrupted."));
    xhr.onabort = () => reject(new DOMException("cancelled", "AbortError"));
    signal?.addEventListener("abort", () => xhr.abort());
    const form = new FormData();
    form.append("file", file, name);
    xhr.send(form);
  });
}

export const previewUrl = (id: string) => `/api/uploads/${id}/preview`;
export const imageUrl = (job: string, name: string, query = "preview=true") => `/api/jobs/${job}/images/${name}?${query}`;
/** Ask the server to forget something now. It expires by itself anyway, so a failure needs no message. */
export const forget = (kind: "uploads" | "jobs", id?: string) => { if (id) call(`/${kind}/${id}`, undefined, "DELETE").catch(() => undefined); };
export function download(url: string) {
  const a = document.createElement("a");
  a.href = url;
  a.download = "";
  document.body.append(a);
  a.click();
  a.remove();
}
