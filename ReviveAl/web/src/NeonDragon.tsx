/** A dragon drawn only with light: vector outlines plus electric arcs generated along the same lines. No image files. */
type P = [number, number];

/** Points on a smooth curve through `pts` (Catmull-Rom). */
function curve(pts: P[], closed = false, steps = 10): P[] {
  const n = pts.length, out: P[] = [];
  const at = (i: number) => (closed ? pts[(i + n) % n] : pts[Math.min(n - 1, Math.max(0, i))]);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    for (let s = 0; s < steps; s++) {
      const t = s / steps;
      out.push([0, 1].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3)) as P);
    }
  }
  return closed ? out : [...out, pts[n - 1]];
}
const path = (pts: P[], closed = false) => "M" + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L") + (closed ? "Z" : "");
const smooth = (pts: P[], closed = false) => path(curve(pts, closed), closed);
/** A pointed shape: horn, claw or spike, bent sideways by `bend`. */
const spike = (a: P, tip: P, b: P, bend = 0) => {
  const q = (p: P): string => {
    const dx = tip[0] - p[0], dy = tip[1] - p[1];
    return `${(p[0] + dx / 2 - dy * bend).toFixed(1)} ${(p[1] + dy / 2 + dx * bend).toFixed(1)}`;
  };
  return `M${a.join(" ")}Q${q(a)} ${tip.join(" ")}Q${q(b)} ${b.join(" ")}`;
};
const pick = (line: P[], t: number) => line[Math.round(t * (line.length - 1))];
const range = (n: number) => Array.from({ length: n }, (_, i) => i);
const ribs = (a: P[], b: P[], n: number, from = 0, to = 1) =>
  range(n).map((i) => { const t = from + ((to - from) * i) / (n - 1); return path([pick(a, t), pick(b, t)]); }).join("");

// ---- head and neck
const HEAD: P[] = [[354, 364], [340, 358], [322, 361], [309, 370], [297, 379], [296, 389], [302, 398], [300, 403], [292, 409], [288, 418], [293, 427], [304, 429], [320, 424], [336, 416], [350, 409], [359, 399], [362, 388], [359, 375]];
const HORNS = [
  spike([313, 365], [326, 318], [327, 360], 0.12), spike([333, 359], [350, 330], [343, 358], 0.12), spike([347, 360], [404, 318], [360, 374], -0.13),
  spike([361, 376], [406, 356], [364, 386], -0.08), spike([364, 388], [398, 386], [366, 397], -0.06), spike([357, 404], [378, 416], [349, 411], 0.05),
];
const FACE = [
  smooth([[296, 422], [310, 423], [323, 417], [339, 407], [352, 398]]), smooth([[314, 397], [326, 384], [340, 378], [353, 377]]),
  smooth([[303, 398], [312, 401], [320, 410]]), smooth([[310, 370], [316, 380], [314, 390]]), smooth([[346, 409], [345, 395], [352, 384], [355, 374]]),
];
const EYE = smooth([[319, 398], [329, 387], [344, 384], [340, 394], [329, 401]], true);
const throat = curve([[343, 413], [341, 430], [336, 446], [332, 462]]);
const throatIn = curve([[361, 402], [364, 420], [364, 440], [361, 460]]);
const nape = curve([[365, 392], [375, 408], [379, 424], [386, 434], [400, 428]]);
const NECK = [path(throat), path(throatIn), path(nape), ribs(throat, throatIn, 7, 0.08, 1), ...[0.12, 0.34, 0.56].map((t) => { const [x, y] = pick(nape, t); return spike([x - 1, y - 5], [x + 17, y - 6], [x + 3, y + 6], -0.1); })];

