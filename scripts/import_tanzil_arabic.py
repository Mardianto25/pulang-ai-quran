#!/usr/bin/env python3
"""Replace only quran_verses.arabic_text with verbatim Tanzil Uthmani text.

The importer validates the pinned source checksum and all 6,236 coordinates,
exports the previous Arabic column for rollback/audit, and updates the database
in one transaction. Translation fields are never modified. Verses and sources
remain unverified pending separate content review.
"""
import csv
import hashlib
import os
import urllib.parse
import urllib.request

import psycopg2

SOURCE_URL = "https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&marks=true&sajdah=true&rub=true&agree=true"
EXPECTED_SHA256 = "4b91f9e6e8ac645d039e4ed85b3be492e795232a31cd22d668ac58238722e26f"
EXPECTED_TOTAL = 6236
LICENSE = "CC BY 3.0. Verbatim reproduction only; retain attribution and link to https://tanzil.net and copyright notice: Quran Text (c) 2007-2021 Tanzil Project."
SOURCE_NAME = "Tanzil Project"
EDITION = "Uthmani text; marks=true;sajdah=true;rub=true"
EXPECTED_AYAH_COUNTS = [
    7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,
    112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,
    89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,
    12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,
    30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6
]
assert len(EXPECTED_AYAH_COUNTS) == 114 and sum(EXPECTED_AYAH_COUNTS) == EXPECTED_TOTAL

req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "PULANG-Tanzil-Importer/1.0"})
with urllib.request.urlopen(req, timeout=90) as response:
    source_bytes = response.read()
actual_sha = hashlib.sha256(source_bytes).hexdigest()
if actual_sha != EXPECTED_SHA256:
    raise RuntimeError(f"Tanzil source checksum mismatch: {actual_sha}")

source = {}
for line_no, line in enumerate(source_bytes.decode("utf-8-sig").splitlines(), 1):
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    parts = line.split("|", 2)
    if len(parts) != 3:
        raise RuntimeError(f"Unexpected Tanzil format at line {line_no}")
    key = (int(parts[0]), int(parts[1]))
    if key in source or not parts[2].strip():
        raise RuntimeError(f"Duplicate/empty Tanzil coordinate: {key}")
    source[key] = parts[2].strip()

expected = {(s, a) for s, count in enumerate(EXPECTED_AYAH_COUNTS, 1) for a in range(1, count + 1)}
if len(source) != EXPECTED_TOTAL or set(source) != expected:
    raise RuntimeError(f"Tanzil coordinate validation failed: rows={len(source)}, missing={len(expected-set(source))}, unexpected={len(set(source)-expected)}")

jdbc = os.environ["SUPABASE_DB_JDBC_URL"].removeprefix("jdbc:")
parsed = urllib.parse.urlparse(jdbc)
params = urllib.parse.parse_qs(parsed.query)
conn = psycopg2.connect(
    host=parsed.hostname, port=parsed.port or 5432,
    dbname=parsed.path.lstrip("/") or "postgres",
    user=os.environ["SUPABASE_DB_USERNAME"],
    password=os.environ["SUPABASE_DB_PASSWORD"],
    sslmode=params.get("sslmode", ["require"])[0],
)

try:
    with conn:
        with conn.cursor() as cur:
            cur.execute("""
                select surah_number, verse_number, arabic_text
                from public.quran_verses
                order by surah_number, verse_number
                for update
            """)
            existing = {(int(s), int(a)): text for s, a, text in cur.fetchall()}
            if set(existing) != expected:
                raise RuntimeError(f"Database coordinates mismatch: rows={len(existing)}, missing={len(expected-set(existing))}, unexpected={len(set(existing)-expected)}")

            with open("tanzil-arabic-before.csv", "w", newline="", encoding="utf-8-sig") as backup:
                writer = csv.writer(backup)
                writer.writerow(["surah_number", "verse_number", "arabic_text_before"])
                for key in sorted(existing):
                    writer.writerow([key[0], key[1], existing[key]])

            changed = 0
            for (surah, ayah), arabic in sorted(source.items()):
                cur.execute("""
                    update public.quran_verses
                       set arabic_text = %s,
                           is_verified = false,
                           verified_at = null
                     where surah_number = %s and verse_number = %s
                       and arabic_text is distinct from %s
                """, (arabic, surah, ayah, arabic))
                changed += cur.rowcount

                cur.execute("""
                    delete from public.verse_sources
                     where verse_id = (
                       select id from public.quran_verses
                       where surah_number = %s and verse_number = %s
                     )
                       and source_type = 'QURAN_TEXT'
                """, (surah, ayah))
                cur.execute("""
                    insert into public.verse_sources
                      (verse_id, source_type, source_name, edition, reference,
                       excerpt, license_info, verified, verified_at)
                    select id, 'QURAN_TEXT', %s, %s, %s, %s, %s, false, null
                      from public.quran_verses
                     where surah_number = %s and verse_number = %s
                """, (SOURCE_NAME, EDITION, f"{surah}:{ayah}", arabic, LICENSE, surah, ayah))

            cur.execute("""
                select count(*), count(*) filter (where is_verified),
                       count(*) filter (where arabic_text is null or arabic_text = '')
                from public.quran_verses
            """)
            total, verified, empty = cur.fetchone()
            cur.execute("""
                select count(*) from public.verse_sources
                 where source_type='QURAN_TEXT' and source_name=%s
            """, (SOURCE_NAME,))
            source_rows = cur.fetchone()[0]
            if total != EXPECTED_TOTAL or verified != 0 or empty != 0 or source_rows != EXPECTED_TOTAL:
                raise RuntimeError(f"Post-import validation failed: total={total}, verified={verified}, empty={empty}, Tanzil sources={source_rows}")
    print(f"IMPORT_SUCCESS rows={EXPECTED_TOTAL} changed_arabic_rows={changed} verified_verses=0 Tanzil_source_rows={source_rows} sha256={actual_sha}")
finally:
    conn.close()
