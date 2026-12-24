import { useEffect, useState } from "react";
import { thumbnailUrl } from "../lib/videos";

const FALLBACKS: Array<"max" | "hq" | "mq"> = ["max", "hq", "mq"];

export default function VideoThumb({
  videoId,
  className = "",
}: {
  videoId: string;
  className?: string;
}) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    setStep(0);
  }, [videoId]);

  const quality = FALLBACKS[Math.min(step, FALLBACKS.length - 1)];

  return (
    <img
      className={`video-thumb ${className}`}
      src={thumbnailUrl(videoId, quality)}
      alt=""
      loading="lazy"
      decoding="async"
      onError={() => {
        if (step < FALLBACKS.length - 1) setStep(step + 1);
      }}
    />
  );
}
