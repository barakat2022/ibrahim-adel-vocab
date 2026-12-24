import { useMemo } from "react";
import { Link } from "react-router-dom";
import { useWordsData } from "../data/useWordsData";
import { getVideos, wordsForVideo } from "../lib/videos";
import { formatDuration } from "../lib/format";
import EmptyState from "../components/EmptyState";
import VideoThumb from "../components/VideoThumb";

export default function VideosPage() {
  const { data, error, loading } = useWordsData();
  const words = useMemo(() => data?.words ?? [], [data]);
  const videos = useMemo(
    () =>
      getVideos(data).map((video) => {
        const lessonWords = wordsForVideo(words, video.id);
        return { ...video, count: lessonWords.length, preview: lessonWords.slice(0, 4) };
      }),
    [data, words],
  );

  return (
    <section>
      <header className="page-head">
        <p className="eyebrow">Library</p>
        <h1>Videos</h1>
        <p className="lede">
          Every lesson in the playlist. Open a lesson to watch it and read its words below.
        </p>
      </header>

      {loading && <p className="muted">Loading…</p>}
      {error && <EmptyState title="Could not load the notebook data" body={error} />}

      {!loading && !error && (
        <div className="video-grid">
          {videos.map((video) => (
            <Link key={video.id} to={`/videos/${video.id}`} className="video-card">
              <span className="video-card-thumb">
                <VideoThumb videoId={video.id} />
                {video.index !== null && (
                  <span className="video-badge video-badge-index">
                    {String(video.index).padStart(2, "0")}
                  </span>
                )}
                {video.duration !== null && (
                  <span className="video-badge video-badge-duration">
                    {formatDuration(video.duration)}
                  </span>
                )}
              </span>
              <span className="video-card-body">
                <span className="video-title" dir="auto">
                  {video.title}
                </span>
                <span className="video-meta">
                  {video.count} {video.count === 1 ? "word" : "words"}
                </span>
                <span className="video-preview">
                  {video.preview.map((word) => (
                    <span key={word.lemma} className="video-preview-word">
                      {word.lemma}
                    </span>
                  ))}
                </span>
              </span>
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
