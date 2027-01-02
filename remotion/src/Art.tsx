import React from "react";
import { INK } from "./StudioKit";

// Hand-drawn subjects and settings. Scenes place and animate them instead of drawing them from scratch.
// The comment above each export is its documentation in the scene prompt (see scripts/render_video.py).

export type ArtProps = {
  x?: number;
  y?: number;
  scale?: number;
  rotate?: number;
  flip?: boolean;
  /** localFrame: drives blinking, flapping, spinning. */
  f?: number;
};

const darken = (hex: string, k = 0.76) =>
  "#" +
  [1, 3, 5]
    .map((i) =>
      Math.round(parseInt(hex.slice(i, i + 2), 16) * k)
        .toString(16)
        .padStart(2, "0"),
    )
    .join("");

/** path data of an ellipse */
export const ellipse = (cx: number, cy: number, rx: number, ry = rx) =>
  `M ${cx - rx} ${cy} a ${rx} ${ry} 0 1 0 ${rx * 2} 0 a ${rx} ${ry} 0 1 0 ${-rx * 2} 0 Z`;

/** path data of a rounded rectangle */
export const roundRect = (x: number, y: number, w: number, h: number, r = 20) =>
  `M ${x + r} ${y} h ${w - 2 * r} a ${r} ${r} 0 0 1 ${r} ${r} v ${h - 2 * r} a ${r} ${r} 0 0 1 ${-r} ${r} h ${2 * r - w} a ${r} ${r} 0 0 1 ${-r} ${-r} v ${2 * r - h} a ${r} ${r} 0 0 1 ${r} ${-r} Z`;

/** An inked shape with a shadow side. Children (stripes, spots, windows) are clipped to the shape. */
export const Solid: React.FC<{
  d: string;
  fill: string;
  shade?: number;
  sw?: number;
  transform?: string;
  children?: React.ReactNode;
}> = ({ d, fill, shade = 14, sw = 9, transform, children }) => {
  const id = "solid" + React.useId().replace(/\W/g, "");
  return (
    <g transform={transform}>
      <clipPath id={id}>
        <path d={d} />
      </clipPath>
      <path d={d} fill={darken(fill)} />
      <g clipPath={`url(#${id})`}>
        <path d={d} fill={fill} transform={`translate(${-shade}, ${-shade})`} />
        {children}
      </g>
      <path d={d} fill="none" stroke={INK} strokeWidth={sw} strokeLinejoin="round" />
    </g>
  );
};

const Ink: React.FC<{ d: string; w?: number; c?: string; o?: number }> = ({ d, w = 9, c = INK, o = 1 }) => (
  <path d={d} fill="none" stroke={c} strokeWidth={w} strokeLinecap="round" strokeLinejoin="round" opacity={o} />
);

/** A limb or cable: a colored line with an ink outline. */
const Limb: React.FC<{ d: string; c: string; w?: number }> = ({ d, c, w = 22 }) => (
  <>
    <Ink d={d} w={w + 14} />
    <Ink d={d} w={w} c={c} />
  </>
);

const Flat: React.FC<{ d: string; c: string; o?: number }> = ({ d, c, o = 1 }) => <path d={d} fill={c} opacity={o} />;

const Place: React.FC<ArtProps & { children: React.ReactNode }> = ({
  x = 540, y = 760, scale = 1, rotate = 0, flip = false, children,
}) => (
  <g transform={`translate(${x}, ${y}) rotate(${rotate}) scale(${flip ? -scale : scale}, ${scale})`}>{children}</g>
);

const Eye: React.FC<{ x: number; y: number; r?: number; f?: number; look?: number }> = ({ x, y, r = 20, f = 0, look = 0.25 }) => {
  const open = f % 90 > 85 ? 0.12 : 1;
  return (
    <g transform={`translate(${x}, ${y}) scale(1, ${open})`}>
      <circle r={r} fill="#FFFFFF" stroke={INK} strokeWidth={r * 0.28} />
      <circle cx={r * look} r={r * 0.58} fill={INK} />
      <circle cx={r * look - r * 0.2} cy={-r * 0.25} r={r * 0.2} fill="#FFFFFF" />
    </g>
  );
};

const wave = (f: number, speed: number, size: number) => Math.sin(f * speed) * size;
const range = (n: number) => Array.from({ length: n }, (_, i) => i);
/** Stable pseudo-random number in 0..1 */
const rnd = (i: number) => {
  const v = Math.sin(i * 127.1 + 11.7) * 43758.5453;
  return v - Math.floor(v);
};

// ---------------------------------------------------------------- animals

/** Bee, side view facing right. wasp: slim wasp. sting={false}: stinger torn off. */
export const Bee: React.FC<ArtProps & { wasp?: boolean; sting?: boolean }> = ({ wasp = false, sting = true, f = 0, ...p }) => {
  const c = wasp ? "#FFD60A" : "#FDB827";
  const body = wasp
    ? "M -20 10 C -60 -50 -170 -70 -250 20 C -262 36 -262 44 -250 56 C -170 100 -60 70 -20 30 Z"
    : "M 0 -60 C -90 -130 -220 -90 -250 20 C -254 40 -250 52 -240 62 C -190 140 -60 130 0 80 Z";
  return (
    <Place {...p}>
      {sting ? <Solid d="M -236 18 L -318 44 L -236 62 Z" fill="#8D5524" sw={7} /> : null}
      {[[-10, 70, -40, 150, -70, 190], [40, 80, 40, 160, 20, 205], [85, 70, 110, 140, 105, 190]].map((l, i) => (
        <Ink key={i} d={`M ${l[0]} ${l[1]} Q ${l[2]} ${l[3]} ${l[4]} ${l[5] + wave(f + i * 4, 0.3, 5)}`} w={13} />
      ))}
      <Solid d={body} fill={c}>
        {[-215, -150, -85].map((sx) => (
          <path key={sx} d={`M ${sx} -140 q -34 150 0 300`} fill="none" stroke={INK} strokeWidth={32} />
        ))}
      </Solid>
      <Solid d={ellipse(50, 0, wasp ? 74 : 98, wasp ? 70 : 94)} fill={wasp ? "#3B2A1A" : "#E8962E"}>
        {wasp ? null : range(9).map((i) => <Ink key={i} d={`M ${-30 + i * 20} ${-50 + (i % 3) * 38} q 8 12 0 24`} w={6} c="#B96A12" />)}
      </Solid>
      {[[-52, 1], [-18, 0.82]].map(([a, k], i) => (
        <g key={i} transform={`translate(40, -72) rotate(${a + wave(f + i, 1.6, 12)}) scale(${k})`}>
          <path d="M 0 0 C -70 -70 -60 -230 10 -250 C 80 -230 70 -70 0 0 Z" fill="#D8F0FF" fillOpacity={0.85} stroke={INK} strokeWidth={9} />
          <Ink d="M 4 -20 Q 0 -130 12 -215 M 4 -80 Q 30 -120 38 -170" w={4} o={0.45} />
        </g>
      ))}
      <Ink d="M 190 -66 Q 210 -140 262 -150 M 160 -74 Q 160 -150 205 -172" w={10} />
      <circle cx={264} cy={-150} r={11} fill={INK} />
      <circle cx={208} cy={-173} r={11} fill={INK} />
      <Solid d={ellipse(170, 0, 80, 78)} fill={c} />
      <Eye x={192} y={-12} r={27} f={f} look={0.35} />
      <Ink d="M 188 42 q 22 14 42 -4" w={7} />
    </Place>
  );
};

/** Giant close-up of a stinger pointing down, 620 px tall: barbed (honeybee) or smooth (wasp). sac: venom sac on top, pulsing. */
export const Stinger: React.FC<ArtProps & { smooth?: boolean; sac?: boolean }> = ({ smooth = false, sac = true, f = 0, ...p }) => (
  <Place {...p}>
    {smooth ? null : range(5).map((i) => {
      const y = 20 + i * 50, w = 40 - i * 6;
      return (
        <g key={i}>
          <Solid d={`M ${w - 12} ${y + 26} L ${w + 40} ${y - 26} L ${w - 8} ${y - 8} Z`} fill="#A8662B" sw={7} />
          <Solid d={`M ${12 - w} ${y + 26} L ${-w - 40} ${y - 26} L ${8 - w} ${y - 8} Z`} fill="#A8662B" sw={7} />
        </g>
      );
    })}
    <Solid d="M -42 -110 L 42 -110 L 8 300 Q 0 322 -8 300 Z" fill="#C98237">
      <Flat d="M -24 -110 L -10 -110 L -4 260 Z" c="#F3C083" />
    </Solid>
    {sac ? (
      <g transform={`translate(0, -190) scale(${1 + wave(f, 0.35, 0.05)})`}>
        <Solid d="M 0 -130 C 110 -130 130 10 46 88 Q 0 120 -46 88 C -130 10 -110 -130 0 -130 Z" fill="#F4D35E">
          <Flat d={ellipse(-38, -60, 22, 34)} c="#FFF6C9" />
          <Ink d="M 50 -70 Q 84 -10 40 60 M -70 10 Q -40 40 -50 76" w={5} c="#C79A1B" />
        </Solid>
      </g>
    ) : null}
  </Place>
);

/** Ant, side view facing right, legs walking. */
export const Ant: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    {[-40, 0, 40].map((lx, i) => {
      const s = wave(f + i * 7, 0.35, 16);
      return (
        <g key={lx}>
          <Ink d={`M ${lx} 20 L ${lx * 2.4 - 20 + s} 80 L ${lx * 3 - 10 + s} 190`} w={15} />
          <Ink d={`M ${lx + 10} 20 L ${lx * 2.4 + 24 - s} 70 L ${lx * 3 + 30 - s} 190`} w={12} c="#5A1F12" />
        </g>
      );
    })}
    <Solid d={ellipse(-175, -20, 125, 95)} fill="#B5452C">
      <Ink d="M -215 -110 q -24 90 0 180 M -150 -120 q -22 100 0 200" w={7} c="#7C2A18" />
      <Flat d={ellipse(-205, -62, 34, 16)} c="#E58A6E" />
    </Solid>
    <Solid d={ellipse(-38, 0, 26, 26)} fill="#9C3822" />
    <Solid d={ellipse(40, 0, 66, 48)} fill="#B5452C" />
    <Ink d="M 200 -70 L 232 -150 L 292 -140 M 170 -76 L 182 -160 L 236 -182" w={11} />
    <Solid d="M 110 -20 C 110 -100 220 -110 250 -40 C 262 0 240 52 190 54 C 140 56 110 30 110 -20 Z" fill="#B5452C" />
    <Ink d="M 236 36 q 34 4 40 34 M 222 48 q 20 14 18 40" w={11} />
    <Eye x={200} y={-28} r={24} f={f} look={0.35} />
  </Place>
);

