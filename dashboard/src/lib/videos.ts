import type { VideoInfo, Word, WordsData } from "../types";

/** Thumbnail URL on YouTube's image CDN (same source most YouTube sites use). */
export function thumbnailUrl(videoId: string, quality: "max" | "hq" | "mq" = "hq"): string {
  const name = quality === "max" ? "maxresdefault" : quality === "mq" ? "mqdefault" : "hqdefault";
  return `https://i.ytimg.com/vi/${videoId}/${name}.jpg`;
}

export function getVideos(data: WordsData | null): VideoInfo[] {
  if (!data) return [];
  if (data.videos && data.videos.length > 0) {
    return [...data.videos].sort((a, b) => (a.index ?? 999) - (b.index ?? 999));
  }
  // Fallback for older data files that do not have the `videos` array yet.
  const map = new Map<string, VideoInfo>();
  for (const word of data.words) {
    for (const example of word.examples) {
      if (!map.has(example.video_id)) {
        map.set(example.video_id, {
          id: example.video_id,
          index: example.video_index,
          title: example.video_title || example.video_id,
          thumbnail: null,
          url: null,
          duration: null,
          words: 0,
        });
      }
    }
  }
  return [...map.values()].sort((a, b) => (a.index ?? 999) - (b.index ?? 999));
}

export function wordsForVideo(words: Word[], videoId: string): Word[] {
  return words.filter((word) => word.videos.includes(videoId));
}
