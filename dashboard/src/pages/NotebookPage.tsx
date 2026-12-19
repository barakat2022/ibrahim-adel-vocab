import { useMemo, useState } from "react";
import { useWordsData } from "../data/useWordsData";
import { useSearch } from "../hooks/useSearch";
import { collectVideos } from "../lib/videos";
import SearchBar from "../components/SearchBar";
import VideoFilter from "../components/VideoFilter";
import PosFilter from "../components/PosFilter";
import WordListItem from "../components/WordListItem";
import EmptyState from "../components/EmptyState";

type SortOption = "az" | "frequency" | "lesson";

export default function NotebookPage() {
  const { data, error, loading } = useWordsData();
  const [query, setQuery] = useState("");
  const [videoId, setVideoId] = useState("");
  const [pos, setPos] = useState("");
  const [sort, setSort] = useState<SortOption>("az");

  const words = useMemo(() => data?.words ?? [], [data]);
  const videos = useMemo(() => collectVideos(words), [words]);
  const posOptions = useMemo(
    () => [...new Set(words.flatMap((word) => word.pos))].sort(),
    [words],
  );
  const results = useSearch(words, query, videoId, pos);
  const sorted = useMemo(() => {
    const list = [...results];
    if (sort === "az") list.sort((a, b) => a.lemma.localeCompare(b.lemma));
    if (sort === "frequency")
      list.sort((a, b) => b.frequency - a.frequency || a.lemma.localeCompare(b.lemma));
    if (sort === "lesson")
      list.sort(
        (a, b) =>
          (a.examples[0]?.video_index ?? 999) - (b.examples[0]?.video_index ?? 999) ||
          (a.examples[0]?.timestamp ?? 0) - (b.examples[0]?.timestamp ?? 0),
      );
    return list;
  }, [results, sort]);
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
          <div className="filter-group">
            <VideoFilter videos={videos} value={videoId} onChange={setVideoId} />
            <label className="select">
              <span className="select-label">Sort</span>
              <select value={sort} onChange={(event) => setSort(event.target.value as SortOption)}>
                <option value="az">A → Z</option>
                <option value="frequency">Most examples</option>
                <option value="lesson">Lesson order</option>
              </select>
            </label>
          </div>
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
              {sorted.length} of {words.length} words
            </span>
            {hasFilters && (
              <button type="button" className="link-button" onClick={clearFilters}>
                Clear filters
              </button>
            )}
          </div>
          {sorted.length > 0 ? (
            <ul className="word-list">
              {sorted.map((word) => (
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
