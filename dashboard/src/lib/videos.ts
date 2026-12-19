import type { VideoSummary, Word } from "../types";

export function collectVideos(words: Word[]): VideoSummary[] {
  const map = new Map<string, VideoSummary>();
  for (const word of words) {
    for (const example of word.examples) {
      if (!map.has(example.video_id)) {
        map.set(example.video_id, {
          id: example.video_id,
          title: example.video_title || example.video_id,
          index: example.video_index,
        });
      }
    }
  }
  return [...map.values()].sort((a, b) => (a.index ?? 999) - (b.index ?? 999));
}

export function wordsForVideo(words: Word[], videoId: string): Word[] {
  return words.filter((word) => word.videos.includes(videoId));
}
