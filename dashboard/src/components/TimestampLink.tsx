import { formatTimestamp, youtubeUrl } from "../lib/format";

export default function TimestampLink({
  videoId,
  timestamp,
}: {
  videoId: string;
  timestamp: number | null;
}) {
  const url = youtubeUrl(videoId, timestamp);
  if (!url) return <span className="timestamp timestamp-missing">timestamp not matched</span>;
  return (
    <a className="timestamp" href={url} target="_blank" rel="noreferrer" title="Open this moment on YouTube">
      <svg viewBox="0 0 16 16" width="11" height="11" aria-hidden="true">
        <path d="M4 2.5v11l9-5.5-9-5.5Z" fill="currentColor" />
      </svg>
      {formatTimestamp(timestamp)}
    </a>
  );
}
