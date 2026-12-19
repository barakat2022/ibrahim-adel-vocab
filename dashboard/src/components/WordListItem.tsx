import { Link } from "react-router-dom";
import type { Word } from "../types";
import Badge from "./Badge";

export default function WordListItem({ word }: { word: Word }) {
  return (
    <li className="word-item">
      <Link to={`/words/${encodeURIComponent(word.lemma)}`} className="word-link">
        <span className="word-main">
          <span className="word-lemma">{word.lemma}</span>
          {word.pos.map((pos) => (
            <Badge key={pos}>{pos}</Badge>
          ))}
        </span>
        <span className="word-meanings">
          {word.meaning_en && <span className="meaning-en">{word.meaning_en}</span>}
          {word.meaning_ar && (
            <span className="meaning-ar" dir="rtl" lang="ar">
              {word.meaning_ar}
            </span>
          )}
        </span>
        <span className="word-count">
          {word.frequency} {word.frequency === 1 ? "example" : "examples"}
        </span>
      </Link>
    </li>
  );
}
