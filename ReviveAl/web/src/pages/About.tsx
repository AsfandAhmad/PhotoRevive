import type { Config } from "../api";
import { Heading, Panel } from "../ui";

const Rows = ({ rows }: { rows: [string, string][] }) => (
  <dl className="flex flex-col gap-2.5">{rows.map(([k, v]) => <div key={k} className="row"><dt>{k}</dt><dd className="text-right text-sm">{v}</dd></div>)}</dl>
);

export default function About({ config }: { config: Config }) {
  return (
    <>
      <Heading title="About and limitations" sub="A PyTorch re-implementation of Bringing Old Photos Back to Life (CVPR 2020)." />
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <Panel title="How it works">
          <Rows rows={[["VAE1", "Damaged and real photos"], ["VAE2", "Clean photos"], ["Mapping network", "Damaged to clean"], ["Scratch U-Net", "Finds cracks"]]} />
          <p className="text-sm text-mist">Engines on this server: {config.engines.map((e) => e.label).join("; ")}.</p>
        </Panel>
        <Panel title="Limitations">
          <Rows rows={[["Latent model", "Behind Pix2Pix"], ["VAE2", "Undertrained"], ["Real old photos", "Not yet measured"], ["Creases and tears", "Not trained for"]]} />
          <p className="text-sm text-mist">Scratch removal can mistake hair, fabric or texture for damage. Large missing areas are filled plausibly, not recovered.</p>
        </Panel>
        <Panel title="Privacy" isNew>
          <Rows rows={[["Uploads and results", `Deleted after ${config.limits.ttl_minutes} min`], ["Stored on disk", "Never"], ["File names", "Never logged"], ["Setup", "No Python needed"]]} />
          <p className="text-sm text-mist">Photos are processed on this server and not sent to other services. A thumbs up or down saves only your vote and the settings used.</p>
        </Panel>
        <Panel title="Models by other authors" className="md:col-span-2 lg:col-span-3">
          <Rows rows={[["Face restoration", "GFPGAN, Apache 2.0 with non-commercial parts"], ["Upscaling", "Real-ESRGAN, BSD 3-Clause"], ["Colorization", "DDColor, Apache 2.0"], ["Face detection", "YuNet, MIT"]]} />
          <p className="text-sm text-mist">Face restoration redraws facial details and may change how a person looks. Colorization guesses colours. Neither is a record of how things really were.</p>
          <p className="text-sm text-mist">Team: Ali Mobin, Usman Ahmed, Asfand Ahmed</p>
        </Panel>
      </div>
    </>
  );
}
