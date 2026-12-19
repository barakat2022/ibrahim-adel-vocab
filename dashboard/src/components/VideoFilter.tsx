import type { VideoSummary } from "../types";

export default function VideoFilter({
  videos,
  value,
  onChange,
}: {
  videos: VideoSummary[];
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="select">
      <span className="select-label">Video</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">All videos</option>
        {videos.map((video) => (
          <option key={video.id} value={video.id}>
            {video.index !== null ? `${video.index}. ` : ""}
            {video.title}
          </option>
        ))}
      </select>
    </label>
  );
}
