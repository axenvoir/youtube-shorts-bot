import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { evolvePath } from "@remotion/paths";

export const INK = "#141414";
export const FONT =
  "'DejaVu Sans', 'Liberation Sans', 'Noto Sans', Arial, sans-serif";

export const COLORS = {
  yellow: "#FFE14D",
  red: "#FF4D4F",
  green: "#2ECC71",
  blue: "#38BDF8",
  orange: "#FB923C",
  purple: "#A855F7",
  cream: "#F6F0E4",
  navy: "#0B132B",
  slate: "#1E293B",
  white: "#FFFFFF",
  ink: "#141414",
} as const;

const PALETTE = {
  yellow: { bg: "#FFE14D", fg: "#141414" },
  red: { bg: "#FF4D4F", fg: "#FFFFFF" },
  green: { bg: "#2ECC71", fg: "#141414" },
  blue: { bg: "#38BDF8", fg: "#141414" },
  orange: { bg: "#FB923C", fg: "#141414" },
  purple: { bg: "#A855F7", fg: "#FFFFFF" },
  white: { bg: "#FFFFFF", fg: "#141414" },
  dark: { bg: "#1E293B", fg: "#FFFFFF" },
} as const;

// Every on-screen text sits in one of these fixed places, clear of the artwork, subtitles and Shorts UI.
const SLOTS = {
  top: { x: 540, y: 225, maxWidth: 720 },
  bottom: { x: 540, y: 1290, maxWidth: 900 },
  left: { x: 290, y: 1290, maxWidth: 440 },
  right: { x: 790, y: 1290, maxWidth: 440 },
} as const;

/** Largest font size, up to `max`, at which bold text stays within `width`. */
const fitFont = (text: string, width: number, max: number) =>
  Math.min(max, Math.floor(width / (Math.max(1, text.length) * 0.8)));

const overlay: React.CSSProperties = {
  position: "absolute",
  zIndex: 10,
  overflow: "visible",
};