/** Cheetah running right, legs galloping. tired: standing and panting. */
export const Cheetah: React.FC<ArtProps & { tired?: boolean }> = ({ tired = false, f = 0, ...p }) => {
  const s = tired ? 0 : Math.sin(f * 0.45);
  const fur = "#F5B544";
  const leg = (x: number, a: number, far = false) => (
    <g transform={`translate(${x}, 40) rotate(${a})`}>
      <Limb d="M 0 0 Q 18 70 0 120 L 6 176 L 34 180" c={far ? "#C98A26" : fur} w={30} />
    </g>
  );
  return (
    <Place {...p}>
      <g transform={`rotate(${s * 4})`}>
        <Limb d={`M -210 -30 Q -300 ${-60 + s * 30} -350 ${-130 - s * 30}`} c={fur} w={24} />
        <Ink d={`M -338 ${-112 - s * 28} L -350 ${-130 - s * 30}`} w={30} />
        {leg(-150, tired ? 4 : -50 * s, true)}
        {leg(130, tired ? -4 : 50 * s, true)}
        <Solid d="M -240 -40 C -220 -110 -120 -92 -40 -86 C 60 -84 120 -120 180 -96 C 220 -60 210 40 150 66 C 80 84 20 30 -60 34 C -130 40 -180 80 -220 50 C -246 20 -250 -10 -240 -40 Z" fill={fur}>
          {range(26).map((i) => (
            <Flat key={i} d={ellipse(-220 + (i % 9) * 48 + (i > 8 ? 20 : 0), -66 + Math.floor(i / 9) * 36, 9, 7)} c={INK} />
          ))}
          <Flat d="M -80 60 Q 40 10 190 66 L 190 120 L -80 120 Z" c="#FFF1D0" />
        </Solid>
        {leg(-180, tired ? -3 : 50 * s)}
        {leg(150, tired ? 3 : -50 * s)}
        <g transform={`translate(${tired ? 210 : 226}, ${tired ? -70 : -110}) rotate(${tired ? 16 : 0})`}>
          <Solid d={ellipse(-22, -66, 22)} fill={fur} />
          <Solid d={ellipse(0, 0, 74, 66)} fill={fur}>
            {[[-40, -30], [-16, -44], [-52, 0], [8, -50]].map(([a, b], i) => <Flat key={i} d={ellipse(a, b, 6)} c={INK} />)}
          </Solid>
          <Solid d={ellipse(58, 20, 38, 28)} fill="#FFF1D0" shade={6} sw={8} />
          <Flat d={ellipse(88, 6, 13, 10)} c={INK} />
          <Eye x={24} y={-12} r={18} f={f} look={0.35} />
          <Ink d="M 30 8 Q 34 30 26 46" w={9} />
          {tired ? <Solid d={roundRect(50, 34, 22, 34 + wave(f, 0.5, 8), 10)} fill="#FF7A90" sw={6} shade={4} /> : <Ink d="M 50 34 q 20 8 36 -6" w={6} />}
        </g>
      </g>
    </Place>
  );
};

/** Blue whale, side view facing right, tail swinging. */
export const Whale: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    <g transform={`rotate(${wave(f, 0.07, 7)}, -200, 0)`}>
      <Solid d="M -215 -4 C -280 -20 -320 -80 -390 -96 C -372 -40 -350 -6 -330 8 C -356 30 -376 64 -384 110 C -320 96 -270 50 -215 40 Z" fill="#3C7FB8" />
    </g>
    <Solid d="M -240 10 C -180 -60 -60 -150 120 -140 C 270 -130 350 -60 350 10 C 350 90 240 140 100 130 C -60 120 -170 60 -240 30 Z" fill="#4A96D2">
      <Flat d="M 350 30 C 220 60 120 40 20 60 C -40 76 -60 110 -40 160 L 350 180 Z" c="#CFE6F5" />
      {range(7).map((i) => <Ink key={i} d={`M ${330 - i * 6} ${52 + i * 13} Q 180 ${76 + i * 14} ${40 + i * 8} ${74 + i * 12}`} w={4} c="#7FA9C6" />)}
      {range(14).map((i) => <Flat key={i} d={ellipse(-150 + rnd(i) * 360, -100 + rnd(i + 40) * 90, 7 + rnd(i + 9) * 7, 5)} c="#8CC4EC" o={0.7} />)}
    </Solid>
    <Ink d="M 346 20 C 260 52 200 40 160 22" w={8} />
    <Solid d="M 90 70 C 70 130 20 180 -40 196 C -30 140 0 90 40 62 Z" fill="#3C7FB8" />
    <Solid d="M -130 -74 q -40 -30 -66 -22 q 12 30 14 52 Z" fill="#3C7FB8" sw={8} />
    <Eye x={176} y={-8} r={17} f={f} />
  </Place>
);

/** Electric eel in S shape facing right. shock: lightning around its tail. */
export const Eel: React.FC<ArtProps & { shock?: boolean }> = ({ shock = false, f = 0, ...p }) => {
  const w = wave(f, 0.15, 18);
  const d = `M -310 ${60 + w} C -220 ${-90 - w} -120 ${130 + w} 0 30 C 80 -40 130 -50 200 -30`;
  return (
    <Place {...p}>
      <Ink d={d} w={106} />
      <Ink d={d} w={88} c="#5B6B3A" />
      <path d={d} transform="translate(0, 24)" fill="none" stroke="#E58F3C" strokeWidth={26} strokeLinecap="round" />
      <Ink d={d} w={5} c="#3C4826" />
      <Solid d="M 160 -84 C 240 -100 330 -60 336 -16 C 336 26 250 44 160 26 Z" fill="#5B6B3A">
        <Flat d="M 180 40 Q 280 10 340 -4 L 340 60 L 180 60 Z" c="#E58F3C" />
      </Solid>
      <Ink d="M 334 -14 Q 290 8 250 2" w={7} />
      <Eye x={262} y={-46} r={19} f={f} />
      <Solid d={`M 150 20 q -40 40 -10 64 q 36 -10 46 -58 Z`} fill="#7E8F55" sw={7} />
      {shock ? [-290, -190, -90].map((bx, i) => (
        <g key={bx} opacity={(f + i * 5) % 14 < 9 ? 1 : 0.15}>
          {[-1, 1].map((k) => (
            <path key={k} transform={`translate(${bx}, ${30 + k * 90}) scale(1, ${k})`} d="M 0 0 L 34 46 L 8 50 L 40 104 L -22 62 L 4 54 L -24 10 Z" fill="#FFE14D" stroke={INK} strokeWidth={7} strokeLinejoin="round" />
          ))}
        </g>
      )) : null}
    </Place>
  );
};

/** Chameleon on a branch facing right, curled tail. color: skin hex. */
export const Chameleon: React.FC<ArtProps & { color?: string }> = ({ color = "#5CC94B", f = 0, ...p }) => (
  <Place {...p}>
    <Limb d="M -330 172 Q 0 130 330 176" c="#8A5A33" w={36} />
    <Ink d="M -170 40 C -290 60 -330 -60 -240 -84 C -170 -96 -160 -10 -216 -14" w={50} />
    <Ink d="M -170 40 C -290 60 -330 -60 -240 -84 C -170 -96 -160 -10 -216 -14" w={34} c={color} />
    {[-90, 90].map((lx) => <Limb key={lx} d={`M ${lx} 50 L ${lx - 34} 100 L ${lx} 150`} c={darken(color, 0.85)} w={26} />)}
    <Solid d="M -190 50 C -170 -60 -60 -120 40 -104 C 110 -92 150 -50 150 0 C 140 70 40 96 -60 90 C -120 88 -170 80 -190 50 Z" fill={color}>
      {range(5).map((i) => <Ink key={i} d={`M ${-120 + i * 52} -120 q -26 100 0 210`} w={14} c={darken(color, 0.62)} o={0.55} />)}
      {range(12).map((i) => <Flat key={i} d={ellipse(-140 + rnd(i) * 260, -60 + rnd(i + 5) * 110, 7)} c="#FFF7B0" o={0.8} />)}
    </Solid>
    <Solid d="M 90 -30 C 84 -110 140 -190 176 -190 C 190 -140 290 -90 300 -30 C 300 10 220 40 150 30 C 110 24 92 0 90 -30 Z" fill={color} />
    <Ink d="M 298 -22 Q 240 8 180 -4" w={7} />
    <Solid d={ellipse(200, -62, 42)} fill={darken(color, 0.88)} sw={8} shade={8}>
      <Ink d={ellipse(200, -62, 29)} w={4} o={0.3} />
    </Solid>
    <g transform={`translate(${wave(f, 0.08, 10)}, 0)`}>
      <circle cx={208} cy={-62} r={16} fill={INK} />
      <circle cx={203} cy={-67} r={5} fill="#FFFFFF" />
    </g>
  </Place>
);

/** Tardigrade (water bear) with eight legs, facing right. tun: dried-up barrel form. */
export const Tardigrade: React.FC<ArtProps & { tun?: boolean }> = ({ tun = false, f = 0, ...p }) => tun ? (
  <Place {...p}>
    <Solid d="M -120 -90 C -60 -150 60 -150 120 -90 C 160 -30 160 50 120 110 C 60 160 -60 160 -120 110 C -160 50 -160 -30 -120 -90 Z" fill="#C79B6B">
      {range(5).map((i) => <Ink key={i} d={`M -170 ${-80 + i * 46} q 170 34 340 0`} w={10} c="#8C6239" />)}
    </Solid>
  </Place>
) : (
  <Place {...p}>
    {range(4).map((i) => (
      <g key={i} transform={`translate(${-190 + i * 118}, 84) rotate(${wave(f + i * 6, 0.25, 12)})`}>
        <Solid d="M -42 -20 C -46 50 -36 96 0 98 C 36 96 46 50 42 -20 Z" fill="#8FC7B5" />
        <Ink d="M -18 96 l -8 24 M 0 98 l 0 26 M 18 96 l 8 24" w={7} />
      </g>
    ))}
    <Solid d="M -280 20 C -290 -90 -180 -150 -40 -150 C 110 -150 210 -120 290 -50 C 330 -10 320 50 270 70 C 130 120 -120 130 -220 100 C -260 84 -280 60 -280 20 Z" fill="#A9DCCB">
      {[-170, -60, 55, 160].map((sx) => <Ink key={sx} d={`M ${sx} -170 q 34 140 0 300`} w={7} c="#6FA896" />)}
      <Flat d={ellipse(-90, -104, 90, 16)} c="#DDF6EE" />
    </Solid>
    <Solid d={ellipse(302, 14, 30, 36)} fill="#8FC7B5" sw={8} shade={6} />
    <Flat d={ellipse(310, 14, 11, 15)} c={INK} />
    <Eye x={236} y={-34} r={18} f={f} />
  </Place>
);