// ---- body and legs
const chest = curve([[332, 462], [329, 480], [334, 499], [347, 513], [364, 521], [382, 522], [400, 515]]);
const back = curve([[400, 428], [416, 426], [434, 434], [450, 443], [464, 452]]);
const BODY = [
  path(chest), path(back), smooth([[424, 508], [437, 506], [450, 500]]), smooth([[361, 460], [372, 450], [386, 434]]),
  smooth([[361, 460], [372, 474], [374, 492], [386, 512]]), smooth([[333, 495], [346, 502], [360, 504], [374, 498]]), smooth([[426, 462], [438, 464], [449, 470]]), smooth([[427, 484], [438, 485], [449, 486]]),
];
/** A whole leg, from the shoulder or hip down one side to the ankle and up the other. */
const LEG_F: P[] = [[408, 570], [411, 554], [415, 538], [412, 524], [403, 510], [393, 495], [388, 477], [394, 459], [408, 449], [423, 455], [432, 473], [433, 491], [440, 508], [446, 525], [441, 541], [434, 555], [432, 571]];
const LEG_B: P[] = [[460, 573], [464, 557], [467, 543], [463, 529], [452, 515], [444, 499], [443, 479], [450, 460], [464, 450], [479, 455], [489, 474], [488, 494], [491, 509], [502, 524], [494, 541], [487, 556], [484, 573]];
const LEG_FAR: P[] = [[352, 564], [356, 549], [363, 536], [364, 519], [386, 519], [384, 536], [376, 550], [372, 565]];
/** A clawed foot pointing left; (x, y) is the middle of the ankle. */
const foot = (x: number, y: number, k = 1) => {
  const at = (dx: number, dy: number): P => [Math.round((x + dx * k) * 10) / 10, Math.round((y + dy * k) * 10) / 10];
  return [
    spike(at(12, 0), at(31, 18), at(12, 11), -0.12), spike(at(-12, 0), at(-41, 27), at(-10, 13), 0.17), spike(at(-10, 12), at(-23, 40), at(0, 14), 0.13),
    spike(at(0, 14), at(1, 44), at(11, 12), 0.07), smooth([at(-13, 0), at(0, -4), at(13, 0)]), smooth([at(-13, -6), at(0, -10), at(13, -6)]),
  ];
};
const FOOT_F = foot(420, 574), FOOT_B = foot(472, 577, 0.95);
const LEGS = [smooth(LEG_F), smooth(LEG_B), ...FOOT_F, ...FOOT_B, spike([498, 518], [515, 516], [500, 532], 0.05), spike([444, 519], [457, 519], [445, 532], 0.05),
  smooth([[391, 487], [405, 497], [421, 498], [434, 492]]), smooth([[412, 527], [428, 520], [444, 519]]), smooth([[414, 541], [428, 545], [441, 541]]),
  smooth([[444, 497], [458, 508], [476, 510], [490, 503]]), smooth([[463, 531], [480, 524], [499, 519]]), smooth([[466, 546], [480, 549], [492, 545]])];
const FAR_LEG = [smooth(LEG_FAR), ...foot(362, 568, 0.75)];
const LEG_MASK = [smooth(LEG_F, true), smooth(LEG_B, true), ...FOOT_F.slice(0, 4), ...FOOT_B.slice(0, 4), "M407 570h26v18h-26zM459 573h26v17h-26z"];
const JOINTS: [number, number, number][] = [[411, 474, 8], [466, 477, 8], [411, 474, 3], [466, 477, 3], [350, 487, 9]];

// ---- tail: two long edges, plates between them, spikes on the outside
const tailOut = curve([[470, 455], [498, 462], [524, 474], [544, 494], [553, 518], [547, 543], [528, 559], [500, 570], [464, 580], [424, 592], [384, 603], [342, 611], [306, 610], [282, 598], [276, 581], [290, 566], [320, 554], [360, 545], [402, 541], [446, 543], [486, 551]]);
const tailIn = curve([[480, 492], [498, 494], [514, 501], [525, 512], [527, 526], [519, 540], [502, 549], [478, 556], [446, 564], [410, 573], [374, 584], [340, 591], [314, 590], [300, 585], [299, 579], [309, 572], [334, 564], [366, 557], [402, 554], [442, 556], [478, 561]]);
const whip = curve([[318, 555], [288, 558], [262, 552], [250, 536], [254, 518], [268, 506]]);
const whipIn = curve([[300, 562], [282, 566], [256, 560], [241, 540], [246, 514], [262, 499]]);
const TAIL = [
  path(tailOut), path(tailIn), ribs(tailOut, tailIn, 34, 0.02, 0.98), path(whip), path(whipIn), ribs(whip, whipIn, 8, 0.25, 0.95),
  spike([262, 499], [262, 470], [270, 492], -0.08), spike([270, 492], [302, 458], [276, 500], 0.08), spike([276, 500], [304, 492], [268, 506], 0.06),
  ...range(11).map((i) => {
    const j = 6 + i * 6, [x, y] = tailOut[j], [u, v] = tailOut[j + 3], l = Math.hypot(u - x, v - y), h = 13 - i * 0.55;
    return spike([x, y], [(x + u) / 2 + ((v - y) / l) * h + 3, (y + v) / 2 - ((u - x) / l) * h], [u, v]);
  }),
];

