import { useMemo, useState } from "react";
import { useWordsData } from "../data/useWordsData";
import { useSearch } from "../hooks/useSearch";
import { collectVideos } from "../lib/videos";
import SearchBar from "../components/SearchBar";
import VideoFilter from "../components/VideoFilter";
import PosFilter from "../components/PosFilter";
import WordListItem from "../components/WordListItem";
import EmptyState from "../components/EmptyState";

export default function NotebookPage() {
  const { data, error, loading } = useWordsData();
  const [query, setQuery] = useState("");
  const [videoId, setVideoId] = useState("");
  const [pos, setPos] = useState("");

  const words = useMemo(() => data?.words ?? [], [data]);
  const videos = useMemo(() => collectVideos(words), [words]);
  const posOptions = useMemo(
    () => [...new Set(words.flatMap((word) => word.pos))].sort(),
    [words],
  );
  const results = useSearch(words, query, videoId, pos);
  const hasFilters = query !== "" || videoId !== "" || pos !== "";

  function clearFilters() {
    setQuery("");
    setVideoId("");
    setPos("");
  }

  return (
    <div>
      <section className="hero">
        <p className="eyebrow">Vocabulary notebook</p>
        <h1>Ibrahim Adel Vocab</h1>
        <p className="lede">
          Every word and example from the playlist, with a link back to the exact moment in the
          lesson.
        </p>
        {data && (
          <div className="stats">
            <div className="stat">
              <strong>{data.meta.words}</strong>
              <span>words</span>
            </div>
            <div className="stat">
              <strong>{data.meta.examples}</strong>
              <span>examples</span>
            </div>
            <div className="stat">
              <strong>{videos.length}</strong>
              <span>videos covered</span>
            </div>
          </div>
        )}
      </section>

      <section className="toolbar">
        <SearchBar value={query} onChange={setQuery} />
        <div className="filters">
          <VideoFilter videos={videos} value={videoId} onChange={setVideoId} />
          <PosFilter options={posOptions} value={pos} onChange={setPos} />
        </div>
      </section>

      {loading && <p className="muted">Loading words…</p>}

      {error && (
        <EmptyState
          title="Could not load the notebook data"
          body={`${error}. Run scripts/sync-data.ps1 to copy data/words.json into dashboard/public/data/.`}
        />
      )}

      {!loading && !error && (
        <>
          <div className="results-row">
            <span>
              {results.length} of {words.length} words
            </span>
            {hasFilters && (
              <button type="button" className="link-button" onClick={clearFilters}>
                Clear filters
              </button>
            )}
          </div>
          {results.length > 0 ? (
            <ul className="word-list">
              {results.map((word) => (
                <WordListItem key={word.lemma} word={word} />
              ))}
            </ul>
          ) : (
            <EmptyState title="No words match" body="Try a different search or clear the filters." />
          )}
        </>
      )}
    </div>
  );
}
