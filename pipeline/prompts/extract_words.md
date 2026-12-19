# Task: extract vocabulary from an English-teaching video

You are building a vocabulary notebook from a YouTube lesson by Ibrahim Adel (English teaching, mixed English/Arabic speech). The transcript chunk is at the bottom, one cue per line prefixed with its `[HH:MM:SS]` start time.

## Output

Return ONE JSON object and nothing else (no markdown fences, no comments), matching exactly:

```json
{
  "video_id": "{{VIDEO_ID}}",
  "entries": [
    {
      "word": "surface form as heard",
      "lemma": "dictionary form, lowercase",
      "pos": "noun",
      "meaning_en": "short English definition",
      "meaning_ar": "short Arabic gloss or null",
      "examples": [
        {
          "quote": "exact sentence copied verbatim from the transcript",
          "timestamp_hint": "00:12:34"
        }
      ]
    }
  ]
}
```

Save the answer as `data/extractions/{{VIDEO_ID}}.chunk_{{CHUNK_INDEX}}.json` (chunk index padded to two digits, as in the prompt file name).

## What to extract

Extract the vocabulary the teacher actually teaches: words, phrases, idioms and phrasal verbs that are presented, defined, translated, spelled out, repeated for practice, or used as the target example.

Signals: "X means ...", "the word X", "we say X when ...", "X in Arabic is ...", pronunciation drills, "for example ...", a word repeated several times while explaining it.

Skip function words (the, of, is, and ...) and ordinary words that just carry the sentence. Prefer fewer, high-confidence entries over noise. One entry per lemma: merge inflected forms and put the surface forms you saw in `word`.

## Rules

- `meaning_ar`: short, natural gloss (MSA is fine); use `null` if you are not sure.
- Every example must be a verbatim quote from the transcript chunk (copy the words exactly as they appear after the `[HH:MM:SS]` prefix; do not paraphrase, do not invent).
- `timestamp_hint`: the `[HH:MM:SS]` of the line where the quote starts.
- 1 to 3 examples per entry, each from a different moment when possible.
- `pos` must be one of: noun, verb, adjective, adverb, phrase, idiom, phrasal verb, preposition, conjunction, pronoun, interjection, determiner, number, other.
- Do not invent words or examples that are not in the chunk.
- If the chunk contains no teachable vocabulary, return `"entries": []`.

## Context

- Playlist video {{VIDEO_INDEX}}: "{{VIDEO_TITLE}}"
- Video id: {{VIDEO_ID}}
- Chunk {{CHUNK_INDEX}} of {{CHUNK_COUNT}}

## Transcript

{{TRANSCRIPT}}
