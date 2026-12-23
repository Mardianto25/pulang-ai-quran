#!/usr/bin/env python3
"""Import QuranEnc Indonesian translation and Arabic payload as PENDING review.

No verse/source/theme row is marked verified by this importer. The translation
publisher's terms require verbatim republication, attribution, version display,
and updating to the publisher's latest version.
"""
import json
import os
import sys
import urllib.request
from urllib.parse import quote

try:
    import psycopg2
except ImportError:
    print("Missing psycopg2-binary. Install with: pip install psycopg2-binary", file=sys.stderr)
    raise

BASE = "https://quranenc.com/api/v1"
KEY = os.environ["QURANENC_TRANSLATION_KEY"].strip()
VERSION = os.environ["QURANENC_TRANSLATION_VERSION"].strip()
if not KEY or not VERSION:
    raise SystemExit("QURANENC_TRANSLATION_KEY and QURANENC_TRANSLATION_VERSION are required")

JDBC = os.environ["SUPABASE_DB_JDBC_URL"]
# Convert JDBC URL to libpq conninfo without printing credentials.
url = JDBC.removeprefix("jdbc:")
from urllib.parse import urlparse, parse_qs
parsed = urlparse(url)
params = parse_qs(parsed.query)
conn_kwargs = {
    "host": parsed.hostname,
    "port": parsed.port or 5432,
    "dbname": parsed.path.lstrip("/") or "postgres",
    "user": os.environ["SUPABASE_DB_USERNAME"],
    "password": os.environ["SUPABASE_DB_PASSWORD"],
    "sslmode": params.get("sslmode", ["require"])[0],
}

def get_json(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "PULANG-QuranDatasetImporter/1.0"}
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))

# Fail closed if the requested translation key/version is not present in
# QuranEnc's live catalog.
catalog = get_json("/translations/list/id?localization=id")
translations = catalog.get("translations", []) if isinstance(catalog, dict) else catalog
matches = [item for item in translations
           if item.get("key") == KEY and str(item.get("version")) == VERSION]
if len(matches) != 1:
    available = [(item.get("key"), item.get("version")) for item in translations
                 if item.get("key") == KEY]
    raise RuntimeError(
        f"Requested QuranEnc edition {KEY}@{VERSION} not found exactly once; "
        f"catalog entries for key: {available}"
    )
edition = matches[0]
print(json.dumps({"catalog_validation":"PASS","key":KEY,"version":VERSION,
                  "title":edition.get("title"),"last_update":edition.get("last_update")}))

names_payload = get_json("/translations/sowar_names?iso_code=id")
names = names_payload.get("result", names_payload) if isinstance(names_payload, dict) else names_payload
if isinstance(names, list):
    names = {str(item.get("sura") or item.get("id")): item.get("name") for item in names}
if not isinstance(names, dict):
    raise RuntimeError("Unexpected QuranEnc surah-name response format")

# Canonical ayah count per surah; total must be exactly 6,236.
EXPECTED_AYAH_COUNTS = [
    7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,
    112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,
    89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,
    12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,
    30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6
]
assert len(EXPECTED_AYAH_COUNTS) == 114
assert sum(EXPECTED_AYAH_COUNTS) == 6236

conn = psycopg2.connect(**conn_kwargs)
inserted = 0
seen = set()
try:
    with conn:
        with conn.cursor() as cur:
            for surah in range(1, 115):
                payload = get_json(f"/translation/sura/{quote(KEY, safe='')}/{surah}")
                rows = payload.get("result", [])
                if len(rows) != EXPECTED_AYAH_COUNTS[surah - 1]:
                    raise RuntimeError(
                        f"Surah {surah}: expected {EXPECTED_AYAH_COUNTS[surah - 1]} "
                        f"verses, received {len(rows)}"
                    )
                for expected_aya, row in enumerate(rows, start=1):
                    sura = int(row["sura"])
                    aya = int(row["aya"])
                    if sura != surah or aya != expected_aya:
                        raise RuntimeError(
                            f"Unexpected/missing/duplicate coordinates in surah {surah}: "
                            f"expected {surah}:{expected_aya}, got {sura}:{aya}"
                        )
                    coordinate = (sura, aya)
                    if coordinate in seen:
                        raise RuntimeError(f"Duplicate verse coordinate: {sura}:{aya}")
                    seen.add(coordinate)
                    arabic = row["arabic_text"]
                    translation = row["translation"]
                    if not arabic or not translation:
                        raise RuntimeError(f"Empty Arabic/translation at {sura}:{aya}")
                    surah_name = names.get(str(surah), f"Surah {surah}")
                    cur.execute("""
                        insert into public.quran_verses
                          (surah_number, surah_name, verse_number, arabic_text,
                           translation, translation_source, dataset_version, is_verified)
                        values (%s,%s,%s,%s,%s,%s,%s,false)
                        on conflict (surah_number, verse_number) do update set
                          surah_name=excluded.surah_name,
                          arabic_text=excluded.arabic_text,
                          translation=excluded.translation,
                          translation_source=excluded.translation_source,
                          dataset_version=excluded.dataset_version,
                          is_verified=false
                        returning id
                    """, (sura, surah_name, aya, arabic, translation,
                          f"QuranEnc:{KEY}", VERSION))
                    verse_id = cur.fetchone()[0]
                    cur.execute("""
                        delete from public.verse_sources
                         where verse_id=%s and source_type='TRANSLATION'
                           and source_name='QuranEnc.com' and reference=%s
                    """, (verse_id, f"{sura}:{aya}"))
                    cur.execute("""
                        insert into public.verse_sources
                          (verse_id, source_type, source_name, edition, reference,
                           excerpt, license_info, verified)
                        values (%s,'TRANSLATION','QuranEnc.com',%s,%s,%s,%s,false)
                        on conflict do nothing
                    """, (verse_id, VERSION, f"{sura}:{aya}", translation,
                          "QuranEnc translation republication terms: verbatim only; attribute publisher/source; show version; update to latest."))
                    cur.execute("""
                        delete from public.verse_sources
                         where verse_id=%s and source_type='QURAN_TEXT'
                           and source_name in ('QuranEnc API arabic_text field (provenance pending)', 'QuranEnc.com / King Fahd Complex text package')
                           and reference=%s
                    """, (verse_id, f"{sura}:{aya}"))
                    cur.execute("""
                        insert into public.verse_sources
                          (verse_id, source_type, source_name, edition, reference,
                           excerpt, license_info, verified)
                        values (%s,'QURAN_TEXT','QuranEnc API arabic_text field (provenance pending)',
                                'Arabic payload returned by QuranEnc sura endpoint',%s,%s,
                                'Arabic payload provenance and redistribution terms have not yet been independently confirmed; pending review.',
                                false)
                        on conflict do nothing
                    """, (verse_id, f"{sura}:{aya}", arabic))
                    inserted += 1
            if len(seen) != 6236 or inserted != 6236:
                raise RuntimeError(f"Dataset integrity failed: seen={len(seen)}, processed={inserted}")
            # Intentionally do not mark verses/sources/themes verified.
    print(json.dumps({"status":"IMPORTED_PENDING_REVIEW","catalog_validation":"PASS",
                      "integrity_validation":"PASS","rows_processed":inserted,
                      "unique_coordinates":len(seen),"translation_key":KEY,
                      "translation_version":VERSION,"arabic_provenance":"PENDING_REVIEW"}))
finally:
    conn.close()
