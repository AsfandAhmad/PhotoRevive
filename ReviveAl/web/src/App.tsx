import { useCallback, useEffect, useState } from "react";
import { asError, call, type ApiError, type Config, type Photo } from "./api";
import About from "./pages/About";
import Batch from "./pages/Batch";
import Compare from "./pages/Compare";
import Dashboard from "./pages/Dashboard";
import Restore from "./pages/Restore";
import Results from "./pages/Results";
import Scan from "./pages/Scan";
import { useMedia } from "./hooks";
import { Dialog, Problem } from "./ui";

const PAGES = [["/restore", "Restore"], ["/compare", "Compare"], ["/batch", "Batch"], ["/scan", "Scan"], ["/results", "Results"], ["/about", "About"]] as const;
type Path = "/" | (typeof PAGES)[number][0];       // "/" is the dashboard
type InstallEvent = Event & { prompt: () => Promise<unknown>; userChoice: Promise<{ outcome: string }> };
const here = (): Path => PAGES.find(([p]) => p === location.pathname)?.[0] ?? "/";

function InstallButton() {
  const [offer, setOffer] = useState<InstallEvent | null>(null);
  const [help, setHelp] = useState(false);
  const installed = useMedia("(display-mode: standalone)");
  useEffect(() => {
    const keep = (e: Event) => { e.preventDefault(); setOffer(e as InstallEvent); };
    const done = () => setOffer(null);
    addEventListener("beforeinstallprompt", keep);
    addEventListener("appinstalled", done);
    return () => { removeEventListener("beforeinstallprompt", keep); removeEventListener("appinstalled", done); };
  }, []);
  if (installed) return null;
  return (
    <>
      <button className="btn-main shrink-0 px-4!" onClick={async () => {
        if (!offer) return setHelp(true);
        await offer.prompt();
        setOffer(null);                  // the browser allows each offer to be used once
      }}><span aria-hidden>⤓</span>Install app</button>
      {help && (
        <Dialog title="Install PhotoRevive" close={() => setHelp(false)}>
          <ul className="space-y-2">
            <li><b>iPhone or iPad:</b> in Safari, tap Share, then “Add to Home Screen”.</li>
            <li><b>Android:</b> open the browser menu and tap “Install app” or “Add to Home screen”.</li>
            <li><b>Computer:</b> in Chrome or Edge, use the install icon in the address bar.</li>
          </ul>
          <p className="mt-3 text-sm text-mist">If it is already installed, open it from your apps. Browsers offer installing only on HTTPS or localhost.</p>
        </Dialog>
      )}
    </>
  );
}

export default function App() {
  const [path, setPath] = useState<Path>(here);
  const [seen, setSeen] = useState<Set<Path>>(() => new Set([here()]));
  const [config, setConfig] = useState<Config | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [incoming, setIncoming] = useState<Photo | null>(null);
  const [online, setOnline] = useState(navigator.onLine);

  const load = useCallback(() => { setError(null); call<Config>("/config").then(setConfig).catch((e) => setError(asError(e))); }, []);
  useEffect(load, [load]);
  useEffect(() => {
    const pop = () => setPath(here());
    const net = () => setOnline(navigator.onLine);
    addEventListener("popstate", pop); addEventListener("online", net); addEventListener("offline", net);
    return () => { removeEventListener("popstate", pop); removeEventListener("online", net); removeEventListener("offline", net); };
  }, []);
  useEffect(() => {
    setSeen((s) => new Set(s).add(path));
    const name = PAGES.find(([p]) => p === path)?.[1];
    document.title = name ? `${name} · PhotoRevive` : "PhotoRevive";
  }, [path]);
  const go = useCallback((to: Path) => { if (to !== here()) history.pushState(null, "", to); setPath(to); scrollTo(0, 0); }, []);
  const send = useCallback((p: Photo) => { setIncoming(p); go("/restore"); }, [go]);

  const page = (p: Exclude<Path, "/">, c: Config) => ({
    "/restore": <Restore config={c} incoming={incoming} active={path === "/restore"} />, "/compare": <Compare config={c} />, "/batch": <Batch config={c} />,
    "/scan": <Scan active={path === "/scan"} send={send} />, "/results": <Results />, "/about": <About config={c} />,
  })[p];
  const home = path === "/";
  const follow = (p: Path) => (e: React.MouseEvent) => { if (!e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); go(p); } };
  return (
    <div className={`mx-auto max-w-[1400px] px-3 pt-3 sm:px-6 sm:pt-6 ${home ? "flex min-h-dvh flex-col pb-3 sm:pb-6 lg:h-dvh" : "pb-28 lg:pb-8"}`}>
      <a href="#main" className="sr-only focus:not-sr-only">Skip to content</a>
      <nav aria-label="Main" className="glass mb-5 flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3">
        <a href="/" aria-current={home ? "page" : undefined} onClick={follow("/")} className="mr-auto text-xl font-bold">PhotoRevive</a>
        <div className="order-3 -mx-2 flex w-[calc(100%+1rem)] overflow-x-auto px-1 py-1 [scrollbar-width:none] lg:order-none lg:mx-0 lg:w-auto">
          {PAGES.map(([p, name]) => (
            <a key={p} href={p} aria-current={p === path ? "page" : undefined} onClick={follow(p)}
              className={`grid min-h-11 shrink-0 place-items-center rounded-full px-3.5 ${p === path ? "bg-sage font-semibold text-night" : "hover:bg-white/15"}`}>{name}</a>
          ))}
        </div>
        <InstallButton />
      </nav>
      {!online && <p role="status" className="mb-4 rounded-xl bg-[#4a1d10] p-3">You are offline. Restoring photos needs a connection.</p>}
      <main id="main" className={home ? "flex min-h-0 flex-1 flex-col" : ""}>
        {home && <Dashboard start={() => go("/restore")} />}
        {!home && error && <Problem error={error} retry={load} />}
        {!home && !config && !error && <p role="status" className="p-10 text-center text-mist">Loading…</p>}
        {/* visited pages stay mounted, so a photo or a running job survives switching tabs */}
        {config && PAGES.map(([p]) => (seen.has(p) || p === path || (p === "/restore" && incoming)) && <div key={p} hidden={p !== path}>{page(p, config)}</div>)}
      </main>
    </div>
  );
}
