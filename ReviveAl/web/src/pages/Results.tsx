import { useCallback, useEffect, useState } from "react";
import { asError, call, type ApiError, type Results as Data } from "../api";
import { Heading, Panel, Problem } from "../ui";

export default function Results() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const load = useCallback(() => { setError(null); call<Data>("/results").then(setData).catch((e) => setError(asError(e))); }, []);
  useEffect(load, [load]);
  return (
    <>
      <Heading title="Results" sub="Synthetic test set of 100 DIV2K images. Higher PSNR and SSIM, lower LPIPS and FID are better." />
      {error && <Problem error={error} retry={load} />}
      <div className="flex flex-col gap-4">
        {data?.tables.map((t) => (
          <Panel key={t.title} title={t.title}>
            <p className="text-sm text-mist">{t.note}</p>
            <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={`${t.title} scores`}>
              <table className="w-full min-w-[32rem] text-right tabular-nums">
                <thead><tr className="text-mist">{["Method", "PSNR", "SSIM", "LPIPS", "FID"].map((h) => <th key={h} scope="col" className="px-2.5 py-2 font-normal first:text-left">{h}</th>)}</tr></thead>
                <tbody>{t.rows.map((r) => (
                  <tr key={r.method} className={r.highlight ? "bg-sage/25" : ""}>
                    <th scope="row" className="px-2.5 py-2 text-left font-normal">{r.method}</th>
                    <td className="px-2.5">{r.psnr.toFixed(2)}</td><td className="px-2.5">{r.ssim.toFixed(3)}</td><td className="px-2.5">{r.lpips.toFixed(3)}</td><td className="px-2.5">{r.fid.toFixed(1)}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </Panel>
        ))}
        {data && (
          <Panel title="How to read this">
            <p>Pix2Pix is best on every metric. The highlighted row is this project's own full latent model, which does not beat it.</p>
            <p>Scratch detector: F1 {data.detector.f1}, IoU {data.detector.iou}. {data.detector.note}</p>
            <p className="text-sm text-mist">Source: {data.source} Quality on real old photos has not been measured. Face restoration, upscaling and colorization are models by other authors and are not part of these scores.</p>
          </Panel>
        )}
      </div>
    </>
  );
}
