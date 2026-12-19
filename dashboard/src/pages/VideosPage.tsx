import { useMemo } from "react";
import { Link } from "react-router-dom";
import { useWordsData } from "../data/useWordsData";
import { collectVideos, wordsForVideo } from "../lib/videos";
import EmptyState from "../components/EmptyState";

export default function VideosPage() {
  const { data, error, loading } = useWordsData();
  const words = useMemo(() => data?.words ?? [], [data]);
  const videos = useMemo(
    () =>
      collectVideos(words).map((video) => {
        const lessonWords = wordsForVideo(words, video.id);
        return { ...video, count: lessonWords.length, preview: lessonWords.slice(0, 4) };
      }),
    [words],
  );

  return (
    <section>
      <header className="page-head">
        <p className="eyebrow">Library</p>
        <h1>Videos</h1>
        <p className="lede">
          Every lesson that has words in the notebook so far. Open a lesson to watch it and read
          its words below.
        </p>
      </header>

      {loading && <p className="muted">Loading…</p>}
      {error && <EmptyState title="Could not load the notebook data" body={error} />}

      {!loading && !error && (
        <div className="video-grid">
          {videos.map((video) => (
            <Link key={video.id} to={`/videos/${video.id}`} className="video-card">
              <span className="video-card-top">
                <span className="video-index">
                  {video.index !== null ? String(video.index).padStart(2, "0") : "··"}
                </span>
                <span className="video-meta">
                  {video.count} {video.count === 1 ? "word" : "words"}
                </span>
              </span>
              <span className="video-title">{video.title}</span>
              <span className="video-preview">
                {video.preview.map((word) => (
                  <span key={word.lemma} className="video-preview-word">
                    {word.lemma}
                  </span>
                ))}
              </span>
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