/** Deep-sea snailfish: pale, translucent, facing right. Any other fish: set color. */
export const Fish: React.FC<ArtProps & { color?: string }> = ({ color = "#F3C6D3", f = 0, ...p }) => (
  <Place {...p}>
    <g transform={`rotate(${wave(f, 0.25, 9)}, -60, 0)`}>
      <Solid d="M -40 -50 C -150 -40 -230 -20 -310 -46 C -290 -10 -290 20 -310 52 C -230 30 -150 50 -40 56 Z" fill={color}>
        {range(8).map((i) => <Ink key={i} d={`M ${-70 - i * 28} -46 l -20 46 l 20 46`} w={4} o={0.25} />)}
      </Solid>
    </g>
    <Solid d="M -90 -40 C -20 -120 130 -130 200 -50 C 226 -10 222 40 190 64 C 110 112 -30 100 -90 44 Z" fill={color}>
      <Flat d={ellipse(60, -66, 70, 16)} c="#FFFFFF" o={0.55} />
    </Solid>
    <Solid d={`M 50 20 q -70 ${40 + wave(f, 0.3, 12)} -90 90 q 80 6 120 -60 Z`} fill={color} sw={7} />
    <Eye x={146} y={-18} r={20} f={f} />
    <Ink d="M 214 20 q -26 24 -54 14" w={7} />
  </Place>
);

/** Crab, front view, waving its claws. */
export const Crab: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    {[-1, 1].map((k) => (
      <g key={k} transform={`scale(${k}, 1)`}>
        {range(3).map((i) => <Limb key={i} d={`M 110 ${40 + i * 18} L ${200 - i * 10} ${50 + i * 34} L ${236 - i * 18} ${120 + i * 30}`} c="#E4572E" w={16} />)}
        <g transform={`rotate(${wave(f, 0.15, 6)}, 120, 0)`}>
          <Limb d="M 120 0 Q 190 -10 200 -80" c="#E4572E" w={26} />
          <Solid d="M 200 -70 C 140 -120 150 -210 210 -230 L 206 -160 L 256 -216 C 290 -160 260 -90 200 -70 Z" fill="#F2673C" />
        </g>
        <Limb d="M 44 -60 L 50 -110" c="#E4572E" w={12} />
        <Eye x={50} y={-124} r={22} f={f} look={0} />
      </g>
    ))}
    <Solid d="M -160 10 C -150 -90 150 -90 160 10 C 150 100 -150 100 -160 10 Z" fill="#F2673C">
      <Flat d={ellipse(-60, -46, 46, 14)} c="#FFB199" />
    </Solid>
    <Ink d="M -34 36 q 34 26 68 0" w={8} />
  </Place>
);

// ---------------------------------------------------------------- people

/** Child with a yellow jacket, full body, front view. mood: happy | worried | surprised. wave: raises one hand. skin: hex. */
export const Person: React.FC<ArtProps & { mood?: "happy" | "worried" | "surprised"; wave?: boolean; skin?: string }> = ({ mood = "happy", wave: waving = false, skin = "#F2B78C", f = 0, ...p }) => (
  <Place {...p}>
    {[-1, 1].map((k) => (
      <g key={k}>
        <Limb d={`M ${k * 34} 130 L ${k * 38} 250`} c="#2F4B7C" w={42} />
        <Solid d={`M ${k * 38 - 32} 262 q 0 -26 32 -26 q 34 0 36 26 v 16 h -68 Z`} fill="#E4572E" sw={8} />
      </g>
    ))}
    <Limb d={waving ? `M 84 10 Q 150 0 ${166 + wave(f, 0.4, 14)} -90` : "M 84 10 Q 130 50 116 116"} c="#F2B705" w={36} />
    <Flat d={waving ? ellipse(168 + wave(f, 0.4, 14), -108, 24) : ellipse(114, 132, 24)} c={skin} />
    <Ink d={waving ? ellipse(168 + wave(f, 0.4, 14), -108, 24) : ellipse(114, 132, 24)} w={8} />
    <Limb d="M -84 10 Q -130 50 -116 116" c="#F2B705" w={36} />
    <Solid d={ellipse(-114, 132, 24)} fill={skin} sw={8} shade={5} />
    <Solid d="M -84 -20 Q 0 -44 84 -20 L 96 150 Q 0 172 -96 150 Z" fill="#FFCC1A">
      <Ink d="M 0 -40 V 170" w={7} />
      <Flat d={roundRect(-70, 80, 44, 40, 8) + roundRect(26, 80, 44, 40, 8)} c="#D9A400" />
    </Solid>
    <Solid d={ellipse(-112, -130, 20, 26) + ellipse(112, -130, 20, 26)} fill={skin} sw={8} shade={4} />
    <Solid d="M -112 -150 C -112 -250 112 -250 112 -150 C 116 -60 60 -22 0 -22 C -60 -22 -116 -60 -112 -150 Z" fill={skin} />
    <Solid d="M -124 -140 C -150 -280 -40 -310 20 -284 C 110 -290 146 -210 122 -140 C 104 -170 90 -190 76 -204 C 30 -176 -50 -180 -84 -202 C -100 -186 -112 -166 -124 -140 Z" fill="#4A2C1A" />
    <Eye x={-42} y={-124} r={mood === "surprised" ? 26 : 21} f={f} look={0} />
    <Eye x={42} y={-124} r={mood === "surprised" ? 26 : 21} f={f} look={0} />
    {mood === "worried" ? <Ink d="M -66 -162 L -24 -174 M 66 -162 L 24 -174" w={8} /> : <Ink d="M -62 -168 q 20 -12 38 -2 M 62 -168 q -20 -12 -38 -2" w={8} />}
    {mood === "happy" ? <Solid d="M -32 -74 Q 0 -62 32 -74 Q 24 -36 0 -36 Q -24 -36 -32 -74 Z" fill="#B3262E" sw={7} shade={4} />
      : mood === "surprised" ? <Solid d={ellipse(0, -60, 16, 20)} fill="#B3262E" sw={7} shade={4} />
      : <Ink d="M -26 -54 Q 0 -74 26 -54" w={8} />}
    <Flat d={ellipse(-74, -88, 17, 10) + ellipse(74, -88, 17, 10)} c="#F0826A" o={0.5} />
  </Place>
);

/** Floating astronaut, full body, front view. open: helmet visor open. mood: happy | worried. */
export const Astronaut: React.FC<ArtProps & { open?: boolean; mood?: "happy" | "worried" }> = ({ open = false, mood = "happy", f = 0, ...p }) => (
  <Place {...p}>
    <Solid d={roundRect(-128, -70, 256, 210, 40)} fill="#AEB9C7" />
    {[-1, 1].map((k) => (
      <g key={k}>
        <g transform={`rotate(${k * wave(f, 0.08, 7)}, ${k * 90}, -20)`}>
          <Limb d={`M ${k * 92} -10 Q ${k * 170} 10 ${k * 186} 84`} c="#F4F7FB" w={56} />
          <Solid d={ellipse(k * 190, 108, 34)} fill="#F2673C" sw={8} />
        </g>
        <Limb d={`M ${k * 46} 130 Q ${k * 56} 190 ${k * 60} 236`} c="#F4F7FB" w={64} />
        <Solid d={roundRect(k * 62 - 46, 232, 92, 50, 22)} fill="#F2673C" sw={8} />
      </g>
    ))}
    <Solid d={roundRect(-98, -50, 196, 210, 50)} fill="#F4F7FB">
      <Flat d={roundRect(-50, 20, 100, 64, 12)} c="#8FA1B5" />
      <circle cx={-24} cy={52} r={11} fill="#FF4D4F" /><circle cx={6} cy={52} r={11} fill="#FFE14D" /><circle cx={34} cy={52} r={9} fill="#2ECC71" />
    </Solid>
    <Solid d={ellipse(0, -150, 134, 126)} fill="#F4F7FB" />
    <Solid d={roundRect(-98, -226, 196, 146, 66)} fill={open ? "#F2B78C" : "#21406B"} shade={open ? 8 : 18}>
      {open ? null : <Flat d="M -70 -206 L -20 -226 L -66 -96 L -98 -120 Z" c="#7FB2E5" o={0.6} />}
    </Solid>
    {open ? (
      <>
        <Ink d="M -110 -236 Q 0 -300 110 -236" w={34} />
        <Ink d="M -110 -236 Q 0 -300 110 -236" w={18} c="#7FB2E5" />
        <Eye x={-38} y={-160} r={22} f={f} look={0} /><Eye x={38} y={-160} r={22} f={f} look={0} />
        {mood === "worried" ? <Ink d="M -60 -196 L -22 -206 M 60 -196 L 22 -206 M -22 -104 Q 0 -122 22 -104" w={8} /> : <Ink d="M -24 -116 Q 0 -94 24 -116" w={8} />}
      </>
    ) : null}
  </Place>
);

// ---------------------------------------------------------------- planets and space

const PLANETS = {
  earth: ["#3A9BDC", "#5DBB4F"], moon: ["#D5D9E0", "#A9B0BC"], mars: ["#D9633B", "#A8452A"],
  venus: ["#EBC06B", "#CF9440"], saturn: ["#E8CB8B", "#C9A35B"], sun: ["#FFC93C", "#FF9F1C"],
} as const;

