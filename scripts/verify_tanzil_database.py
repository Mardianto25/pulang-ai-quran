#!/usr/bin/env python3
"""Read-only exact comparison of Supabase Quran Arabic text against pinned Tanzil Uthmani."""
import csv
import hashlib
import os
import urllib.parse
import urllib.request

import psycopg2

SOURCE_URL = "https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&marks=true&sajdah=true&rub=true&agree=true"
EXPECTED_SHA256 = "4b91f9e6e8ac645d039e4ed85b3be492e795232a31cd22d668ac58238722e26f"
EXPECTED_TOTAL = 6236
SOURCE_NAME = "Tanzil Project"
EXPECTED_AYAH_COUNTS = [
    7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,
    112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,
    89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,
    12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,
    30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6
]
assert len(EXPECTED_AYAH_COUNTS) == 114 and sum(EXPECTED_AYAH_COUNTS) == EXPECTED_TOTAL

def parse_source(raw):
    rows = {}
    for line_no, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("|", 2)
        if len(parts) != 3:
            raise RuntimeError(f"Unexpected Tanzil format at line {line_no}")
        key = (int(parts[0]), int(parts[1]))
        text = parts[2].strip()
        if key in rows or not text:
            raise RuntimeError(f"Duplicate/empty Tanzil coordinate: {key}")
        rows[key] = text
    expected = {(s, a) for s, count in enumerate(EXPECTED_AYAH_COUNTS, 1) for a in range(1, count + 1)}
    if len(rows) != EXPECTED_TOTAL or set(rows) != expected:
        raise RuntimeError(f"Source coordinates invalid: rows={len(rows)}, missing={len(expected-set(rows))}, unexpected={len(set(rows)-expected)}")
    return rows

req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "PULANG-Tanzil-Verifier/1.0"})
with urllib.request.urlopen(req, timeout=90) as response:
    source_bytes = response.read()
source_sha = hashlib.sha256(source_bytes).hexdigest()
if source_sha != EXPECTED_SHA256:
    raise RuntimeError(f"Tanzil checksum mismatch: {source_sha}")
source = parse_source(source_bytes)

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
    with conn.cursor() as cur:
        cur.execute("""
            select q.surah_number, q.verse_number, q.arabic_text,
                   q.is_verified, vs.id as source_id, vs.excerpt,
                   vs.edition, vs.license_info, vs.verified as source_verified
              from public.quran_verses q
              left join public.verse_sources vs
                on vs.verse_id = q.id
               and vs.source_type = 'QURAN_TEXT'
               and vs.source_name = %s
             order by q.surah_number, q.verse_number, vs.created_at
        """, (SOURCE_NAME,))
        rows = cur.fetchall()
finally:
    conn.close()

db = {}
source_counts = {}
for surah, ayah, arabic, is_verified, source_id, excerpt, edition, license_info, source_verified in rows:
    key = (int(surah), int(ayah))
    db.setdefault(key, {"arabic": arabic, "is_verified": bool(is_verified), "sources": []})
    if source_id:
        db[key]["sources"].append({
            "excerpt": excerpt, "edition": edition,
            "license_info": license_info, "verified": bool(source_verified)
        })

expected_keys = set(source)
db_keys = set(db)
mismatches = []
for key in sorted(expected_keys | db_keys):
    if key not in db:
        mismatches.append((key, "MISSING_DATABASE_VERSE", source[key], ""))
        continue
    if key not in source:
        mismatches.append((key, "UNEXPECTED_DATABASE_VERSE", "", db[key]["arabic"] or ""))
        continue
    record = db[key]
    if record["arabic"] != source[key]:
        mismatches.append((key, "ARABIC_TEXT_MISMATCH", source[key], record["arabic"] or ""))
    if len(record["sources"]) != 1:
        mismatches.append((key, "TANZIL_SOURCE_ROW_COUNT", "1", str(len(record["sources"]))))
    elif record["sources"][0]["excerpt"] != source[key]:
        mismatches.append((key, "TANZIL_SOURCE_EXCERPT_MISMATCH", source[key], record["sources"][0]["excerpt"] or ""))
    if record["is_verified"]:
        mismatches.append((key, "VERSE_UNEXPECTEDLY_VERIFIED", "false", "true"))
    for item in record["sources"]:
        if item["verified"]:
            mismatches.append((key, "SOURCE_UNEXPECTEDLY_VERIFIED", "false", "true"))
        if not item["edition"] or "Uthmani" not in item["edition"]:
            mismatches.append((key, "TANZIL_EDITION_METADATA_MISSING", "Uthmani", item["edition"] or ""))
        if not item["license_info"] or "CC BY 3.0" not in item["license_info"] or "tanzil.net" not in item["license_info"]:
            mismatches.append((key, "TANZIL_LICENSE_METADATA_MISSING", "CC BY 3.0 + tanzil.net attribution", item["license_info"] or ""))

with open("tanzil-database-audit.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["surah_number", "verse_number", "issue", "expected", "actual"])
    for (surah, ayah), issue, expected, actual in mismatches:
        writer.writerow([surah, ayah, issue, expected, actual])

matched_text = sum(1 for key in expected_keys & db_keys if db[key]["arabic"] == source[key])
summary = (
    f"AUDIT_SUMMARY source_rows={len(source)} database_coordinates={len(db)} "
    f"exact_arabic_matches={matched_text} issues={len(mismatches)} "
    f"tanzil_sha256={source_sha}"
)
print(summary)
print(f"AUDIT_CSV=tanzil-database-audit.csv")
if mismatches:
    raise SystemExit(1)
print("AUDIT_SUCCESS: all Arabic verses and Tanzil source metadata passed exact comparison.")
