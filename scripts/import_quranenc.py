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

names = get_json("/translations/sowar_names?iso_code=id")
conn = psycopg2.connect(**conn_kwargs)
inserted = 0
try:
    with conn:
        with conn.cursor() as cur:
            for surah in range(1, 115):
                payload = get_json(f"/translation/sura/{quote(KEY, safe='')}/{surah}")
                rows = payload.get("result", [])
                if not rows:
                    raise RuntimeError(f"QuranEnc returned no verses for surah {surah}")
                for row in rows:
                    sura = int(row["sura"])
                    aya = int(row["aya"])
                    if sura != surah or aya < 1:
                        raise RuntimeError(f"Invalid verse coordinates: {row}")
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
                           and source_name='QuranEnc.com / King Fahd Complex text package'
                           and reference=%s
                    """, (verse_id, f"{sura}:{aya}"))
                    cur.execute("""
                        insert into public.verse_sources
                          (verse_id, source_type, source_name, edition, reference,
                           excerpt, license_info, verified)
                        values (%s,'QURAN_TEXT','QuranEnc.com / King Fahd Complex text package',
                                'Hafs Uthmani text package','%s',%s,
                                'QuranEnc API documentation identifies the Hafs_20 package and Quran_text.csv; confirm the exact source package and notice before public release.',
                                false)
                        on conflict do nothing
                    """, (verse_id, f"{sura}:{aya}", arabic))
                    inserted += 1
            # Intentionally do not mark verses/sources/themes verified.
    print(json.dumps({"status":"IMPORTED_PENDING_REVIEW","rows_processed":inserted,
                      "translation_key":KEY,"translation_version":VERSION}))
finally:
    conn.close()