/** Planet, 500 px wide, slowly turning. kind: earth | moon | mars | venus | saturn (with rings) | sun. face: eyes and mouth. rings: 0..1 ring opacity. */
export const Planet: React.FC<ArtProps & { kind: "earth" | "moon" | "mars" | "venus" | "saturn" | "sun"; face?: "happy" | "worried"; rings?: number }> = ({ kind, face, rings = 1, f = 0, ...p }) => {
  const [a, b] = PLANETS[kind];
  const t = (f * 0.8) % 560;
  const ring = (half: 0 | 1) => (
    <g opacity={rings} transform="rotate(-16)">
      {[[400, 96, 46, "#D9BE84"], [330, 78, 22, "#F3E3B8"]].map(([rx, ry, w, c]) => (
        <g key={String(rx)}>
          <path d={`M ${-rx} 0 A ${rx} ${ry} 0 0 ${half} ${rx} 0`} fill="none" stroke={INK} strokeWidth={Number(w) + 14} />
          <path d={`M ${-rx} 0 A ${rx} ${ry} 0 0 ${half} ${rx} 0`} fill="none" stroke={String(c)} strokeWidth={Number(w)} />
        </g>
      ))}
    </g>
  );
  return (
    <Place {...p}>
      {kind === "sun" ? range(12).map((i) => (
        <path key={i} transform={`rotate(${i * 30 + f * 0.5})`} d="M -36 -274 L 0 -350 L 36 -274 Z" fill="#FFB020" stroke={INK} strokeWidth={9} strokeLinejoin="round" />
      )) : null}
      {kind === "saturn" ? ring(1) : null}
      <Solid d={ellipse(0, 0, 250)} fill={a} shade={34} sw={10}>
        {kind === "earth" ? [0, -560].map((o) => (
          <g key={o} transform={`translate(${t + o}, 0)`} fill={b} stroke={darken(b)} strokeWidth={5}>
            <path d="M -200 -150 C -150 -210 -60 -190 -40 -140 C -60 -90 -110 -90 -120 -50 C -90 -20 -50 20 -70 80 C -90 140 -130 170 -140 110 C -150 50 -200 0 -210 -60 Z" />
            <path d="M 60 -130 C 120 -190 220 -170 240 -110 C 250 -60 200 -50 180 -20 C 210 40 190 110 140 150 C 100 120 110 60 80 20 C 30 -10 20 -80 60 -130 Z" />
          </g>
        )) : null}
        {kind === "earth" ? <path d="M -250 -236 Q 0 -180 250 -236 V -260 H -250 Z M -250 236 Q 0 196 250 236 V 260 H -250 Z" fill="#FFFFFF" /> : null}
        {kind === "moon" || kind === "mars" ? [[-90, -90, 52], [80, -130, 30], [110, 40, 60], [-40, 110, 40], [-160, 40, 26], [10, -20, 22], [40, 180, 26]].map(([cx, cy, r], i) => (
          <g key={i}><circle cx={cx} cy={cy} r={r} fill={b} /><path d={`M ${cx - r} ${cy} a ${r} ${r} 0 0 1 ${2 * r} 0`} fill="none" stroke={darken(b)} strokeWidth={7} /></g>
        )) : null}
        {kind === "mars" ? <Flat d="M -120 -250 Q 0 -190 120 -250 Z" c="#FFFFFF" /> : null}
        {kind === "venus" || kind === "saturn" ? [-170, -90, -10, 70, 150].map((y, i) => (
          <path key={y} d={`M -260 ${y} q 130 ${i % 2 ? 44 : -44} 260 0 t 260 0`} fill="none" stroke={b} strokeWidth={i % 2 ? 20 : 34} opacity={0.8} />
        )) : null}
        {kind === "sun" ? <Flat d={ellipse(-60, -70, 120, 110)} c="#FFE27A" o={0.6} /> : null}
      </Solid>
      {face ? (
        <>
          <Eye x={-66} y={-20} r={34} f={f} look={0.15} /><Eye x={66} y={-20} r={34} f={f} look={0.15} />
          {face === "happy" ? <Ink d="M -46 56 Q 0 104 46 56" w={12} /> : <Ink d="M -46 86 Q 0 44 46 86 M -104 -70 L -44 -86 M 104 -70 L 44 -86" w={12} />}
        </>
      ) : null}
      {kind === "saturn" ? ring(0) : null}
    </Place>
  );
};

/** Irregular cratered asteroid, 420 px wide. cracked: split by an impact. */
export const Asteroid: React.FC<ArtProps & { cracked?: boolean }> = ({ cracked = false, f: _f, ...p }) => (
  <Place {...p}>
    <Solid d="M -200 -30 C -210 -120 -120 -170 -40 -160 C 40 -190 150 -150 180 -70 C 230 -10 200 90 130 130 C 60 180 -60 170 -120 130 C -190 100 -190 40 -200 -30 Z" fill="#9A8C7E" shade={28}>
      {[[-90, -60, 44], [60, -90, 30], [90, 40, 48], [-50, 80, 34], [0, -10, 18], [-150, 30, 18]].map(([cx, cy, r], i) => (
        <g key={i}><circle cx={cx} cy={cy} r={r} fill="#7B6E62" /><path d={`M ${cx - r} ${cy} a ${r} ${r} 0 0 1 ${2 * r} 0`} fill="none" stroke="#54493F" strokeWidth={7} /></g>
      ))}
    </Solid>
    {cracked ? <Ink d="M -198 -40 L -130 -20 L -100 -60 L -40 0 L 20 -30 L 60 20 M -100 -60 L -80 -110 M -40 0 L -60 60" w={9} /> : null}
  </Place>
);

/** Satellite or space probe with solar panels and dish. */
export const Satellite: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    <Ink d="M -300 0 H 300" w={18} />
    {[-1, 1].map((k) => (
      <Solid key={k} d={roundRect(k > 0 ? 116 : -316, -76, 200, 152, 10)} fill="#2F6FD0">
        {[1, 2, 3].map((i) => <Ink key={i} d={`M ${(k > 0 ? 116 : -316) + i * 50} -80 V 80`} w={5} c="#A9CBFF" />)}
        <Ink d={`M ${k > 0 ? 110 : -320} 0 h 210`} w={5} c="#A9CBFF" />
      </Solid>
    ))}
    <Solid d={roundRect(-76, -96, 152, 192, 18)} fill="#F2C14E"><Ink d="M -80 -20 H 80 M -80 40 H 80" w={6} c="#B98A1E" /></Solid>
    <Limb d="M 0 96 V 126" c="#C9D3DF" w={12} />
    <Solid d="M -84 126 Q 0 226 84 126 Z" fill="#E8EEF5" />
    <Ink d="M 0 150 V 206" w={9} /><circle cx={0} cy={212} r={12} fill={f % 30 < 15 ? "#FF4D4F" : "#7A1F20"} stroke={INK} strokeWidth={6} />
  </Place>
);

/** Rocket pointing up, 620 px tall. lit: engine flame. */
export const Rocket: React.FC<ArtProps & { lit?: boolean }> = ({ lit = true, f = 0, ...p }) => (
  <Place {...p}>
    {lit ? <g transform={`translate(0, 190) scale(1, ${1 + wave(f, 1.3, 0.14)})`}>
      <path d="M -56 0 C -80 70 -20 110 0 180 C 20 110 80 70 56 0 Z" fill="#FF7A1A" stroke={INK} strokeWidth={9} />
      <path d="M -28 0 C -36 44 -8 66 0 104 C 8 66 36 44 28 0 Z" fill="#FFE14D" />
    </g> : null}
    <Solid d="M -88 40 C -170 90 -176 160 -166 214 L -74 160 Z M 88 40 C 170 90 176 160 166 214 L 74 160 Z" fill="#E4572E" />
    <Solid d="M -60 160 H 60 L 46 200 H -46 Z" fill="#5B6675" />
    <Solid d="M 0 -310 C 90 -220 116 -90 92 60 L 76 166 H -76 L -92 60 C -116 -90 -90 -220 0 -310 Z" fill="#F4F7FB" shade={24}>
      <Flat d="M -120 -190 H 120 V -330 H -120 Z" c="#E4572E" /><Ink d="M -120 -190 H 120 M -120 90 H 120" w={8} />
    </Solid>
    <Solid d={ellipse(0, -76, 46)} fill="#7FC4F2"><Flat d={ellipse(-16, -94, 14)} c="#FFFFFF" o={0.8} /></Solid>
  </Place>
);

// ---------------------------------------------------------------- machines and things

/** Airliner, side view facing right. color: fuselage hex (black paint: "#2B2F38"). */
export const Airplane: React.FC<ArtProps & { color?: string }> = ({ color = "#F4F7FB", f: _f, ...p }) => (
  <Place {...p}>
    <Solid d="M -280 -30 L -350 -170 L -286 -170 L -190 -40 Z" fill="#2F6FD0" />
    <Solid d="M 40 -20 L -40 -120 L 10 -120 L 130 -20 Z" fill="#AEB9C7" sw={8} />
    <Solid d="M -350 -30 C -250 -70 -100 -70 200 -70 C 290 -66 350 -30 352 6 C 350 40 280 62 180 62 L -160 62 C -250 54 -320 20 -350 -30 Z" fill={color}>
      {range(11).map((i) => <path key={i} d={roundRect(-200 + i * 38, -28, 20, 28, 8)} fill="#9BD3F7" stroke={INK} strokeWidth={4} />)}
      <Ink d="M -340 30 H 360" w={9} c="#2F6FD0" />
    </Solid>
    <Solid d="M 262 -44 C 300 -36 326 -18 334 -2 H 262 Z" fill="#9BD3F7" sw={7} shade={5} />
    <Solid d="M 90 24 L -120 150 L -50 150 L 200 30 Z" fill="#C9D3DF" />
    <Solid d={roundRect(20, 84, 116, 50, 24)} fill="#E8EEF5" sw={8} />
    <Solid d="M -270 -16 L -350 30 L -300 30 L -200 -10 Z" fill="#C9D3DF" sw={8} />
  </Place>
);

/** Red sports car, side view facing right, wheels turning. */
export const Car: React.FC<ArtProps & { color?: string }> = ({ color = "#E63946", f = 0, ...p }) => (
  <Place {...p}>
    <Solid d="M -300 40 C -310 -10 -280 -36 -220 -44 C -150 -110 -60 -130 20 -124 C 90 -116 130 -80 170 -44 C 240 -36 310 -20 318 30 C 320 62 300 70 280 70 H -270 C -294 70 -300 60 -300 40 Z" fill={color} shade={18}>
      <Ink d="M -30 -40 V 70 M -310 20 H 330" w={6} o={0.5} />
    </Solid>
    <Solid d="M -180 -46 C -120 -96 -70 -106 -24 -106 V -46 Z M 0 -106 C 60 -104 96 -80 132 -46 H 0 Z" fill="#9BD3F7" sw={8} shade={8} />
    <Solid d={ellipse(290, 2, 20, 13)} fill="#FFE14D" sw={6} shade={3} />
    {[-180, 190].map((cx) => (
      <g key={cx} transform={`translate(${cx}, 70) rotate(${f * 24})`}>
        <circle r={62} fill="#2B2F38" stroke={INK} strokeWidth={9} /><circle r={32} fill="#D5DCE5" stroke={INK} strokeWidth={7} />
        <Ink d="M -28 0 H 28 M 0 -28 V 28" w={9} />
      </g>
    ))}
  </Place>
);

