import type { Example } from "../types";
import TimestampLink from "./TimestampLink";

export default function ExampleCard({
  example,
  showVideo = true,
}: {
  example: Example;
  showVideo?: boolean;
}) {
  return (
    <article className="example">
      <p className="example-en">{example.text_en}</p>
      {example.text_ar && (
        <p className="example-ar" dir="rtl" lang="ar">
          {example.text_ar}
        </p>
      )}
      <div className="example-foot">
        <TimestampLink videoId={example.video_id} timestamp={example.timestamp} />
        {showVideo && <span className="example-video">{example.video_title}</span>}
      </div>
    </article>
  );
}
