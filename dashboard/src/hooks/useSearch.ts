import { useMemo } from "react";
import type { Word } from "../types";
import { normalize } from "../lib/format";

export function useSearch(words: Word[], query: string, videoId: string, pos: string): Word[] {
  return useMemo(() => {
    const tokens = normalize(query).split(" ").filter(Boolean);
    return words.filter((word) => {
      if (videoId && !word.videos.includes(videoId)) return false;
      if (pos && !word.pos.includes(pos)) return false;
      if (tokens.length === 0) return true;
      const haystack = normalize(
        [
          word.lemma,
          ...word.forms,
          ...word.pos,
          word.meaning_en,
          word.meaning_ar,
          ...word.examples.flatMap((example) => [example.text_en, example.text_ar ?? ""]),
        ].join(" "),
      );
      return tokens.every((token) => haystack.includes(token));
    });
  }, [words, query, videoId, pos]);
}