/** Sleek maglev train facing right, hovering above its guideway (guideway included, 1400 px long). lift: 0..1. */
export const Maglev: React.FC<ArtProps & { lift?: number }> = ({ lift = 1, f = 0, ...p }) => (
  <Place {...p}>
    <Solid d={roundRect(-700, 120, 1400, 90, 8)} fill="#AEB9C7">{range(20).map((i) => <path key={i} d={roundRect(-690 + i * 70, 138, 46, 26, 6)} fill={(i + Math.floor(f / 4)) % 2 ? "#38BDF8" : "#FF4D4F"} />)}</Solid>
    {lift > 0.05 ? <Ink d="M -660 110 H 250" w={12} c="#7DE3FF" o={0.5 + wave(f, 0.5, 0.3)} /> : null}
    <g transform={`translate(0, ${-22 * lift + wave(f, 0.3, 2)})`}>
      <Solid d="M -720 -110 H -40 C 120 -106 260 -20 356 84 C 360 104 340 112 320 112 H -720 Z" fill="#F4F7FB" shade={22}>
        <Flat d="M -720 40 H 320 L 350 76 H -720 Z" c="#2F6FD0" />
        {range(9).map((i) => <path key={i} d={roundRect(-690 + i * 74, -64, 46, 46, 12)} fill="#21406B" stroke={INK} strokeWidth={5} />)}
      </Solid>
      <Solid d="M 20 -78 C 80 -62 130 -32 168 0 H 40 Z" fill="#21406B" sw={8} />
    </g>
  </Place>
);

/** Submarine facing right. tanks: 0..1 water level in the visible ballast tanks. */
export const Submarine: React.FC<ArtProps & { tanks?: number }> = ({ tanks = 0, f = 0, ...p }) => (
  <Place {...p}>
    <g transform={`translate(-336, 20) scale(1, ${Math.cos(f * 0.5)})`}><Solid d="M 0 0 C -30 -40 -20 -90 0 -96 C 20 -90 14 -40 0 0 C 30 40 20 90 0 96 C -20 90 -14 40 0 0 Z" fill="#C98B2B" sw={8} /></g>
    <Limb d="M 50 -150 V -214 H 96" c="#5B6675" w={16} />
    <Solid d="M -60 -90 L -40 -170 H 90 L 110 -90 Z" fill="#E0A81E" />
    <Solid d="M -320 20 C -300 -60 -180 -106 -40 -106 H 140 C 260 -106 340 -50 340 16 C 340 90 260 132 140 132 H -40 C -180 132 -300 100 -320 20 Z" fill="#FFC933" shade={24}>
      <Ink d="M -330 96 H 340" w={6} o={0.4} />
    </Solid>
    {[-170, 60].map((tx) => (
      <Solid key={tx} d={roundRect(tx, 30, 150, 74, 20)} fill="#E8EEF5" sw={7} shade={5}>
        <rect x={tx} y={104 - 74 * tanks} width={150} height={90} fill="#2F8FD8" />
      </Solid>
    ))}
    {[-120, 20, 160].map((cx) => <Solid key={cx} d={ellipse(cx, -36, 34)} fill="#9BD3F7"><Flat d={ellipse(cx - 10, -48, 10)} c="#FFFFFF" /></Solid>)}
  </Place>
);

/** Ship with a crane that lowers a cable into the sea, facing right. */
export const Ship: React.FC<ArtProps & { cable?: boolean }> = ({ cable = false, f = 0, ...p }) => (
  <Place {...p}>
    <g transform={`rotate(${wave(f, 0.06, 2)})`}>
      {cable ? <Limb d="M -290 -130 V 420" c="#F2B705" w={10} /> : null}
      <Limb d="M -190 10 L -290 -130" c="#F2673C" w={18} />
      <Solid d={roundRect(40, -170, 150, 170, 12)} fill="#F4F7FB">{[0, 1].map((r) => range(3).map((i) => <path key={`${r}${i}`} d={roundRect(58 + i * 42, -148 + r * 62, 28, 32, 6)} fill="#7FC4F2" stroke={INK} strokeWidth={5} />))}</Solid>
      <Solid d={roundRect(-50, -120, 62, 120, 8)} fill="#E4572E" />
      <Solid d="M -330 0 H 340 C 320 80 290 120 250 140 H -250 C -300 120 -320 70 -330 0 Z" fill="#2F4B7C" shade={22}><Flat d="M -340 90 H 340 V 160 H -340 Z" c="#B5343C" /></Solid>
    </g>
  </Place>
);

/** Close-up of an undersea fiber cable with its layers peeled, light pulses running to the right. */
export const FiberCable: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    {[-34, 0, 34].map((cy, i) => (
      <g key={cy}><Limb d={`M 100 ${cy * 0.5} C 200 ${cy * 0.6} 260 ${cy * 1.8} 380 ${cy * 2.6}`} c="#BFF3FF" w={12} />
        <circle r={13} fill="#FFE14D" stroke={INK} strokeWidth={4} cx={110 + ((f * 9 + i * 90) % 270)} cy={cy * (0.5 + (((f * 9 + i * 90) % 270) / 270) * 2.1)} /></g>
    ))}
    <Solid d={roundRect(-60, -46, 200, 92, 18)} fill="#D98A3D" />
    <Solid d={roundRect(-180, -74, 200, 148, 22)} fill="#B8C4D1">{range(7).map((i) => <Ink key={i} d={`M ${-190 + i * 34} 80 L ${-160 + i * 34} -80`} w={7} c="#7C8998" />)}</Solid>
    <Solid d={roundRect(-460, -104, 340, 208, 26)} fill="#2B3340"><Flat d={roundRect(-460, -72, 320, 26, 10)} c="#55627A" /></Solid>
  </Place>
);

/** Skyscraper, 1000 px tall, base at y + 500. ball: cutaway top with a swinging golden damper. sway: degrees. */
export const Skyscraper: React.FC<ArtProps & { ball?: boolean; sway?: number }> = ({ ball = false, sway = 0, f = 0, ...p }) => {
  const a = wave(f, 0.1, sway);
  return (
    <Place {...p}>
      <g transform={`rotate(${a}, 0, 500)`}>
        <Limb d="M 0 -440 V -540" c="#C9D3DF" w={12} />
        {range(7).map((i) => (
          <Solid key={i} d={`M ${-120 - i * 5} ${-440 + i * 134} H ${120 + i * 5} L ${104 + i * 5} ${-306 + i * 134} H ${-104 - i * 5} Z`} fill={i % 2 ? "#3E8E8B" : "#4BA8A3"} shade={18}>
            {ball && i === 0 ? <rect x={-96} y={-424} width={192} height={130} fill="#102A3A" /> : range(5).map((k) => <path key={k} d={roundRect(-92 + k * 39, -410 + i * 134, 24, 72, 5)} fill={(i * 5 + k) % 4 ? "#BFEFEA" : "#FFE48A"} />)}
          </Solid>
        ))}
        {ball ? <g transform={`rotate(${-a * 5}, 0, -424)`}><Ink d="M -26 -424 L -18 -376 M 26 -424 L 18 -376" w={6} c="#FFFFFF" /><Solid d={ellipse(0, -344, 44)} fill="#F2B705" sw={7} shade={9} /></g> : null}
      </g>
    </Place>
  );
};

/** Nuclear cooling tower with white steam, 560 px tall. */
export const CoolingTower: React.FC<ArtProps> = ({ f = 0, ...p }) => (
  <Place {...p}>
    {range(7).map((i) => { const t = ((f * 0.012 + i / 7) % 1); return <circle key={i} cx={wave(i * 9, 1, 46) + t * 90} cy={-240 - t * 330} r={56 + t * 70} fill="#FFFFFF" opacity={0.95 * (1 - t)} />; })}
    <Solid d="M -150 -260 C -130 -80 -160 80 -230 280 H 230 C 160 80 130 -80 150 -260 Z" fill="#D5DCE5" shade={34}>{range(6).map((i) => <Ink key={i} d={`M -240 ${-170 + i * 74} q 240 26 480 0`} w={5} c="#9AA7B6" />)}<Flat d="M -240 -212 H 240 V -176 H -240 Z" c="#E4572E" /></Solid>
    <Solid d={ellipse(0, -260, 150, 30)} fill="#8C99A8" />
  </Place>
);

/** Microwave oven with a cutaway front, glowing waves inside. Food on its turntable: x - 75, y + 50, scale 0.7. on: running. */
export const Microwave: React.FC<ArtProps & { on?: boolean }> = ({ on = true, f = 0, ...p }) => (
  <Place {...p}>
    <Solid d={roundRect(-380, -250, 760, 480, 36)} fill="#D5DCE5" shade={20} sw={11} />
    <Solid d={roundRect(-340, -206, 530, 392, 22)} fill={on ? "#FFE9A8" : "#59677A"} shade={0} />
    {on ? range(4).map((i) => <Ink key={i} d={`M ${-320 + ((f * 4 + i * 30) % 30)} ${-150 + i * 70} ${"q 21 -34 42 0 t 42 0 ".repeat(5)}`} w={9} c="#FF8A3D" o={0.55} />) : null}
    <Solid d={ellipse(-75, 150, 200, 22)} fill="#BFE3F2" sw={7} shade={5} />
    <Solid d={roundRect(222, -196, 128, 62, 12)} fill="#12261B" sw={7} shade={0} /><Ink d="M 246 -165 h 22 M 286 -165 h 40" w={12} c="#5CFF9D" />
    {range(6).map((i) => <circle key={i} cx={252 + (i % 2) * 66} cy={-88 + Math.floor(i / 2) * 62} r={20} fill="#F4F7FB" stroke={INK} strokeWidth={6} />)}
    <Solid d={roundRect(226, 112, 120, 56, 16)} fill="#E4572E" sw={8} />
  </Place>
);

/** Bowl of soup, cutaway. rim / center: hex colors of the soup at the edge and in the middle (hot "#FF5A36", cold "#7FC4F2"). */
export const SoupBowl: React.FC<ArtProps & { rim?: string; center?: string }> = ({ rim = "#FF5A36", center = "#FF5A36", f = 0, ...p }) => (
  <Place {...p}>
    {[-130, 130].map((sx, i) => rim === "#7FC4F2" ? null : <Ink key={sx} d={`M ${sx} -90 q ${24 + wave(f + i * 9, 0.2, 10)} -34 0 -66 t 0 -66`} w={11} c="#FFFFFF" o={0.85} />)}
    <Solid d="M -220 -50 H 220 C 214 60 130 120 70 124 H -70 C -130 120 -214 60 -220 -50 Z" fill="#F4F7FB" shade={20}><Flat d="M -230 -10 H 230 V 14 H -230 Z" c="#2F6FD0" /></Solid>
    <Solid d={ellipse(0, -50, 220, 54)} fill="#E8EEF5" />
    <Solid d={ellipse(0, -46, 190, 40)} fill={rim} sw={6} shade={0}><Flat d={ellipse(0, -46, 104, 22)} c={center} /></Solid>
    {[-150, -126, 140, 120].map((bx, i) => <circle key={bx} cx={bx} cy={-44 + (i % 2) * 12 - ((f + i * 5) % 12)} r={9} fill="#FFFFFF" opacity={rim === "#7FC4F2" ? 0 : 0.7} />)}
  </Place>
);