export const StudioStage: React.FC<{
  theme?: "cream" | "navy" | "sky";
  headerTag?: string;
  children: React.ReactNode;
}> = ({ theme = "cream", headerTag, children }) => {
  const isDark = theme === "navy";
  const bg =
    theme === "navy" ? "#0B132B" : theme === "sky" ? "#E0F2FE" : "#F6F0E4";
  const gridColor = isDark
    ? "rgba(148,163,184,0.10)"
    : "rgba(20,20,20,0.06)";

  return (
    <AbsoluteFill style={{ backgroundColor: bg, overflow: "hidden" }}>
      <svg
        width="1080"
        height="1920"
        viewBox="0 0 1080 1920"
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        <defs>
          <pattern
            id="studioGrid"
            width="60"
            height="60"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 60 0 L 0 0 0 60"
              fill="none"
              stroke={gridColor}
              strokeWidth="2"
            />
          </pattern>
          <radialGradient id="studioVignette" cx="50%" cy="40%" r="68%">
            <stop offset="0%" stopColor="rgba(255,255,255,0)" />
            <stop
              offset="100%"
              stopColor={isDark ? "rgba(2,6,23,0.65)" : "rgba(120,90,50,0.16)"}
            />
          </radialGradient>
        </defs>
        <rect width="1080" height="1920" fill="url(#studioGrid)" />
        <rect width="1080" height="1920" fill="url(#studioVignette)" />
      </svg>

      {children}

      {headerTag ? (
        <div
          style={{
            position: "absolute",
            top: 44,
            left: 44,
            backgroundColor: isDark ? "#1E293B" : "#FFFFFF",
            color: isDark ? "#FFE14D" : INK,
            border: `4px solid ${INK}`,
            borderRadius: 18,
            padding: "10px 24px",
            fontFamily: FONT,
            fontSize: fitFont(headerTag, 400, 28),
            fontWeight: 900,
            whiteSpace: "nowrap",
            boxShadow: `0 6px 0 ${INK}`,
          }}
        >
          {headerTag}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

export const BeatLayer: React.FC<{
  startFrame: number;
  endFrame: number;
  fadeFrames?: number;
  children: (localFrame: number, duration: number) => React.ReactNode;
}> = ({ startFrame, endFrame, fadeFrames = 8, children }) => {
  const frame = useCurrentFrame();
  const dur = Math.max(15, endFrame - startFrame);
  const f = fadeFrames;
  if (frame < startFrame - f || frame > endFrame + f) return null;

  const localFrame = Math.max(0, frame - startFrame);
  const fadeIn =
    startFrame === 0
      ? 1
      : interpolate(frame, [startFrame - f, startFrame + 4], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
  const fadeOut = interpolate(frame, [endFrame - 4, endFrame + f], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const opacity = Math.min(fadeIn, fadeOut);
  // Slow camera push, so that no beat ever stands completely still.
  const push = interpolate(frame, [startFrame, endFrame], [1, 1.04], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const scale = interpolate(fadeIn, [0, 1], [0.97, 1]) * push;

  return (
    <AbsoluteFill
      style={{
        opacity,
        transform: `scale(${scale})`,
        transformOrigin: "center 40%",
      }}
    >
      {children(localFrame, dur)}
    </AbsoluteFill>
  );
};

export const CalloutPill: React.FC<{
  text: string;
  slot: keyof typeof SLOTS;
  color?: keyof typeof PALETTE;
  delay?: number;
  localFrame: number;
}> = ({ text, slot, color = "yellow", delay = 4, localFrame }) => {
  const { fps } = useVideoConfig();
  const pop = spring({
    frame: Math.max(0, localFrame - delay),
    fps,
    config: { damping: 11, stiffness: 200, mass: 0.75 },
  });
  const c = PALETTE[color] || PALETTE.yellow;
  const { x, y, maxWidth } = SLOTS[slot];

  return (
    <div
      style={{
        ...overlay,
        left: x,
        top: y,
        transform: `translate(-50%, -50%) scale(${pop})`,
        backgroundColor: c.bg,
        color: c.fg,
        border: `4.5px solid ${INK}`,
        borderRadius: 22,
        padding: "12px 26px",
        fontFamily: FONT,
        fontSize: fitFont(text, maxWidth - 61, 42),
        fontWeight: 900,
        boxShadow: `0 7px 0 ${INK}`,
        whiteSpace: "nowrap",
      }}
    >
      {text}
    </div>
  );
};

export const TimeSkipBanner: React.FC<{
  label: string;
  localFrame: number;
}> = ({ label, localFrame }) => {
  const { fps } = useVideoConfig();
  const s = spring({
    frame: localFrame,
    fps,
    config: { damping: 13, stiffness: 170 },
  });
  const tx = interpolate(s, [0, 1], [-220, 0]);
  return (
    <div
      style={{
        ...overlay,
        top: 44,
        right: 44,
        transform: `translateX(${-tx}px)`,
        backgroundColor: "#111827",
        color: "#FFFFFF",
        border: `4px solid #FFE14D`,
        borderRadius: 999,
        padding: "10px 26px",
        fontFamily: FONT,
        fontSize: fitFont(label, 350, 30),
        fontWeight: 900,
        whiteSpace: "nowrap",
        display: "flex",
        gap: 10,
        alignItems: "center",
        boxShadow: "0 6px 16px rgba(0,0,0,0.35)",
      }}
    >
      <span style={{ color: "#FFE14D" }}>&gt;&gt;</span>
      <span>{label}</span>
    </div>
  );
};

export const CurvedArrow: React.FC<{
  d: string;
  localFrame: number;
  delay?: number;
  color?: string;
}> = ({ d, localFrame, delay = 6, color = "#FFE14D" }) => {
  const progress = interpolate(localFrame, [delay, delay + 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const evolved = evolvePath(progress, d);
  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={INK}
        strokeWidth={18}
        strokeLinecap="round"
        strokeDasharray={evolved.strokeDasharray}
        strokeDashoffset={evolved.strokeDashoffset}
      />
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={10}
        strokeLinecap="round"
        strokeDasharray={evolved.strokeDasharray}
        strokeDashoffset={evolved.strokeDashoffset}
      />
    </g>
  );
};

export const DialGauge: React.FC<{
  label: string;
  valueText: string;
  percent: number;
  localFrame: number;
}> = ({ label, valueText, percent, localFrame }) => {
  const { fps } = useVideoConfig();
  const s = spring({
    frame: Math.max(0, localFrame - 4),
    fps,
    config: { damping: 13, stiffness: 150 },
  });
  const p = Math.max(0, Math.min(100, percent)) * s;
  const angle = -90 + (p / 100) * 180;
  const accent = p >= 75 ? "#FF4D4F" : p >= 40 ? "#FFE14D" : "#2ECC71";

  return (
    <svg
      width="240"
      height="176"
      viewBox="-120 -92 240 176"
      style={{ ...overlay, left: 420, top: 142, transform: `scale(${s})` }}
    >
      <rect
        x="-120"
        y="-92"
        width="240"
        height="176"
        rx="26"
        fill="#111827"
        stroke={INK}
        strokeWidth="6"
      />
      <path
        d="M -78 16 A 78 78 0 0 1 78 16"
        fill="none"
        stroke="#334155"
        strokeWidth="16"
        strokeLinecap="round"
      />
      <path
        d="M -78 16 A 78 78 0 0 1 78 16"
        fill="none"
        stroke={accent}
        strokeWidth="16"
        strokeLinecap="round"
        strokeDasharray="245"
        strokeDashoffset={245 * (1 - p / 100)}
      />
      <g transform={`translate(0, 16) rotate(${angle})`}>
        <line
          x1="0"
          y1="0"
          x2="0"
          y2="-62"
          stroke="#FFFFFF"
          strokeWidth="6"
          strokeLinecap="round"
        />
        <circle cx="0" cy="0" r="10" fill="#FFE14D" stroke={INK} strokeWidth="4" />
      </g>
      <text
        x="0"
        y="48"
        textAnchor="middle"
        fill="#FFE14D"
        fontFamily={FONT}
        fontSize={fitFont(valueText, 210, 26)}
        fontWeight="900"
      >
        {valueText}
      </text>
      <text
        x="0"
        y="74"
        textAnchor="middle"
        fill="#E2E8F0"
        fontFamily={FONT}
        fontSize={fitFont(label, 210, 19)}
        fontWeight="800"
      >
        {label}
      </text>
    </svg>
  );
};

export const StatusStamp: React.FC<{
  kind: "check" | "cross";
  localFrame: number;
  delay?: number;
}> = ({ kind, localFrame, delay = 10 }) => {
  const { fps } = useVideoConfig();
  const s = spring({
    frame: Math.max(0, localFrame - delay),
    fps,
    config: { damping: 10, stiffness: 210 },
  });
  const ok = kind === "check";
  return (
    <svg
      width="100"
      height="100"
      viewBox="-54 -54 108 108"
      style={{ ...overlay, left: 920, top: 175, transform: `scale(${s})` }}
    >
      <circle
        cx="0"
        cy="0"
        r="50"
        fill={ok ? "#2ECC71" : "#FF4D4F"}
        stroke={INK}
        strokeWidth="7"
      />
      {ok ? (
        <path
          d="M -22 2 L -6 18 L 24 -16"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="11"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      ) : (
        <path
          d="M -18 -18 L 18 18 M 18 -18 L -18 18"
          fill="none"
          stroke="#FFFFFF"
          strokeWidth="11"
          strokeLinecap="round"
        />
      )}
    </svg>
  );
};

export const CuteEyes: React.FC<{
  x: number;
  y: number;
  mood?: "normal" | "worried" | "happy";
  localFrame: number;
  scale?: number;
}> = ({ x, y, mood = "normal", localFrame, scale = 1 }) => {
  const blink = localFrame % 75 > 70 ? 0.15 : 1;
  return (
    <g transform={`translate(${x}, ${y}) scale(${scale})`}>
      {[-18, 18].map((ox, i) => (
        <g key={i} transform={`translate(${ox}, 0)`}>
          <ellipse
            cx="0"
            cy="0"
            rx="9"
            ry={11 * blink}
            fill="#FFFFFF"
            stroke={INK}
            strokeWidth="3.5"
          />
          <circle cx="2" cy="1" r={4.5 * blink} fill={INK} />
          <circle cx="-1" cy="-3" r={2 * blink} fill="#FFFFFF" />
          {mood === "worried" ? (
            <line
              x1="-10"
              y1={i === 0 ? -13 : -18}
              x2="10"
              y2={i === 0 ? -18 : -13}
              stroke={INK}
              strokeWidth="4"
              strokeLinecap="round"
            />
          ) : null}
        </g>
      ))}
    </g>
  );
};
