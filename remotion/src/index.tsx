import React from "react";
import {
  AbsoluteFill,
  Composition,
  Easing,
  Img,
  interpolate,
  registerRoot,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  TransitionSeries,
  linearTiming,
  springTiming,
} from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";

export type SubtitleWord = {
  text: string;
  start: number;
  end: number;
};

export type SubtitleGroup = {
  start: number;
  end: number;
  words: SubtitleWord[];
};

export type SceneItem = {
  id: number;
  image: string;
  start: number;
  end: number;
  camera?: string;
  shake?: boolean;
  fx?: string;
  badge?: string;
  badge_color?: string;
  badge_pos?: string;
  timeskip?: string;
  arrow?: boolean;
  check?: boolean;
  cross?: boolean;
  gauge_label?: string;
  gauge_value?: number;
  beat_type?: string;
  transition?: string;
};

export type ShortVideoProps = {
  title: string;
  fps: number;
  totalFrames: number;
  scenes: SceneItem[];
  subtitles: SubtitleGroup[];
};

const FONT_STACK =
  "'Montserrat', 'Rubik', 'DejaVu Sans', 'Liberation Sans', 'Noto Sans', Arial, sans-serif";

const TRANS_FRAMES = 12;

const BADGE_COLORS: Record<string, { bg: string; fg: string }> = {
  yellow: { bg: "#FFE14D", fg: "#111111" },
  red: { bg: "#FF4D4F", fg: "#FFFFFF" },
  green: { bg: "#2ECC71", fg: "#111111" },
  blue: { bg: "#38BDF8", fg: "#111111" },
  white: { bg: "#FFFFFF", fg: "#111111" },
};

const ParticleFX: React.FC<{ fx?: string }> = ({ fx }) => {
  const frame = useCurrentFrame();
  if (!fx || fx === "none") return null;

  if (fx === "heat_glow") {
    const pulse = 0.22 + 0.12 * Math.sin(frame * 0.18);
    return (
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <div
          style={{
            position: "absolute",
            inset: 0,
            background: `radial-gradient(circle at 50% 62%, rgba(255,95,31,${pulse}) 0%, rgba(255,140,0,0.06) 55%, transparent 80%)`,
          }}
        />
      </AbsoluteFill>
    );
  }

  if (fx === "cold_frost") {
    const pulse = 0.24 + 0.1 * Math.sin(frame * 0.14);
    const flakes = Array.from({ length: 18 }, (_, i) => {
      const x = (i * 73 + frame * (1.2 + (i % 3) * 0.4)) % 1080;
      const y = (i * 137 + frame * (3.2 + (i % 4))) % 1920;
      const r = 4 + (i % 4) * 2.5;
      return { x, y, r, op: 0.45 + (i % 3) * 0.18 };
    });
    return (
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <div
          style={{
            position: "absolute",
            inset: 0,
            boxShadow: `inset 0 0 180px rgba(56, 189, 248, ${pulse})`,
          }}
        />
        <svg width="1080" height="1920" style={{ position: "absolute", inset: 0 }}>
          {flakes.map((f, idx) => (
            <circle
              key={idx}
              cx={f.x}
              cy={f.y}
              r={f.r}
              fill="#E0F2FE"
              opacity={f.op}
            />
          ))}
        </svg>
      </AbsoluteFill>
    );
  }

  if (fx === "speed_lines") {
    const rot = (frame * 3.5) % 360;
    const rays = Array.from({ length: 24 }, (_, i) => i * 15);
    return (
      <AbsoluteFill style={{ pointerEvents: "none", opacity: 0.34 }}>
        <svg width="1080" height="1920" viewBox="0 0 1080 1920">
          <g transform={`translate(540, 960) rotate(${rot})`}>
            {rays.map((deg, idx) => (
              <polygon
                key={idx}
                points="-7,-1150 7,-1150 1,-540 -1,-540"
                fill="#FFFFFF"
                transform={`rotate(${deg})`}
                opacity={idx % 2 === 0 ? 0.75 : 0.4}
              />
            ))}
          </g>
        </svg>
      </AbsoluteFill>
    );
  }

  if (fx === "sparks" || fx === "bubbles" || fx === "smoke") {
    const count = fx === "smoke" ? 12 : 20;
    const items = Array.from({ length: count }, (_, i) => {
      const seed = i * 97 + 13;
      const speed = fx === "sparks" ? 11 : fx === "bubbles" ? 6 : 3.5;
      const y = 1920 - ((seed * 19 + frame * speed) % 2100);
      const sway = Math.sin(frame * 0.08 + i) * (fx === "smoke" ? 45 : 22);
      const x = ((seed * 41) % 980) + 50 + sway;
      const size =
        fx === "smoke"
          ? 34 + (i % 4) * 16
          : fx === "bubbles"
          ? 10 + (i % 5) * 6
          : 5 + (i % 4) * 3;
      return { x, y, size };
    });

    return (
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <svg width="1080" height="1920" style={{ position: "absolute", inset: 0 }}>
          {items.map((p, idx) => {
            if (fx === "sparks") {
              return (
                <circle
                  key={idx}
                  cx={p.x}
                  cy={p.y}
                  r={p.size}
                  fill={idx % 2 === 0 ? "#FFE14D" : "#FF7A00"}
                  opacity={0.85}
                />
              );
            }
            if (fx === "bubbles") {
              return (
                <g key={idx} opacity={0.65}>
                  <circle
                    cx={p.x}
                    cy={p.y}
                    r={p.size}
                    fill="rgba(186,230,253,0.28)"
                    stroke="#FFFFFF"
                    strokeWidth={3}
                  />
                  <circle
                    cx={p.x - p.size * 0.3}
                    cy={p.y - p.size * 0.3}
                    r={p.size * 0.24}
                    fill="#FFFFFF"
                  />
                </g>
              );
            }
            return (
              <circle
                key={idx}
                cx={p.x}
                cy={p.y}
                r={p.size}
                fill="#E2E8F0"
                opacity={0.28}
              />
            );
          })}
        </svg>
      </AbsoluteFill>
    );
  }

  return null;
};

