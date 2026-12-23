# Tafsir source assessment — PULANG

## Current decision

**No tafsir source is approved for database import or runtime use.** Do not create TAFSIR source rows or mark any verse eligible until provenance, redistribution rights, exact edition, references, and qualified review are documented.

## Candidate investigated: QuranEnc.com

Official references:
- API documentation: https://quranenc.com/id/home/api
- API OpenAPI specification: https://quranenc.com/openapi.json
- Republication terms: https://quranenc.com/id/home/api/terms
- Encyclopedia project and policies: https://quranenc.com/id/home/about/terms_and_policies

Findings:
1. The published API documentation and OpenAPI specification describe translation catalogues, surah/ayah translations, surah names, audio, and translation-note submission. They do not document a tafsir API endpoint or tafsir catalogue.
2. The published republication terms explicitly describe reuse of translation content and its conditions. They do not, in the material reviewed, explicitly grant redistribution rights for a separate tafsir dataset.
3. QuranEnc's website references scholarly works, but the existence of a work on a website is not by itself proof that its full text may be copied into PULANG's database.

Decision: QuranEnc may remain the verified translation provider for the Indonesian Sabiq edition under its stated translation terms. Do not infer that those same terms authorize bulk tafsir redistribution.

## Required before approving any tafsir source

- Exact publisher, author/editor, tafsir title, language, edition/version, and release date.
- Official source URL and stable per-ayah or range references.
- Exact license text or written permission explicitly allowing storage and redistribution in PULANG's application/database.
- Attribution text, copyright notice, and all restrictions.
- Original source package, retrieval timestamp, SHA-256 checksum, and an immutable retained copy.
- Qualified reviewer sign-off for the selected edition and reference mapping.

Use TAFSIR_INTAKE_TEMPLATE.yml for the evidence record. Until all fields are completed and independently checked, status must remain NOT_APPROVED.

## Safe interim design

- Keep tafsir rows at zero.
- Keep all verses and source rows unverified.
- Keep reflection generation fail-closed.
- Do not generate, paraphrase, summarize, or relabel LLM output as tafsir.
- If a future source is only available for live display, assess its API terms separately; do not store/cache its text without explicit rights.