/** Smartphone, front view, 560 px tall, showing a battery. level: 0..100 (drawn as fill, no text). charging: bolt and cable. mood: face on screen. */
export const Phone: React.FC<ArtProps & { level?: number; charging?: boolean; mood?: "happy" | "worried" }> = ({ level = 100, charging = false, mood = "happy", f = 0, ...p }) => (
  <Place {...p}>
    {charging ? <Limb d="M 0 290 C 0 380 160 340 240 420" c="#F4F7FB" w={18} /> : null}
    <Solid d={roundRect(-145, -285, 290, 570, 44)} fill="#3B4454" sw={11} />
    <Solid d={roundRect(-122, -258, 244, 516, 26)} fill="#0E2A47" sw={6} shade={0} />
    <circle cx={0} cy={-236} r={8} fill="#55627A" />
    <Solid d={roundRect(-34, -188, 68, 24, 8)} fill="#C9D3DF" sw={7} shade={4} />
    <Solid d={roundRect(-84, -168, 168, 250, 24)} fill="#DDE5EE" sw={8} shade={0}><rect x={-84} y={82 - 2.5 * level} width={168} height={2.5 * level} fill={level < 21 ? "#FF4D4F" : level < 50 ? "#FFC933" : "#2ECC71"} /></Solid>
    {charging ? <path d="M 16 -130 L -40 -34 H -4 L -16 46 L 42 -60 H 6 Z" fill="#FFE14D" stroke={INK} strokeWidth={8} strokeLinejoin="round" opacity={0.75 + wave(f, 0.3, 0.25)} /> : null}
    <Eye x={-44} y={142} r={20} f={f} look={0} /><Eye x={44} y={142} r={20} f={f} look={0} />
    <Ink d={mood === "happy" ? "M -26 186 Q 0 210 26 186" : "M -26 204 Q 0 180 26 204"} w={9} c="#FFFFFF" />
  </Place>
);

/** Round wall clock. hours: time shown, may be fractional (e.g. 23.5) and animated. */
export const Clock: React.FC<ArtProps & { hours?: number }> = ({ hours = 10, f: _f, ...p }) => (
  <Place {...p}>
    <Solid d={ellipse(0, 0, 190)} fill="#E4572E" sw={11} /><Solid d={ellipse(0, 0, 152)} fill="#FFFDF5" sw={8} shade={8} />
    {range(12).map((i) => <g key={i} transform={`rotate(${i * 30})`}><Ink d={`M 0 -130 v ${i % 3 ? 12 : 26}`} w={i % 3 ? 7 : 12} /></g>)}
    <g transform={`rotate(${hours * 30})`}><Ink d="M 0 16 V -76" w={17} /></g><g transform={`rotate(${hours * 360})`}><Ink d="M 0 20 V -112" w={10} c="#2F6FD0" /></g>
    <circle r={14} fill={INK} />
  </Place>
);

/** Watermelon; smashed: burst on the ground. */
export const Watermelon: React.FC<ArtProps & { smashed?: boolean }> = ({ smashed = false, f: _f, ...p }) => smashed ? (
  <Place {...p}>
    <Flat d="M -290 70 C -240 20 -100 50 0 30 C 120 50 250 10 300 70 C 240 124 -220 130 -290 70 Z" c="#E8394D" o={0.75} />
    {[[-130, 20, -34], [120, 10, 30], [0, -30, 4]].map(([cx, cy, r], i) => <g key={i} transform={`translate(${cx}, ${cy}) rotate(${r})`}><Solid d="M -110 0 A 110 100 0 0 0 110 0 L 40 -24 L 0 6 L -50 -26 Z" fill="#2E8B45"><Flat d="M -92 -2 A 92 80 0 0 0 92 -2 L 40 -30 L 0 0 L -50 -32 Z" c="#FF5A6A" />{[-44, 0, 40].map((sx) => <Flat key={sx} d={ellipse(sx, 34, 6, 10)} c={INK} />)}</Solid></g>)}
    {range(9).map((i) => <circle key={i} cx={-280 + i * 70} cy={-60 - rnd(i) * 90} r={8 + rnd(i + 4) * 10} fill="#FF5A6A" stroke={INK} strokeWidth={5} />)}
  </Place>
) : (
  <Place {...p}>
    <Solid d={ellipse(0, 0, 190, 160)} fill="#4DB35E" shade={24}>{range(6).map((i) => <path key={i} d={`M ${-170 + i * 66} -170 q ${i < 3 ? -24 : 24} 40 0 84 t 0 84 t 0 84 t 0 84`} fill="none" stroke="#1F6B33" strokeWidth={24} />)}</Solid>
    <Ink d="M 0 -160 q 6 -34 36 -40" w={14} />
  </Place>
);

/** Tied black garbage bag. */
export const TrashBag: React.FC<ArtProps> = ({ f: _f, ...p }) => (
  <Place {...p}>
    <Solid d="M -40 -130 L -70 -190 L -14 -166 L 20 -200 L 30 -160 L 80 -180 L 42 -130 Z" fill="#3B4454" />
    <Solid d="M -44 -132 C -150 -90 -210 40 -170 130 C -120 170 120 170 170 130 C 210 40 150 -90 44 -132 Z" fill="#3B4454" shade={28}><Ink d="M -90 -40 Q -130 30 -110 90 M 60 -70 Q 110 0 96 80 M -10 -90 Q -20 -20 10 30" w={8} c="#6B7890" /></Solid>
    <Ink d="M -46 -132 Q 0 -112 46 -132" w={18} c="#E4572E" />
  </Place>
);

/** Snowy mountain, 900 px wide, 640 px tall. */
export const Mountain: React.FC<ArtProps> = ({ f: _f, ...p }) => (
  <Place {...p}>
    <Solid d="M -450 320 L -250 40 L -190 90 L 0 -320 L 130 -60 L 190 -110 L 450 320 Z" fill="#7C8CA3" shade={40} sw={11}>
      <path d="M 0 -330 L -150 20 L -84 -40 L -40 30 L 20 -60 L 70 10 L 150 -20 Z M 190 -120 L 120 20 L 190 -20 L 250 30 L 270 0 Z M -250 30 L -330 170 L -260 120 L -210 170 L -180 90 Z" fill="#FFFFFF" />
    </Solid>
  </Place>
);

// ---------------------------------------------------------------- effects

/** Comic explosion burst, 500 px. p: 0..1 growth. */
export const Burst: React.FC<ArtProps & { p?: number }> = ({ p: grow = 1, f = 0, scale = 1, ...rest }) => (
  <Place {...rest} scale={scale * grow}>
    {[[250, "#FF5A36"], [180, "#FFB020"], [104, "#FFF3B0"]].map(([r, c], k) => (
      <path key={k} transform={`rotate(${wave(f + k * 4, 0.6, 4)})`} d={range(24).map((i) => { const q = Number(r) * (i % 2 ? 0.66 : 0.86 + rnd(i) * 0.24); return `${i ? "L" : "M"} ${q * Math.cos(i * 0.2618)} ${q * Math.sin(i * 0.2618)}`; }).join(" ") + " Z"} fill={String(c)} stroke={INK} strokeWidth={k ? 0 : 10} strokeLinejoin="round" />
    ))}
  </Place>
);

/** Rising steam or smoke puffs from a point, 400 px high. color: hex. */
export const Steam: React.FC<ArtProps & { color?: string }> = ({ color = "#FFFFFF", f = 0, ...p }) => (
  <Place {...p}>{range(9).map((i) => { const t = (f * 0.016 + i / 9) % 1; return <circle key={i} cx={wave(f + i * 14, 0.06, 30) * (0.4 + t)} cy={-t * 400} r={26 + t * 60} fill={color} opacity={0.85 * (1 - t)} />; })}</Place>
);

/** Expanding sound or signal rings from a point. color: hex. */
export const Waves: React.FC<ArtProps & { color?: string }> = ({ color = "#FFE14D", f = 0, ...p }) => (
  <Place {...p}>{range(4).map((i) => { const t = (f * 0.014 + i / 4) % 1; return <circle key={i} r={40 + t * 400} fill="none" stroke={color} strokeWidth={16 * (1 - t) + 3} opacity={1 - t} />; })}</Place>
);

/** Horizontal speed lines streaming left across the whole frame. */
export const SpeedLines: React.FC<{ f?: number; color?: string }> = ({ f = 0, color = "#FFFFFF" }) => (
  <>{range(16).map((i) => { const x = ((((rnd(i) * 1500 - f * (46 + rnd(i + 3) * 30)) % 1500) + 1500) % 1500) - 300; return <Ink key={i} d={`M ${x} ${340 + rnd(i + 20) * 840} h ${120 + rnd(i + 9) * 170}`} w={9} c={color} o={0.6} />; })}</>
);

// ---------------------------------------------------------------- settings (full frame, draw first)

const Sky: React.FC<{ top: string; bottom: string }> = ({ top, bottom }) => {
  const id = "sky" + React.useId().replace(/\W/g, "");
  return (
    <>
      <linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={top} />
        <stop offset="1" stopColor={bottom} />
      </linearGradient>
      <rect x={-60} y={-60} width={1200} height={2040} fill={`url(#${id})`} />
    </>
  );
};

const Cloud: React.FC<{ x: number; y: number; s?: number; c?: string }> = ({ x, y, s = 1, c = "#FFFFFF" }) => (
  <path transform={`translate(${x}, ${y}) scale(${s})`} d="M -110 30 a 42 42 0 0 1 20 -80 a 62 62 0 0 1 116 -18 a 48 48 0 0 1 84 98 Z" fill={c} opacity={0.9} />
);

const Stars: React.FC<{ f: number; n?: number; h?: number }> = ({ f, n = 70, h = 1920 }) => (
  <>
    {range(n).map((i) => (
      <circle key={i} cx={rnd(i) * 1080} cy={rnd(i + 200) * h} r={1.5 + rnd(i + 77) * 4} fill="#FFFFFF" opacity={0.45 + 0.4 * Math.sin(f * 0.08 + i)} />
    ))}
  </>
);

