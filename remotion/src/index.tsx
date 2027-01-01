import React from "react";
import {
  AbsoluteFill,
  Composition,
  interpolate,
  registerRoot,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { EpisodeScene } from "./EpisodeScene";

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

export type EpisodeVideoProps = {
  title: string;
  fps: number;
  totalFrames: number;
  subtitles: SubtitleGroup[];
};

const FONT_STACK =
  "'DejaVu Sans', 'Liberation Sans', 'Noto Sans', Arial, sans-serif";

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
    config: { damping: 14, stiffness: 250, mass: 0.55 },
  });
  const scale = interpolate(pop, [0, 1], [0.9, 1]);

  return (
    <div
      style={{
        position: "absolute",
        left: 52,
        right: 52,
        bottom: 215,
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        gap: "10px 16px",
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
              fontSize: 64,
              fontWeight: 900,
              color: isActive ? "#FFE14D" : "#FFFFFF",
              transform: isActive ? "scale(1.08)" : "scale(1)",
              display: "inline-block",
              lineHeight: 1.15,
              WebkitTextStroke: "4px #111111",
              paintOrder: "stroke fill",
              textShadow: "0 6px 0 #111111, 0 12px 22px rgba(0,0,0,0.65)",
            }}
          >
            {w.text}
          </span>
        );
      })}
    </div>
  );
};

export const EpisodeVideo: React.FC<EpisodeVideoProps> = ({
  subtitles,
  totalFrames,
}) => {
  const frame = useCurrentFrame();
  const progressPct = Math.min(100, (frame / Math.max(1, totalFrames)) * 100);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A", overflow: "hidden" }}>
      <EpisodeScene />
      <SubtitleLayer subtitles={subtitles} />
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 9,
          backgroundColor: "rgba(255,255,255,0.16)",
        }}
      >
        <div
          style={{
            width: `${progressPct}%`,
            height: "100%",
            backgroundColor: "#FFE14D",
            boxShadow: "0 0 12px rgba(255,225,77,0.85)",
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

const DEFAULT_PROPS: EpisodeVideoProps = {
  title: "Preview",
  fps: 30,
  totalFrames: 900,
  subtitles: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="EpisodeVideo"
      component={EpisodeVideo}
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
