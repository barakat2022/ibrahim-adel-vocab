import { useEffect, useState } from "react";
import type { WordsData } from "../types";

interface WordsState {
  data: WordsData | null;
  error: string | null;
  loading: boolean;
}

export function useWordsData(): WordsState {
  const [data, setData] = useState<WordsData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(`${import.meta.env.BASE_URL}data/words.json`)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<WordsData>;
      })
      .then((json) => {
        if (!cancelled) setData(json);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return { data, error, loading: !data && !error };
}
