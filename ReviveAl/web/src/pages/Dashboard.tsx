import NeonDragon from "../NeonDragon";

export default function Dashboard({ start }: { start: () => void }) {
  return (
    <section aria-labelledby="hero-title" className="hero relative grid flex-1 items-center gap-2 overflow-hidden px-6 py-8 sm:px-12 lg:min-h-0 lg:grid-cols-[1fr_1.1fr] lg:py-4">
      <div className="z-10 max-lg:text-center">
        <h1 id="hero-title" className="hero-title">PhotoRevive</h1>
        <p className="mt-3 text-lg text-cream/90 sm:text-xl">Bring old, faded photos back to life</p>
        <button className="hero-button mt-8" onClick={start}>Let's start</button>
      </div>
      <div className="relative grid h-full min-h-0 place-items-center">
        <div aria-hidden className="divider max-lg:hidden"><span>↔</span></div>
        <div className="crop-marks grid max-h-full place-items-center p-4 lg:h-full">
          <NeonDragon className="w-[min(66vw,26rem)] lg:h-full lg:w-auto lg:max-w-full" />
        </div>
      </div>
    </section>
  );
}