const AnimatedBadge: React.FC<{
  text: string;
  colorKey?: string;
  pos?: string;
}> = ({ text, colorKey = "yellow", pos = "top-right" }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({
    frame: Math.max(0, frame - 6),
    fps,
    config: { damping: 11, stiffness: 190, mass: 0.8 },
  });
  const styleColor = BADGE_COLORS[colorKey] || BADGE_COLORS.yellow;
  const isLeft = pos === "top-left" || pos === "mid-left";
  const isMid = pos === "mid-left" || pos === "mid-right";

  return (
    <div
      style={{
        position: "absolute",
        top: isMid ? 470 : 185,
        left: isLeft ? 54 : undefined,
        right: isLeft ? undefined : 54,
        transform: `scale(${pop}) rotate(${isLeft ? -2 : 2}deg)`,
        transformOrigin: "center",
        backgroundColor: styleColor.bg,
        color: styleColor.fg,
        border: "5px solid #111111",
        borderRadius: 28,
        padding: "16px 32px",
        fontFamily: FONT_STACK,
        fontSize: 42,
        fontWeight: 900,
        letterSpacing: "0.02em",
        boxShadow: "0 10px 0 #111111",
        maxWidth: 460,
        textAlign: "center",
        lineHeight: 1.15,
      }}
    >
      {text}
    </div>
  );
};

const TimeSkipPill: React.FC<{ label: string }> = ({ label }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const slideIn = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 160 },
  });
  const x = interpolate(slideIn, [0, 1], [-260, 0]);
  const pulse = 0.65 + 0.35 * Math.sin(frame * 0.35);

  return (
    <div
      style={{
        position: "absolute",
        top: 90,
        left: 48,
        transform: `translateX(${x}px)`,
        display: "flex",
        alignItems: "center",
        gap: 14,
        backgroundColor: "#111827",
        color: "#FFFFFF",
        border: "4px solid #FFE14D",
        borderRadius: 999,
        padding: "14px 30px",
        fontFamily: FONT_STACK,
        fontSize: 34,
        fontWeight: 800,
        boxShadow: "0 8px 20px rgba(0,0,0,0.45)",
      }}
    >
      <span style={{ color: "#FFE14D", opacity: pulse, letterSpacing: "-2px" }}>
        &gt;&gt;
      </span>
      <span>{label}</span>
    </div>
  );
};