// ---- wings: arm, fingers, scalloped edge
type Wing = { arm: P[]; lead: P[]; tips: P[]; dips: P[]; root: P };
const NEAR: Wing = { arm: [[412, 428], [434, 404], [443, 366], [436, 316]], lead: [[436, 316], [470, 270], [522, 248], [592, 262]], tips: [[592, 262], [588, 344], [544, 402], [490, 430]], dips: [[556, 306], [548, 362], [500, 392], [462, 426]], root: [452, 442] };
const FAR: Wing = { arm: [[398, 426], [404, 392], [414, 344], [408, 290]], lead: [[408, 290], [384, 256], [344, 240], [284, 252]], tips: [[284, 252], [294, 302], [340, 318]], dips: [[312, 278], [334, 296], [382, 322]], root: [396, 396] };
const wing = ({ arm, lead, tips, dips, root }: Wing) => {
  const wrist = lead[0];
  const edge = tips.map((t, i) => { const to = tips[i + 1] ?? root; return `M${t.join(" ")}Q${dips[i].join(" ")} ${to.join(" ")}`; }).join("");
  const fingers = tips.slice(1).map((t, i) => smooth([wrist, [(wrist[0] + t[0]) / 2 + (t[0] > wrist[0] ? 9 : -9) - i * 2, (wrist[1] + t[1]) / 2 - 12 + i * 3], t]));
  const inner = curve(arm).map(([x, y]) => [x + (t(root, wrist) ? 7 : -7), y + 2] as P);
  return { lines: [smooth(arm), smooth(lead), edge, spike([wrist[0] - 5, wrist[1] + 6], [wrist[0] + (t(root, wrist) ? -9 : 10), wrist[1] - 22], [wrist[0] + 4, wrist[1]], 0.1)], thin: [...fingers, path(inner)],
    area: `M${arm[0].join(" ")}L${curve(arm).concat(curve(lead)).map((p) => p.join(" ")).join("L")}${tips.slice(1).map((p, i) => `Q${dips[i].join(" ")} ${p.join(" ")}`).join("")}Q${dips[tips.length - 1].join(" ")} ${root.join(" ")}Z` };
};
const t = (root: P, wrist: P) => root[0] > wrist[0];
const nearWing = wing(NEAR), farWing = wing(FAR);

// ---- electric arcs: a jagged copy of a line that jumps on and off it
function random(seed: number) {
  return () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
}
function arc(line: P[], seed: number, reach = 7): string {
  const rnd = random(seed), out: P[] = [];
  let next = 0, walked = 0;
  for (let i = 0; i < line.length; i++) {
    if (i) walked += Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]);
    if (walked < next) continue;
    next = walked + 5 + rnd() * 13;
    const [x, y] = line[i], [u, v] = line[Math.min(i + 1, line.length - 1)], l = Math.hypot(u - x, v - y) || 1;
    const off = (rnd() - 0.4) * 2 * reach * (rnd() < 0.3 ? 0.1 : 1);
    out.push([x + ((v - y) / l) * off, y - ((u - x) / l) * off]);
  }
  return path(out);
}
function bolt([x, y]: P, [u, v]: P, seed: number): string {
  const rnd = random(seed), n = 7;
  return path(range(n + 1).map((i) => { const k = i && i < n ? (rnd() - 0.5) * 20 : 0; return [x + ((u - x) * i) / n + k, y + ((v - y) * i) / n - k * 0.7]; }));
}
const headTop = curve([[288, 418], [297, 380], [322, 361], [354, 364], [366, 392], [379, 424], [400, 428], [434, 434], [464, 452]]);
const FOLLOW: [P[], number][] = [
  [curve(NEAR.lead), 10], [curve(NEAR.arm), 6], [curve(FAR.lead), 9], [headTop, 6], [chest, 6], [tailOut, 7], [tailIn.slice(60, 150), 5], [whip, 5], [curve(LEG_F).slice(20, 150), 4], [curve(LEG_B).slice(20, 150), 4],
];
const ARCS = [11, 47, 83].map((seed, k) => [
  ...FOLLOW.filter((_, i) => (i + k) % 3 !== 0).map(([line, reach], i) => arc(line, seed * 97 + i * 31, reach)),
  ...[bolt([592, 262], [622, 226], seed), bolt([404, 318], [430, 268], seed + 5), bolt([302, 458], [326, 432], seed + 9), bolt([553, 518], [606, 494], seed + 3), bolt([284, 252], [252, 222], seed + 7), bolt([288, 418], [250, 436], seed + 8)].filter((_, i) => i % 3 === k),
]);

