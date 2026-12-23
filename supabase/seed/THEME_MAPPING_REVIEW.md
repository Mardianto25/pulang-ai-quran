# Verse-theme mapping review — PULANG

## Current status

The production database currently has eight theme definitions and zero verse-theme mappings. No ayah-to-theme association is approved.

## Themes currently defined

| Code | Name | Scope to review |
|---|---|---|
| hope | Harapan | Hope, optimism, and not despairing |
| patience | Kesabaran | Patience and steadfastness |
| gratitude | Syukur | Gratitude and recognizing blessings |
| family | Keluarga | Family relationships and responsibilities |
| anxiety | Kecemasan | Fear, worry, and tranquility |
| purpose | Tujuan hidup | Meaning, direction, and responsibility |
| loss | Kehilangan | Grief and loss |
| forgiveness | Memaafkan | Forgiveness and controlling anger |

These descriptions are application taxonomy labels, not Qur'anic interpretations or scholarly rulings.

## Review procedure

1. A qualified reviewer proposes a candidate ayah or ayah range using an identified, approved source.
2. Record the exact surah/ayah coordinates, source URL, source excerpt/reference, and a short rationale. Keep source text verbatim.
3. Review the surrounding ayat and relevant context; do not classify from an isolated keyword or translation snippet alone.
4. A qualified reviewer records their role, name, date, decision, and rationale in THEME_MAPPING_REVIEW_TEMPLATE.csv.
5. Reject or defer uncertain mappings. One ayah may have multiple themes only when each association has its own documented rationale and approval.
6. Only approved rows may be inserted into verse_themes with reviewed=true. Candidate rows must remain outside the production table.

## Prohibited shortcuts

- Do not generate mappings at scale using an LLM and mark them reviewed.
- Do not use keyword matching as religious/content validation.
- Do not mark an entire theme or surah as reviewed based on a sample.
- Do not infer tafsir from translation alone.
- Do not change quran_verses.is_verified or verse_sources.verified as a side effect of theme review.

## Runtime gate

Reflection generation requires a verified verse, a matching verified translation source, a verified tafsir source, and a reviewed mapping for the selected theme. Keep the service fail-closed until all conditions are met.

## Evidence file

Use THEME_MAPPING_REVIEW_TEMPLATE.csv for the human review record. Import only rows with an explicit approval decision and reviewer evidence.