const AnimatedGauge: React.FC<{ label: string; value: number }> = ({
  label,
  value,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = spring({
    frame: Math.max(0, frame - 8),
    fps,
    config: { damping: 13, stiffness: 150 },
  });
  const clamped = Math.max(0, Math.min(100, value));
  const animatedVal = interpolate(enter, [0, 1], [0, clamped]);
  const angleDeg = -90 + (animatedVal / 100) * 180;
  const accent =
    clamped >= 75 ? "#FF4D4F" : clamped >= 40 ? "#FFE14D" : "#2ECC71";

  return (
    <div
      style={{
        position: "absolute",
        top: 195,
        left: 50,
        transform: `scale(${enter})`,
        backgroundColor: "rgba(17,24,39,0.92)",
        border: "5px solid #111111",
        borderRadius: 28,
        padding: "18px 24px 16px",
        width: 270,
        boxShadow: "0 10px 0 #111111",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <svg width="210" height="120" viewBox="0 0 210 120">
        <path
          d="M 22 105 A 83 83 0 0 1 188 105"
          fill="none"
          stroke="#334155"
          strokeWidth="18"
          strokeLinecap="round"
        />
        <path
          d="M 22 105 A 83 83 0 0 1 188 105"
          fill="none"
          stroke={accent}
          strokeWidth="18"
          strokeLinecap="round"
          strokeDasharray="261"
          strokeDashoffset={261 * (1 - animatedVal / 100)}
        />
        <g transform={`translate(105, 105) rotate(${angleDeg})`}>
          <line
            x1="0"
            y1="0"
            x2="0"
            y2="-68"
            stroke="#FFFFFF"
            strokeWidth="7"
            strokeLinecap="round"
          />
          <circle cx="0" cy="0" r="11" fill="#FFE14D" stroke="#111" strokeWidth="4" />
        </g>
      </svg>
      <div
        style={{
          fontFamily: FONT_STACK,
          fontSize: 28,
          fontWeight: 900,
          color: "#FFFFFF",
          marginTop: -6,
          textAlign: "center",
        }}
      >
        {label}
      </div>
    </div>
  );
};

const AnimatedArrow: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const draw = spring({
    frame: Math.max(0, frame - 10),
    fps,
    config: { damping: 16, stiffness: 120 },
  });
  const bob = Math.sin(frame * 0.22) * 10;

  return (
    <svg
      width="220"
      height="160"
      viewBox="0 0 220 160"
      style={{
        position: "absolute",
        top: 520 + bob,
        right: 70,
        filter: "drop-shadow(0 8px 0 rgba(0,0,0,0.65))",
      }}
    >
      <path
        d="M 25 25 Q 125 25 145 120"
        fill="none"
        stroke="#111111"
        strokeWidth="22"
        strokeLinecap="round"
        strokeDasharray="220"
        strokeDashoffset={220 * (1 - draw)}
      />
      <path
        d="M 25 25 Q 125 25 145 120"
        fill="none"
        stroke="#FFE14D"
        strokeWidth="12"
        strokeLinecap="round"
        strokeDasharray="220"
        strokeDashoffset={220 * (1 - draw)}
      />
      <polygon
        points="115,108 175,102 150,152"
        fill="#FFE14D"
        stroke="#111111"
        strokeWidth="6"
        opacity={draw > 0.6 ? 1 : 0}
      />
    </svg>
  );
};

const AnimatedStamp: React.FC<{ kind: "check" | "cross" }> = ({ kind }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({
    frame: Math.max(0, frame - 12),
    fps,
    config: { damping: 10, stiffness: 200 },
  });
  const isCheck = kind === "check";

  return (
    <div
      style={{
        position: "absolute",
        bottom: 430,
        right: 72,
        transform: `scale(${pop})`,
      }}
    >
      <svg width="136" height="136" viewBox="0 0 136 136">
        <circle
          cx="68"
          cy="68"
          r="56"
          fill={isCheck ? "#2ECC71" : "#FF4D4F"}
          stroke="#111111"
          strokeWidth="8"
        />
        {isCheck ? (
          <path
            d="M 42 70 L 60 88 L 96 48"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth="12"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ) : (
          <path
            d="M 46 46 L 90 90 M 90 46 L 46 90"
            fill="none"
            stroke="#FFFFFF"
            strokeWidth="12"
            strokeLinecap="round"
          />
        )}
      </svg>
    </div>
  );
};

const SceneSlide: React.FC<{ scene: SceneItem; durationInFrames: number }> = ({
  scene,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames)], [0, 1], {
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.25, 0.1, 0.25, 1.0),
  });

  const cam = scene.camera || "zoom_in";
  let scale = 1.06;
  let tx = 0;
  let ty = 0;

  if (cam === "zoom_in") {
    scale = interpolate(progress, [0, 1], [1.04, 1.15]);
  } else if (cam === "zoom_out") {
    scale = interpolate(progress, [0, 1], [1.16, 1.04]);
  } else if (cam === "pan_left") {
    scale = 1.14;
    tx = interpolate(progress, [0, 1], [38, -38]);
  } else if (cam === "pan_right") {
    scale = 1.14;
    tx = interpolate(progress, [0, 1], [-38, 38]);
  } else if (cam === "dramatic_push") {
    scale = interpolate(progress, [0, 1], [1.05, 1.22]);
    ty = interpolate(progress, [0, 1], [14, -18]);
  }

  if (scene.shake && frame < 18) {
    const decay = 1 - frame / 18;
    tx += Math.sin(frame * 2.7) * 14 * decay;
    ty += Math.cos(frame * 3.1) * 10 * decay;
  }

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0F19", overflow: "hidden" }}>
      <Img
        src={staticFile(scene.image)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `translate(${tx}px, ${ty}px) scale(${scale})`,
          transformOrigin: "center center",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 18%, rgba(0,0,0,0) 68%, rgba(0,0,0,0.58) 100%)",
          pointerEvents: "none",
        }}
      />
      <ParticleFX fx={scene.fx} />
      {scene.timeskip ? <TimeSkipPill label={scene.timeskip} /> : null}
      {scene.badge ? (
        <AnimatedBadge
          text={scene.badge}
          colorKey={scene.badge_color}
          pos={scene.badge_pos}
        />
      ) : null}
      {scene.gauge_label ? (
        <AnimatedGauge
          label={scene.gauge_label}
          value={scene.gauge_value ?? 70}
        />
      ) : null}
      {scene.arrow ? <AnimatedArrow /> : null}
      {scene.check ? <AnimatedStamp kind="check" /> : null}
      {scene.cross ? <AnimatedStamp kind="cross" /> : null}
    </AbsoluteFill>
  );
};

