import { useMemo } from "react";
import { Link, useParams } from "react-router-dom";
import { useWordsData } from "../data/useWordsData";
import { getVideos } from "../lib/videos";
import { formatDuration } from "../lib/format";
import Badge from "../components/Badge";
import ExampleCard from "../components/ExampleCard";
import EmptyState from "../components/EmptyState";
import YouTubeEmbed from "../components/YouTubeEmbed";

function anchor(index: number): string {
  return `word-${index}`;
}

export default function VideoPage() {
  const { videoId = "" } = useParams();
  const { data, error, loading } = useWordsData();

  const words = useMemo(
    () => (data?.words ?? []).filter((word) => word.videos.includes(videoId)),
    [data, videoId],
  );
  const summary = useMemo(
    () => getVideos(data).find((video) => video.id === videoId),
    [data, videoId],
  );
  const totalExamples = words.reduce(
    (sum, word) => sum + word.examples.filter((example) => example.video_id === videoId).length,
    0,
  );

  if (loading) return <p className="muted">Loading…</p>;
  if (error) return <EmptyState title="Could not load the notebook data" body={error} />;
  if (!summary) return <EmptyState title="This video has no words yet" />;

  return (
    <article className="video-page">
      <Link to="/videos" className="back-link no-print">
        ← Videos
      </Link>
      <header className="page-head video-head">
        <p className="eyebrow">{summary.index !== null ? `Video ${summary.index}` : "Video"}</p>
        <h1 dir="auto">{summary.title}</h1>
        <p className="lede">
          {words.length} {words.length === 1 ? "word" : "words"} · {totalExamples}{" "}
          {totalExamples === 1 ? "example" : "examples"}
          {summary.duration !== null && ` · ${formatDuration(summary.duration)}`}
        </p>
        <div className="video-actions no-print">
          <a className="button" href={`https://youtu.be/${videoId}`} target="_blank" rel="noreferrer">
            Open on YouTube
          </a>
          <button type="button" className="button button-ghost" onClick={() => window.print()}>
            Print / PDF
          </button>
        </div>
      </header>

      <div className="no-print">
        <YouTubeEmbed videoId={videoId} title={summary.title} />
      </div>

      {words.length > 0 && (
        <details className="video-toc no-print" open>
          <summary>
            Words in this lesson <span className="muted">({words.length})</span>
          </summary>
          <div className="video-toc-chips">
            {words.map((word, index) => (
              <a key={word.lemma} href={`#${anchor(index)}`} className="chip">
                {word.lemma}
              </a>
            ))}
          </div>
        </details>
      )}

      <div className="video-words">
        {words.map((word, index) => (
          <section key={word.lemma} id={anchor(index)} className="video-word">
            <div className="video-word-head">
              <span className="video-word-index">{String(index + 1).padStart(2, "0")}</span>
              <h2>
                <Link to={`/words/${encodeURIComponent(word.lemma)}`}>{word.lemma}</Link>
                {word.pos.map((pos) => (
                  <Badge key={pos}>{pos}</Badge>
                ))}
              </h2>
            </div>
            <p className="video-word-meaning">
              {word.meaning_ar && (
                <span className="meaning-ar" dir="auto" lang="ar">
                  {word.meaning_ar}
                </span>
              )}
              {word.meaning_en && <span className="meaning-en">{word.meaning_en}</span>}
            </p>
            {word.examples
              .filter((example) => example.video_id === videoId)
              .map((example, exampleIndex) => (
                <ExampleCard key={exampleIndex} example={example} showVideo={false} />
              ))}
          </section>
        ))}
      </div>
    </article>
  );
}
