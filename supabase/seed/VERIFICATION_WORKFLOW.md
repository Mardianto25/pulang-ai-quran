# Dataset intake and verification workflow

This directory is an intake contract, not a source of Qur'anic text. No sample ayah, translation, or tafsir is fabricated here.

## Required files for a future import
- `manifest.yml`: exact publisher, dataset release, source URL, license/permission, script convention, edition metadata, review and approval record.
- Source data files obtained from the publisher under the stated license.
- A checksum file (SHA-256) for every source file.
- A review report documenting Arabic text comparison, translation edition comparison, tafsir citation checks, and reviewer sign-off.

## Gate 1 — provenance and rights
Do not import a dataset until the exact publisher and edition are identified and redistribution into this application/database is permitted. A publicly accessible website or API does not automatically grant redistribution rights. Keep the license text or written permission with the release record.

## Gate 2 — content integrity
- Preserve the publisher's Arabic script convention and Unicode characters.
- Validate all 114 surah identifiers and expected ayah numbering against the approved edition.
- Reject missing, duplicate, out-of-range, or malformed records.
- Never normalize or rewrite Arabic text silently.
- Keep translation text and edition metadata exactly as supplied.
- Every tafsir reference must resolve to the stated edition and location; do not substitute AI-generated commentary.

## Gate 3 — human review
A qualified reviewer must approve Arabic text, translation, tafsir references, and each theme mapping. Record reviewer role, date, and approval evidence. Automated checks are necessary but do not constitute religious/content verification.

## Gate 4 — database import
Only approved records may be imported. Set:
- `quran_verses.is_verified = true` after Arabic and translation validation and review.
- matching `verse_sources.verified = true` only for reviewed source records.
- `verse_themes.reviewed = true` only after each mapping is approved.

The backend additionally requires a verified translation source matching `quran_verses.translation_source`, a verified tafsir source, and a reviewed theme mapping.

## Fail-closed rules
- Missing/unclear license or permission: reject.
- Unknown edition or script convention: reject.
- Any mismatch in ayah numbering/text: quarantine the release for review.
- Missing tafsir reference or unreviewed theme mapping: keep the verse ineligible.
- Never create fallback ayat, translations, or tafsir with an LLM.

## Current state
The production database currently has no verified verse records. The application must continue returning `NO_VERIFIED_VERSE` until a complete approved release is imported.
