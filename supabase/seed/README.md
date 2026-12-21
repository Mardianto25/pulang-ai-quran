# Verified Qur'an dataset import

No Qur'anic text is included in the repository seed because source, edition, licensing, script convention, and independent verification must be confirmed first.

Import pipeline requirements:
1. Load surah/ayah Arabic text and translation from an approved dataset.
2. Record the exact dataset version and translation source.
3. Add a `verse_sources` row for each translation and tafsir reference.
4. Mark source rows `verified=true` only after review.
5. Mark `quran_verses.is_verified=true` only after Arabic and translation validation.
6. Add theme mappings to `verse_themes` and set `reviewed=true` only after a qualified reviewer approves each mapping.

The backend only retrieves verses with verified Arabic/translation data, a verified translation source, a verified tafsir source, and a reviewed theme mapping.