const SubtitleLayer: React.FC<{ subtitles: SubtitleGroup[] }> = ({
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;

  const activeGroup = subtitles.find((g) => t >= g.start && t <= g.end + 0.08);
  if (!activeGroup) return null;

  const groupStartFrame = Math.floor(activeGroup.start * fps);
  const pop = spring({
    frame: Math.max(0, frame - groupStartFrame),
    fps,
    config: { damping: 14, stiffness: 240, mass: 0.6 },
  });
  const scale = interpolate(pop, [0, 1], [0.88, 1]);

  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        right: 56,
        bottom: 240,
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        gap: "12px 18px",
        transform: `scale(${scale})`,
        pointerEvents: "none",
      }}
    >
      {activeGroup.words.map((w, idx) => {
        const isActive = t >= w.start - 0.03 && t <= w.end + 0.06;
        return (
          <span
            key={idx}
            style={{
              fontFamily: FONT_STACK,
              fontSize: 66,
              fontWeight: 900,
              color: isActive ? "#FFE14D" : "#FFFFFF",
              transform: isActive ? "scale(1.1)" : "scale(1)",
              display: "inline-block",
              lineHeight: 1.15,
              WebkitTextStroke: "4px #111111",
              paintOrder: "stroke fill",
              textShadow:
                "0 6px 0 #111111, 0 12px 24px rgba(0,0,0,0.65)",
            }}
          >
            {w.text}
          </span>
        );
      })}
    </div>
  );
};

const getPresentation = (kind: string | undefined, idx: number) => {
  const mode = kind || ["slide_right", "fade", "wipe_left", "slide_up"][idx % 4];
  if (mode === "fade") return fade();
  if (mode === "wipe_left") return wipe({ direction: "from-left" });
  if (mode === "slide_up") return slide({ direction: "from-bottom" });
  return slide({ direction: "from-right" });
};

export const ShortVideo: React.FC<ShortVideoProps> = ({
  scenes,
  subtitles,
  totalFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progressPct = Math.min(100, (frame / Math.max(1, totalFrames)) * 100);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0B0F19" }}>
      <TransitionSeries>
        {scenes.map((scene, idx) => {
          const isLast = idx === scenes.length - 1;
          const startF = Math.round(scene.start * fps);
          const endF = isLast ? totalFrames : Math.round(scene.end * fps);
          const baseDur = Math.max(24, endF - startF);
          const seqDur = isLast ? baseDur : baseDur + TRANS_FRAMES;

          return (
            <React.Fragment key={scene.id}>
              <TransitionSeries.Sequence durationInFrames={seqDur}>
                <SceneSlide scene={scene} durationInFrames={seqDur} />
              </TransitionSeries.Sequence>
              {!isLast ? (
                <TransitionSeries.Transition
                  presentation={getPresentation(scene.transition, idx)}
                  timing={
                    idx % 2 === 0
                      ? springTiming({
                          config: { damping: 200 },
                          durationInFrames: TRANS_FRAMES,
                        })
                      : linearTiming({ durationInFrames: TRANS_FRAMES })
                  }
                />
              ) : null}
            </React.Fragment>
          );
        })}
      </TransitionSeries>

      <SubtitleLayer subtitles={subtitles} />

      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 10,
          backgroundColor: "rgba(255,255,255,0.18)",
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: "100%",
            backgroundColor: "#FFE14D",
            boxShadow: "0 0 14px rgba(255,225,77,0.85)",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

const DEFAULT_PROPS: ShortVideoProps = {
  title: "Preview",
  fps: 30,
  totalFrames: 900,
  scenes: [],
  subtitles: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ShortVideo"
      component={ShortVideo}
      durationInFrames={900}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={DEFAULT_PROPS}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(30, props.totalFrames || 900),
        fps: props.fps || 30,
        width: 1080,
        height: 1920,
      })}
    />
  );
};

registerRoot(RemotionRoot);