const BOX = "226 208 408 424";
const Lines = ({ d, w }: { d: string[]; w: number }) => <path d={d.join("")} strokeWidth={w} />;

function Drawing() {
  return (
    <>
      <g mask="url(#behind-far-wing)"><Lines d={farWing.lines} w={1.6} /><g opacity=".6"><Lines d={farWing.thin} w={0.9} /></g></g>
      <g mask="url(#behind-legs)"><Lines d={[...TAIL.slice(0, 2), ...TAIL.slice(3, 5), ...TAIL.slice(6)]} w={1.7} /><g opacity=".55"><Lines d={[TAIL[2], TAIL[5]]} w={0.9} /></g><g opacity=".7"><Lines d={FAR_LEG} w={1.2} /></g></g>
      <g mask="url(#behind-thighs)"><Lines d={BODY.slice(0, 3)} w={2} /><g opacity=".65"><Lines d={BODY.slice(3)} w={1} /></g></g>
      <Lines d={LEGS.slice(0, -6)} w={1.9} /><g opacity=".65"><Lines d={LEGS.slice(-6)} w={1} /></g>
      <Lines d={[...NECK.slice(0, 3), ...NECK.slice(4)]} w={1.7} /><g opacity=".7"><Lines d={[NECK[3]]} w={1} /></g>
      <Lines d={nearWing.lines} w={2.1} /><g opacity=".75"><Lines d={nearWing.thin} w={1.2} /></g>
      <Lines d={[smooth(HEAD, true), ...HORNS]} w={2} /><g opacity=".75"><Lines d={FACE} w={1.1} /></g><Lines d={[EYE]} w={1.3} />
      {JOINTS.map(([x, y, r]) => <circle key={`${x}-${r}`} cx={x} cy={y} r={r} strokeWidth="1.3" />)}
      <circle cx="303" cy="413" r="2.4" strokeWidth="1.1" />
    </>
  );
}

export default function NeonDragon({ className = "" }: { className?: string }) {
  const all = "absolute inset-0 size-full";
  return (
    <div role="img" aria-label="A dragon made of neon lightning" className={`relative ${className}`} style={{ aspectRatio: "408 / 424" }}>
      <svg aria-hidden viewBox={BOX} className={`${all} dragon-hum overflow-visible`} fill="none" strokeLinecap="round" strokeLinejoin="round">
        <defs>
          <filter id="wide-glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9" /></filter>
          <filter id="near-glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="2.6" /></filter>
          {/* nearer parts hide the lines behind them */}
          {([["behind-far-wing", [nearWing.area, smooth(HEAD, true), ...HORNS]], ["behind-legs", LEG_MASK], ["behind-thighs", LEG_MASK]] as [string, string[]][]).map(([id, shapes]) => (
            <mask key={id} id={id} maskUnits="userSpaceOnUse" x="200" y="190" width="460" height="460"><rect x="200" y="190" width="460" height="460" fill="#fff" />{shapes.map((d, i) => <path key={i} d={d} fill="#000" />)}</mask>
          ))}
          {[["ember", "#ff8a1f"], ["amber", "#ffc44d"]].map(([id, c]) => <radialGradient key={id} id={id}><stop offset=".1" stopColor={c} stopOpacity=".95" /><stop offset="1" stopColor={c} stopOpacity="0" /></radialGradient>)}
          <g id="dragon-lines"><Drawing /></g>
        </defs>
        <use href="#dragon-lines" stroke="#0a9dff" filter="url(#wide-glow)" opacity=".95" />
        <use href="#dragon-lines" stroke="#35e6ff" filter="url(#near-glow)" />
        <use href="#dragon-lines" stroke="#35e6ff" filter="url(#near-glow)" />
        <use href="#dragon-lines" stroke="#a5f5ff" />
        <circle cx="331" cy="393" r="17" fill="url(#amber)" /><circle cx="331" cy="393" r="3.2" fill="#fff6d8" />
        <circle cx="350" cy="487" r="27" fill="url(#ember)" /><circle cx="350" cy="487" r="4" fill="#fff0cf" />
      </svg>
      {ARCS.map((d, i) => (
        <svg key={i} aria-hidden viewBox={BOX} className={`${all} dragon-arc overflow-visible`} style={{ animationDelay: `${i * -0.9}s` }} fill="none" strokeLinejoin="bevel">
          <path d={d.join("")} stroke="#35e6ff" strokeWidth="4" opacity=".28" /><path d={d.join("")} stroke="#e9fdff" strokeWidth=".9" />
        </svg>
      ))}
    </div>
  );
}
