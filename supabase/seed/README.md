# Quran dataset intake and source policy

## Current database state
- Indonesian translation: QuranEnc, key `indonesian_sabiq`, version `1.1.3`.
- 6,236 ayat imported as pending review.
- QuranEnc `indonesian_sabiq` v1.1.3 passed exact read-only comparison against the live QuranEnc API: 6,236/6,236 matches, 0 issues (GitHub Actions run `51265687566`). Human content review is still pending.
- Arabic payload was replaced with the official Tanzil Uthmani download and passed a read-only exact database audit: 6,236/6,236 ayat matched the pinned Tanzil file SHA-256 `4b91f9e6e8ac645d039e4ed85b3be492e795232a31cd22d668ac58238722e26f`; 0 issues. Independent qualified content review is still pending.
- No tafsir edition is approved or imported.
- No verse, source, or theme mapping is marked verified.

## Translation source: QuranEnc
- API documentation: https://quranenc.com/en/home/api/
- Terms: https://quranenc.com/id/home/api/terms
- Live Indonesian catalog: https://quranenc.com/api/v1/translations/list/id?localization=id

QuranEnc's API documentation describes the translation catalog and per-surah translation endpoint. Its republication terms require verbatim content (no modification/addition/deletion), clear publisher/source attribution, version display, notifying QuranEnc about translation notes, and updating to the latest issued version. The importer checks the requested key/version against the live catalog before import.

Required display attribution:
`Sumber terjemahan: QuranEnc.com — Indonesian Sabiq, versi 1.1.3.`
Do not silently edit the translation content. Any application commentary must be stored separately from the source translation.

## Arabic Quran text: preferred canonical source
Tanzil Project publishes Uthmani Quran text under Creative Commons Attribution 3.0:
- License and mandatory notice: https://tanzil.net/docs/Text_License
- Download page and terms: https://tanzil.net/pub/download/index.php
- Updates: https://tanzil.net/updates/

Tanzil terms allow verbatim copying/distribution, prohibit changing the text, require clearly identifying Tanzil Project and linking to tanzil.net, and require reproducing the copyright notice in copies/derivative files containing a substantial portion.

Required notice (preserve verbatim from Tanzil's current license page):
```text
Tanzil Quran Text
Copyright (C) 2007-2021 Tanzil Project
License: Creative Commons Attribution 3.0

This copy of the Quran text is carefully produced, highly
verified and continuously monitored by a group of specialists
in Tanzil Project.

TERMS OF USE:
- Permission is granted to copy and distribute verbatim copies
  of this text, but CHANGING IT IS NOT ALLOWED.
- This Quran text can be used in any website or application,
  provided that its source (Tanzil Project) is clearly indicated,
  and a link is made to tanzil.net to enable users to keep
  track of changes.
- This copyright notice shall be included in all verbatim copies
  of the text, and shall be reproduced appropriately in all files
  derived from or containing substantial portion of this text.

Please check updates at: http://tanzil.net/updates/
```

Before importing Tanzil text:
1. Download the Uthmani edition from Tanzil's official download page and accept/read its terms there.
2. Preserve the downloaded original file unchanged and record its SHA-256 checksum, download date, selected text options, and source URL.
3. Validate 114 surahs and 6,236 sequential ayah coordinates.
4. Compare the downloaded text byte-for-byte/codepoint-for-codepoint with the stored Arabic payload after parsing only the file's record separators. Do not normalize Arabic Unicode, remove marks, or rewrite characters.
5. Quarantine any mismatch for qualified review. Do not silently overwrite the current Arabic text.
6. Only after a successful source match, update source metadata to Tanzil and record the exact edition/release and checksum. Keep the row unverified until the required human review is complete.

The current Arabic rows must not be described as Tanzil-derived until that comparison has been performed.

## Tafsir source gate
No tafsir content is currently approved. Do not scrape or import tafsir from an arbitrary website/GitHub repository.

A tafsir dataset can be accepted only when all of these are recorded:
- publisher/author and exact tafsir title/edition;
- official source URL and stable ayah/page/volume reference;
- explicit license or written permission allowing storage and redistribution in this application/database;
- exact attribution text and any required notices;
- checksum and retrieval date for the source package;
- qualified reviewer and review evidence.

A public website or downloadable file does not automatically grant redistribution rights. Do not paraphrase tafsir with an LLM and label it as a source. Until an approved tafsir edition exists, the backend must keep reflection generation fail-closed.

## Review gates
- Arabic text: provenance, exact edition, integrity comparison, and qualified review.
- Translation: live key/version, verbatim content, attribution, and qualified review.
- Tafsir: rights, exact references, attribution, and qualified review.
- Themes: each verse-theme mapping reviewed individually.

The importer leaves all records pending review. Never set `is_verified=true`, `verse_sources.verified=true`, or `verse_themes.reviewed=true` merely because automated checks pass.