/** Sunny meadow with hills, clouds and flowers; ground from y = 1000. */
export const Meadow: React.FC<{ f?: number }> = ({ f = 0 }) => (
  <>
    <Sky top="#7FD0F5" bottom="#E4F7FF" />
    <circle cx={900} cy={400} r={74} fill="#FFE14D" stroke={INK} strokeWidth={8} />
    <Cloud x={230 + f * 0.3} y={470} />
    <Cloud x={720 + f * 0.2} y={620} s={0.8} />
    <path d="M -60 940 Q 220 770 540 930 T 1140 880 V 1980 H -60 Z" fill="#8FD46B" />
    <path d="M -60 1020 Q 300 930 620 1010 T 1140 1000 V 1980 H -60 Z" fill="#6BBF4A" stroke={INK} strokeWidth={8} />
    {range(26).map((i) => {
      const x = rnd(i + 3) * 1080, y = 1090 + rnd(i + 50) * 760;
      return i % 2 ? <Ink key={i} d={`M ${x} ${y} l -10 -30 M ${x} ${y} l 2 -38 M ${x} ${y} l 14 -28`} w={6} c="#3F8F2C" /> : (
        <g key={i} transform={`translate(${x}, ${y})`}>
          {range(5).map((k) => <circle key={k} cx={14 * Math.cos(k * 1.257)} cy={14 * Math.sin(k * 1.257)} r={10} fill={["#FFFFFF", "#FF9EC4", "#FFD84D"][i % 3]} />)}
          <circle r={8} fill="#F59E0B" />
        </g>
      );
    })}
  </>
);

/** Skin in cross-section: surface at y = 760, layers below. For stings and needles. */
export const SkinCutaway: React.FC<{ f?: number }> = () => (
  <>
    <Sky top="#BEE7F5" bottom="#F2FBFF" />
    <Cloud x={220} y={440} s={0.8} />
    <Cloud x={860} y={560} s={0.7} />
    {range(7).map((i) => <Ink key={i} d={`M ${70 + i * 160} 790 q -10 -60 ${24 + rnd(i) * 20} -96`} w={7} c="#6B3F26" />)}
    <path d="M -60 764 Q 130 744 320 764 T 700 764 T 1140 760 V 1980 H -60 Z" fill="#F7C59F" stroke={INK} strokeWidth={9} />
    <path d="M -60 850 Q 40 890 130 850 T 320 850 T 510 850 T 700 850 T 890 850 T 1140 850 V 1980 H -60 Z" fill="#F09A87" />
    <path d="M -60 1150 Q 130 1110 320 1150 T 700 1150 T 1140 1150 V 1980 H -60 Z" fill="#F6D27A" />
    {range(30).map((i) => <circle key={i} cx={rnd(i) * 1080} cy={1220 + rnd(i + 90) * 660} r={28 + rnd(i + 30) * 26} fill="#FBE3A2" stroke="#D9A93F" strokeWidth={5} />)}
    <Ink d="M -40 1010 C 200 950 300 1080 560 1020 S 900 960 1120 1040" w={20} c="#D9485F" />
    <Ink d="M -40 1066 C 240 1010 360 1130 600 1076 S 900 1030 1120 1094" w={14} c="#4F7CC9" />
  </>
);

/** Savanna with acacia trees and golden grass; ground from y = 1000. speed: scrolls for a race. */
export const Savanna: React.FC<{ f?: number; speed?: number }> = ({ f = 0, speed = 0 }) => (
  <>
    <Sky top="#FFB869" bottom="#FFF0C9" />
    <circle cx={800} cy={520} r={110} fill="#FFF3C4" />
    {range(4).map((i) => {
      const x = ((((i * 400 - f * speed * 0.35) % 1600) + 1600) % 1600) - 200;
      return (
        <g key={i} transform={`translate(${x}, ${960 - (i % 2) * 20}) scale(${i % 2 ? 0.7 : 1})`}>
          <Limb d="M 0 40 Q 10 -50 -30 -120 M 2 -40 Q 30 -80 50 -120" c="#7A4B2A" w={12} />
          <Solid d="M -150 -110 C -120 -190 130 -190 160 -110 C 110 -90 -100 -90 -150 -110 Z" fill="#7C9A3C" sw={8} />
        </g>
      );
    })}
    <path d="M -60 990 Q 300 960 600 990 T 1140 980 V 1980 H -60 Z" fill="#E9B44C" stroke={INK} strokeWidth={8} />
    {range(34).map((i) => {
      const x = ((((rnd(i) * 1200 - f * speed) % 1200) + 1200) % 1200) - 60, y = 1060 + rnd(i + 60) * 800;
      return <Ink key={i} d={`M ${x} ${y} l -14 -34 M ${x} ${y} l 2 -44 M ${x} ${y} l 18 -30`} w={6} c="#B07F22" />;
    })}
  </>
);

/** Underwater. depth 0 = sunlit, 1 = pitch-dark trench floor. */
export const Ocean: React.FC<{ f?: number; depth?: number }> = ({ f = 0, depth = 0.2 }) => (
  <>
    <Sky top={depth > 0.7 ? "#0A2540" : depth > 0.4 ? "#12507F" : "#3FB3E0"} bottom={depth > 0.7 ? "#020814" : depth > 0.4 ? "#062743" : "#0B5C8F"} />
    {depth < 0.6 ? range(5).map((i) => (
      <path key={i} d={`M ${80 + i * 220} -60 L ${200 + i * 220} -60 L ${120 + i * 250 + wave(f + i * 20, 0.04, 30)} 1500 L ${-60 + i * 220} 1500 Z`} fill="#FFFFFF" opacity={0.1 * (1 - depth)} />
    )) : null}
    {range(26).map((i) => {
      const y = (((rnd(i + 30) * 1900 - f * (1.5 + rnd(i) * 2)) % 1900) + 1900) % 1900;
      return <circle key={i} cx={rnd(i) * 1080 + wave(f + i * 9, 0.08, 8)} cy={y} r={5 + rnd(i + 8) * 13} fill="#FFFFFF" fillOpacity={0.12} stroke="#FFFFFF" strokeOpacity={0.45} strokeWidth={3} />;
    })}
    <path d="M -60 1290 Q 140 1210 330 1280 T 720 1270 T 1140 1250 V 1980 H -60 Z" fill={depth > 0.7 ? "#1B2A3A" : "#D9BE84"} stroke={INK} strokeWidth={8} />
    {range(6).map((i) => <Solid key={i} d={ellipse(60 + i * 200, 1330 + rnd(i) * 60, 40 + rnd(i + 4) * 36, 26)} fill={depth > 0.7 ? "#33475B" : "#B08D57"} sw={7} />)}
    {depth < 0.6 ? [110, 940].map((x, i) => range(3).map((k) => (
      <Limb key={`${i}${k}`} d={`M ${x + k * 40} 1310 Q ${x + k * 40 - 30 + wave(f + k * 8, 0.07, 16)} 1210 ${x + k * 40 + wave(f + k * 8, 0.07, 26)} ${1130 - k * 20}`} c={i ? "#F2738C" : "#3FAE6A"} w={16} />
    ))) : null}
  </>
);

/** Open sea from above and below: waves at y = 560 (ships float at y = 470), water and sea floor underneath. */
export const SeaSurface: React.FC<{ f?: number }> = ({ f = 0 }) => (
  <>
    <Ocean f={f} depth={0.3} />
    <rect x={-60} y={-60} width={1200} height={630} fill="#BFE8FA" />
    <Cloud x={250 + f * 0.3} y={330} s={0.8} /><Cloud x={830 + f * 0.2} y={260} s={0.7} />
    <path d={`M -60 560 ${"q 50 -30 100 0 t 100 0 ".repeat(6)} V 640 H -60 Z`} fill="#2F8FC4" opacity={0.75} />
    <path d={`M -60 560 ${"q 50 -30 100 0 t 100 0 ".repeat(6)}`} fill="none" stroke={INK} strokeWidth={9} />
  </>
);

/** Deep space with stars and a soft nebula. */
export const Space: React.FC<{ f?: number }> = ({ f = 0 }) => (
  <>
    <Sky top="#0B1030" bottom="#1B1446" />
    <g opacity={0.35}>
      <path d="M -60 1180 C 260 820 620 1060 1140 560 L 1140 860 C 700 1260 300 1080 -60 1460 Z" fill="#7C3AED" />
      <path d="M -60 1260 C 300 960 640 1160 1140 700 L 1140 800 C 700 1220 320 1100 -60 1360 Z" fill="#EC4899" />
    </g>
    <Stars f={f} n={110} />
  </>
);

/** City skyline with lit windows; street from y = 1120. night: dark sky. */
export const City: React.FC<{ f?: number; night?: boolean }> = ({ f = 0, night = false }) => (
  <>
    <Sky top={night ? "#141B45" : "#7FD0F5"} bottom={night ? "#4B3F7A" : "#FFF0D6"} />
    {night ? <Stars f={f} n={40} h={800} /> : <><Cloud x={220 + f * 0.3} y={440} /><Cloud x={800 + f * 0.2} y={580} s={0.8} /></>}
    {range(9).map((i) => {
      const h = 200 + rnd(i + 2) * 330, c = (night ? ["#2C3566", "#353F78", "#262E5A"] : ["#B7C9DC", "#C9B8D6", "#A9C6C4"])[i % 3];
      return <Solid key={i} d={roundRect(-60 + i * 134, 1120 - h, 126, h + 20, 6)} fill={c} sw={7}>{range(Math.floor(h / 60)).map((r) => range(3).map((k) => <rect key={`${r}${k}`} x={-44 + i * 134 + k * 36} y={1146 - h + r * 56} width={20} height={28} fill={rnd(i * 40 + r * 3 + k) > 0.45 ? "#FFE48A" : night ? "#1A2147" : "#7C93AB"} />))}</Solid>;
    })}
    <path d="M -60 1120 H 1140 V 1980 H -60 Z" fill={night ? "#2B2F44" : "#8A94A3"} stroke={INK} strokeWidth={9} />
    <path d="M -60 1190 H 1140" stroke={night ? "#4A5070" : "#B9C2CE"} strokeWidth={26} />
    {range(5).map((i) => <rect key={i} x={20 + i * 240} y={1480} width={130} height={22} rx={8} fill="#FFE14D" />)}
  </>
);

