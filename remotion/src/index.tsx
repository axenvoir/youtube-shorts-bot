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
import { FONT, INK } from "./StudioKit";

type SubtitleWord = {
  text: string;
  start: number;
  end: number;
};

type SubtitleGroup = {
  start: number;
  end: number;
  words: SubtitleWord[];
};

type EpisodeVideoProps = {
  fps: number;
  totalFrames: number;
  subtitles: SubtitleGroup[];
};

const SUBSCRIBE_SECONDS = 2.2;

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
  const scale = interpolate(pop, [0, 1], [0.92, 1]);

  return (
    <div
      style={{
        position: "absolute",
        left: 56,
        right: 112,
        bottom: 340,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          display: "inline-flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "center",
          gap: "8px 26px",
          padding: "14px 28px",
          borderRadius: 26,
          backgroundColor: "rgba(15, 23, 42, 0.78)",
          border: `4px solid ${INK}`,
          boxShadow: `0 8px 0 ${INK}, 0 14px 26px rgba(0,0,0,0.45)`,
          transform: `scale(${scale})`,
        }}
      >
        {activeGroup.words.map((w, idx) => {
          const isActive = t >= w.start - 0.03 && t <= w.end + 0.06;
          return (
            <span
              key={idx}
              style={{
                fontFamily: FONT,
                fontSize: 58,
                fontWeight: 900,
                color: isActive ? "#FFE14D" : "#FFFFFF",
                transform: isActive ? "scale(1.07)" : "scale(1)",
                display: "inline-block",
                lineHeight: 1.15,
                WebkitTextStroke: "3px #111111",
                paintOrder: "stroke fill",
              }}
            >
              {w.text}
            </span>
          );
        })}
      </div>
    </div>
  );
};

const SubscribePill: React.FC<{ totalFrames: number }> = ({ totalFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const localFrame = frame - (totalFrames - Math.round(SUBSCRIBE_SECONDS * fps));
  if (localFrame < 0) return null;

  const pop = spring({
    frame: localFrame,
    fps,
    config: { damping: 12, stiffness: 190 },
  });
  return (
    <div
      style={{
        position: "absolute",
        left: "50%",
        top: 1415,
        transform: `translate(-50%, -50%) scale(${pop})`,
        backgroundColor: "#FF0033",
        color: "#FFFFFF",
        border: `4px solid ${INK}`,
        borderRadius: 999,
        padding: "10px 34px",
        fontFamily: FONT,
        fontSize: 34,
        fontWeight: 900,
        boxShadow: `0 6px 0 ${INK}`,
        whiteSpace: "nowrap",
      }}
    >
      Daha fazlası için abone ol
    </div>
  );
};

const EpisodeVideo: React.FC<EpisodeVideoProps> = ({
  subtitles,
  totalFrames,
}) => {
  const frame = useCurrentFrame();
  const progressPct = Math.min(100, (frame / Math.max(1, totalFrames)) * 100);

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A", overflow: "hidden" }}>
      <EpisodeScene />
      <SubtitleLayer subtitles={subtitles} />
      <SubscribePill totalFrames={totalFrames} />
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
  fps: 30,
  totalFrames: 900,
  subtitles: [],
};

const RemotionRoot: React.FC = () => {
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
