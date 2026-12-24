export interface Example {
  text_en: string;
  text_ar: string | null;
  timestamp: number | null;
  video_id: string;
  video_title: string;
  video_index: number | null;
}

export interface Word {
  lemma: string;
  forms: string[];
  pos: string[];
  meaning_en: string;
  meaning_ar: string;
  examples: Example[];
  videos: string[];
  frequency: number;
  status: string;
  review_notes: string[];
}

export interface VideoInfo {
  id: string;
  index: number | null;
  title: string;
  thumbnail: string | null;
  url: string | null;
  duration: number | null;
  words: number;
}

export interface WordsMeta {
  playlist_title: string | null;
  playlist_url: string | null;
  generated_at: string;
  videos: number;
  extraction_files: number;
  words: number;
  examples: number;
}

export interface WordsData {
  meta: WordsMeta;
  videos?: VideoInfo[];
  words: Word[];
}
