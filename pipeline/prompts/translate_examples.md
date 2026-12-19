# Task: translate example sentences to Arabic

Input: a JSON file with a list of examples that have `text_en` and no `text_ar`.

## Output

Return ONE JSON object, no markdown fences:

```json
{
  "translations": [
    { "video_id": "...", "text_en": "exact original English", "text_ar": "الترجمة العربية" }
  ]
}
```

## Rules

- `text_en` must be copied exactly from the input so it can be matched back.
- Egyptian-friendly MSA, short and natural, keeping the meaning of the sentence in context.
- Do not translate names of people unless they have a common Arabic form.
- One translation per input example; keep the same order as the input.
