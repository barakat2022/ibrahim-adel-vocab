import { Link } from "react-router-dom";
import type { Word } from "../types";
import Badge from "./Badge";

export default function WordListItem({ word }: { word: Word }) {
  const first = word.examples[0];
  return (
    <li className="word-item">
      <Link to={`/words/${encodeURIComponent(word.lemma)}`} className="word-link">
        <span className="word-head">
          <span className="word-lemma">{word.lemma}</span>
          {word.pos.map((pos) => (
            <Badge key={pos}>{pos}</Badge>
          ))}
          <span className="word-count">
            {word.frequency} {word.frequency === 1 ? "example" : "examples"}
          </span>
        </span>
        <span className="word-meanings">
          {word.meaning_ar && (
            <span className="meaning-ar" dir="auto" lang="ar">
              {word.meaning_ar}
            </span>
          )}
          {word.meaning_en && <span className="meaning-en">{word.meaning_en}</span>}
        </span>
        {first && (
          <span className="word-snippet">
            <span className="snippet-en">“{first.text_en}”</span>
            {first.text_ar && (
              <span className="snippet-ar" dir="auto" lang="ar">
                {first.text_ar}
              </span>
            )}
            {first.video_index !== null && (
              <span className="snippet-video">Video {first.video_index}</span>
            )}
          </span>
        )}
      </Link>
    </li>
  );
}