/** Kitchen with tiles, shelf and window; counter top at y = 1060. */
export const Kitchen: React.FC<{ f?: number }> = () => (
  <>
    <rect x={-60} y={-60} width={1200} height={2040} fill="#CFE9E3" />
    {range(9).map((i) => <Ink key={i} d={`M ${i * 135} -60 V 1060`} w={4} c="#A9D2C9" />)}{range(8).map((i) => <Ink key={i} d={`M -60 ${i * 135} H 1140`} w={4} c="#A9D2C9" />)}
    <Solid d={roundRect(90, 320, 260, 230, 14)} fill="#9BDAF7" shade={0}><Flat d={ellipse(160, 520, 90, 60) + ellipse(290, 540, 90, 70)} c="#7CC46A" /><Ink d="M 220 300 V 560 M 80 435 H 360" w={10} c="#FFFFFF" /></Solid>
    <Solid d={roundRect(690, 470, 320, 26, 8)} fill="#B97A45" sw={8} />
    {[[740, "#E4572E"], [830, "#F2B705"], [920, "#4BA8A3"]].map(([x, c]) => <Solid key={String(x)} d={roundRect(Number(x), 390, 62, 78, 14)} fill={String(c)} sw={8} />)}
    <path d="M -60 1060 H 1140 V 1120 H -60 Z" fill="#F4E3C8" stroke={INK} strokeWidth={9} /><path d="M -60 1120 H 1140 V 1980 H -60 Z" fill="#C98B52" stroke={INK} strokeWidth={9} />
    {range(3).map((i) => <g key={i}><Ink d={roundRect(30 + i * 350, 1170, 320, 620, 16)} w={7} c="#8A5A2E" /><Solid d={roundRect(150 + i * 350, 1210, 80, 22, 10)} fill="#F2C14E" sw={6} shade={3} /></g>)}
  </>
);

/** Bedroom at night: window with moon, bed on the left, wooden nightstand top at y = 1040. morning: daylight. */
export const Bedroom: React.FC<{ f?: number; morning?: boolean }> = ({ f = 0, morning = false }) => (
  <>
    <rect x={-60} y={-60} width={1200} height={2040} fill={morning ? "#F7DDB0" : "#2E3566"} />
    {range(10).map((i) => <rect key={i} x={i * 120} y={-60} width={54} height={1260} fill={morning ? "#F2D097" : "#353D73"} />)}
    <Solid d={roundRect(660, 330, 320, 330, 16)} fill={morning ? "#9BDAF7" : "#10163A"} shade={0} sw={12}>
      {morning ? <circle cx={880} cy={430} r={52} fill="#FFE14D" /> : <><circle cx={880} cy={430} r={50} fill="#FFF3C4" /><circle cx={902} cy={416} r={44} fill="#10163A" />{range(9).map((i) => <circle key={i} cx={680 + rnd(i) * 280} cy={350 + rnd(i + 9) * 290} r={4} fill="#FFFFFF" opacity={0.5 + wave(f + i * 9, 0.1, 0.4)} />)}</>}
      <Ink d="M 820 320 V 670 M 650 495 H 990" w={12} c="#B97A45" />
    </Solid>
    <path d="M -60 1200 H 1140 V 1980 H -60 Z" fill={morning ? "#C98B52" : "#4A3550"} stroke={INK} strokeWidth={9} />
    <Solid d={roundRect(-120, 760, 120, 620, 20)} fill="#8A5A33" />
    <Solid d={roundRect(-60, 930, 190, 110, 44)} fill="#F4F7FB" />
    <Solid d={roundRect(-90, 1010, 420, 290, 40)} fill="#4F7CC9">{range(4).map((i) => <Ink key={i} d={`M ${-60 + i * 110} 1000 q 30 150 0 310`} w={7} c="#35599A" />)}</Solid>
    <Solid d={roundRect(400, 1040, 620, 44, 12)} fill="#B97A45" /><Solid d={roundRect(440, 1084, 540, 330, 10)} fill="#9A6236"><Ink d={roundRect(480, 1120, 460, 110, 12)} w={7} /></Solid>
  </>
);

/** Mars surface with rocks and dunes; ground from y = 1000. sunset: dark sky with a blue glow around the low Sun. */
export const MarsGround: React.FC<{ f?: number; sunset?: boolean }> = ({ sunset = false }) => (
  <>
    <Sky top={sunset ? "#4A3A44" : "#D9966B"} bottom={sunset ? "#8C7F86" : "#F6D3A8"} />
    {sunset ? <>{[330, 230, 140].map((r, i) => <circle key={r} cx={720} cy={860} r={r} fill="#6FB7E8" opacity={0.2 + i * 0.14} />)}<circle cx={720} cy={860} r={46} fill="#F2FBFF" /></> : <circle cx={820} cy={430} r={46} fill="#FFF8E1" />}
    <path d="M -60 960 L 130 800 L 280 880 L 460 760 L 640 900 L 860 800 L 1140 940 V 1980 H -60 Z" fill={sunset ? "#7A3B2C" : "#C4633C"} />
    <path d="M -60 1030 Q 300 950 640 1020 T 1140 1000 V 1980 H -60 Z" fill={sunset ? "#8F4630" : "#D9733F"} stroke={INK} strokeWidth={9} />
    {range(11).map((i) => <Solid key={i} d={ellipse(rnd(i + 4) * 1080, 1100 + rnd(i + 31) * 720, 30 + rnd(i) * 50, 18 + rnd(i) * 22)} fill="#A84A2A" sw={7} />)}
    {range(4).map((i) => <Ink key={i} d={`M ${60 + i * 230} ${1180 + (i % 2) * 200} q 90 -30 190 0`} w={7} c="#A84A2A" />)}
  </>
);

/** Night beach with sea; sea surface at y = 860, sand from y = 1080. tide: -1 low .. 1 high. moon: 0..1 brightness of the full Moon. */
export const NightCoast: React.FC<{ f?: number; tide?: number; moon?: number }> = ({ f = 0, tide = 0, moon = 1 }) => (
  <>
    <Sky top={moon > 0.5 ? "#14204F" : "#05070F"} bottom={moon > 0.5 ? "#4A5FA5" : "#101732"} /><Stars f={f} n={60} h={820} />
    <g opacity={moon}><circle cx={760} cy={480} r={190} fill="#FFF8DC" opacity={0.16} /><circle cx={760} cy={480} r={112} fill="#FFF3C4" stroke={INK} strokeWidth={9} /><circle cx={724} cy={450} r={22} fill="#E3D49A" /><circle cx={796} cy={516} r={30} fill="#E3D49A" /><circle cx={780} cy={424} r={13} fill="#E3D49A" /></g>
    <path d={`M -60 ${870 + wave(f, 0.06, 6)} ${"q 50 -26 100 0 t 100 0 ".repeat(6)} V 1980 H -60 Z`} fill="#1F4E8C" stroke={INK} strokeWidth={9} />
    {range(7).map((i) => <Ink key={i} d={`M ${640 + rnd(i) * 200} ${920 + i * 22} h ${40 + rnd(i + 6) * 90}`} w={8} c="#FFF3C4" o={0.7 * moon} />)}
    <path d={`M -60 ${1110 - tide * 70} Q 260 ${1040 - tide * 80} 560 ${1120 - tide * 80} T 1140 ${1090 - tide * 70} V 1980 H -60 Z`} fill="#D9BE84" stroke="#FFFFFF" strokeWidth={16} />
    {range(20).map((i) => <circle key={i} cx={rnd(i) * 1080} cy={1260 + rnd(i + 40) * 600} r={6} fill="#B08D57" />)}
  </>
);

/** Airport runway on a hot day; tarmac from y = 1000. */
export const Runway: React.FC<{ f?: number }> = ({ f = 0 }) => (
  <>
    <Sky top="#5FC0F0" bottom="#FFF3D1" /><Planet kind="sun" x={880} y={440} scale={0.34} f={f} /><Cloud x={240 + f * 0.3} y={480} />
    <Solid d={roundRect(90, 800, 90, 210, 8)} fill="#E8EEF5" /><Solid d="M 50 740 H 220 L 196 806 H 74 Z" fill="#7FC4F2" /><Solid d={roundRect(230, 890, 420, 120, 10)} fill="#C9D3DF">{range(7).map((i) => <rect key={i} x={250 + i * 56} y={916} width={36} height={42} fill="#7FC4F2" />)}</Solid>
    <path d="M -60 1000 H 1140 V 1980 H -60 Z" fill="#6B7686" stroke={INK} strokeWidth={9} /><path d="M -60 1000 H 1140 V 1040 H -60 Z" fill="#7CC46A" />
    {range(4).map((i) => <rect key={i} x={30 + i * 290} y={1300} width={180} height={24} rx={6} fill="#FFFFFF" />)}{range(3).map((i) => <Ink key={i} d={`M ${120 + i * 330} 1090 ${"q 18 -12 36 0 t 36 0 ".repeat(3)}`} w={6} c="#FFFFFF" o={0.35 + wave(f + i * 8, 0.15, 0.2)} />)}
  </>
);

/** Inside a volcano crater: rock walls and a bubbling lava lake, surface at y = 960. */
export const LavaLake: React.FC<{ f?: number }> = ({ f = 0 }) => (
  <>
    <Sky top="#3A1C2E" bottom="#C2452D" />
    <path d="M -60 200 L 120 330 L 90 560 L 240 760 L 200 1100 L -60 1100 Z M 1140 160 L 950 360 L 1000 600 L 850 780 L 890 1100 L 1140 1100 Z" fill="#54333A" stroke={INK} strokeWidth={10} strokeLinejoin="round" />
    <Ink d="M 20 420 L 70 640 L 40 820 M 1060 400 L 1000 720 L 1050 860" w={9} c="#3A2229" />
    <path d={`M -60 ${970 + wave(f, 0.08, 8)} ${"q 60 -34 120 0 t 120 0 ".repeat(5)} V 1980 H -60 Z`} fill="#FF7A1A" stroke={INK} strokeWidth={10} />
    {range(7).map((i) => <path key={i} d={`M ${-40 + (i % 2) * 90} ${1080 + i * 110} ${"q 90 -40 180 0 t 180 0 ".repeat(3)}`} fill="none" stroke={i % 2 ? "#FFC933" : "#E8431F"} strokeWidth={24} strokeLinecap="round" opacity={0.85} />)}
    {range(7).map((i) => { const t = (f * 0.02 + rnd(i)) % 1; return <circle key={i} cx={130 + i * 140} cy={1010 + rnd(i + 8) * 160} r={34 * t} fill="#FFE14D" stroke={INK} strokeWidth={6} opacity={1 - t * 0.4} />; })}
  </>
);
