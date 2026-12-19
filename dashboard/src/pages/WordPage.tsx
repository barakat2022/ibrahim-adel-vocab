import { useMemo } from "react";
import { Link, useParams } from "react-router-dom";
import { useWordsData } from "../data/useWordsData";
import type { Example } from "../types";
import Badge from "../components/Badge";
import ExampleCard from "../components/ExampleCard";
import EmptyState from "../components/EmptyState";

export default function WordPage() {
  const { lemma } = useParams();
  const { data, error, loading } = useWordsData();
  const decoded = decodeURIComponent(lemma ?? "");
  const word = data?.words.find((item) => item.lemma === decoded);

  const groups = useMemo(() => {
    const map = new Map<string, Example[]>();
    for (const example of word?.examples ?? []) {
      const list = map.get(example.video_id) ?? [];
      list.push(example);
      map.set(example.video_id, list);
    }
    return [...map.entries()].sort(
      (a, b) => (a[1][0].video_index ?? 999) - (b[1][0].video_index ?? 999),
    );
  }, [word]);

  if (loading) return <p className="muted">Loading…</p>;
  if (error) return <EmptyState title="Could not load the notebook data" body={error} />;
  if (!word) {
    return (
      <EmptyState
        title={`"${decoded}" is not in the notebook`}
        body="Go back to the notebook and search for it."
      />
    );
  }

  return (
    <article className="word-page">
      <Link to="/" className="back-link">
        ← Notebook
      </Link>
      <header className="word-hero">
        <h1 className="word-title">{word.lemma}</h1>
        <div className="word-badges">
          {word.pos.map((pos) => (
            <Badge key={pos}>{pos}</Badge>
          ))}
          <Badge tone="accent">
            {word.frequency} {word.frequency === 1 ? "example" : "examples"}
          </Badge>
        </div>
        {word.forms.length > 1 && <p className="word-forms">also: {word.forms.join(", ")}</p>}
        <div className="word-meanings">
          {word.meaning_ar && (
            <p className="meaning-ar" dir="rtl" lang="ar">
              {word.meaning_ar}
            </p>
          )}
          {word.meaning_en && <p className="meaning-en">{word.meaning_en}</p>}
        </div>
      </header>

      <section className="examples">
        <h2>Examples</h2>
        {groups.map(([videoId, examples]) => (
          <section key={videoId} className="example-group">
            <h3>
              <Link to={`/videos/${videoId}`}>{examples[0].video_title || videoId}</Link>
              {examples[0].video_index !== null && (
                <span className="muted"> · video {examples[0].video_index}</span>
              )}
            </h3>
            {examples.map((example, index) => (
              <ExampleCard key={`${videoId}-${index}`} example={example} showVideo={false} />
            ))}
          </section>
        ))}
      </section>
    </article>
  );
}
