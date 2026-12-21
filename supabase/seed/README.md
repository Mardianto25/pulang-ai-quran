# QuranEnc Indonesian translation intake

This importer retrieves all 114 surahs from QuranEnc and stores records as **pending review**.

## Source and usage terms
- QuranEnc API: https://quranenc.com/id/home/api/terms
- QuranEnc republication terms: https://quranenc.com/id/home/about/terms_and_policies
- Tanzil Quran text license (if importing Tanzil text separately): https://tanzil.net/docs/Text_License

QuranEnc allows translation republication subject to its terms: no modification/addition/deletion, clear publisher/source attribution, version display, notifying the source of translation notes, and updating to the latest source version. Verify the exact Indonesian translation key and version from the live translations list before import.

## Find the Indonesian translation key
Open:
`https://quranenc.com/api/v1/translations/list/id?localization=id`
Choose the intended Indonesian translation entry and copy its exact `key` and `version`. Do not guess either value.

## Run through GitHub
1. Open repository → Actions.
2. Select **Import Quran dataset (review pending)**.
3. Click **Run workflow**.
4. Enter the exact translation key and version.
5. Run and inspect the summary.

The workflow uses existing GitHub secrets/variables:
- `SUPABASE_DB_JDBC_URL`
- `SUPABASE_DB_USERNAME`
- `SUPABASE_DB_PASSWORD`

## Safety and review
- Every imported verse remains `is_verified=false`.
- Every translation/Quran-text source row remains `verified=false`.
- No tafsir is invented or generated.
- No theme mapping is assigned automatically.
- Reflection endpoint continues returning `NO_VERIFIED_VERSE` until a qualified review approves the Arabic text, translation edition, tafsir references, and theme mappings.
- Do not publicly release a translation until its exact publisher, edition, and terms are recorded in the dataset manifest.
