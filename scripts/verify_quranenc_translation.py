#!/usr/bin/env python3
"""Read-only exact audit of QuranEnc Indonesian Sabiq translation in Supabase."""
import csv
import json
import os
import urllib.parse
import urllib.request
import urllib.error
import time
import random

import psycopg2

BASE = "https://quranenc.com/api/v1"
KEY = "indonesian_sabiq"
VERSION = "1.1.3"
SOURCE_NAME = "QuranEnc.com"
TRANSLATION_SOURCE = f"QuranEnc:{KEY}"
EXPECTED_TOTAL = 6236
EXPECTED_AYAH_COUNTS = [
    7,286,200,176,120,165,206,75,129,109,123,111,43,52,99,128,111,110,98,135,
    112,78,118,64,77,227,93,88,69,60,34,30,73,54,45,83,182,88,75,85,54,53,
    89,59,37,35,38,29,18,45,60,49,62,55,78,96,29,22,24,13,14,11,11,18,12,
    12,30,52,52,44,28,28,20,56,40,31,50,40,46,42,29,19,36,25,22,17,19,26,
    30,20,15,21,11,8,8,19,5,8,8,11,11,8,3,9,5,4,7,3,6,3,5,4,5,6
]
assert len(EXPECTED_AYAH_COUNTS) == 114 and sum(EXPECTED_AYAH_COUNTS) == EXPECTED_TOTAL

def get_json(path, attempts=6):
    """Fetch QuranEnc data with bounded retries for transient network/API errors."""
    url = BASE + path
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "PULANG-QuranEnc-Auditor/1.0", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            retryable = exc.code in (408, 425, 429, 500, 502, 503, 504)
            if not retryable or attempt == attempts:
                raise
            retry_after = exc.headers.get("Retry-After")
            try:
                delay = min(float(retry_after), 60) if retry_after else min(2 ** (attempt - 1), 30)
            except (TypeError, ValueError):
                delay = min(2 ** (attempt - 1), 30)
            delay += random.uniform(0, 1)
            print(f"QURANENC_RETRY status={exc.code} attempt={attempt}/{attempts} wait={delay:.1f}s url={url}", flush=True)
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt == attempts:
                raise
            delay = min(2 ** (attempt - 1), 30) + random.uniform(0, 1)
            print(f"QURANENC_RETRY error={type(exc).__name__} attempt={attempt}/{attempts} wait={delay:.1f}s url={url}", flush=True)
            time.sleep(delay)


def write_report(rows):
    with open("quranenc-translation-audit.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["surah_number", "verse_number", "issue", "expected", "actual"])
        w.writerows(rows)

def issue(issues, key, code, expected="", actual=""):
    issues.append((key[0], key[1], code, str(expected), str(actual)))

# Confirm the exact edition is still present in QuranEnc's live catalogue.
try:
    catalog_payload = get_json("/translations/list/id?localization=id")
except Exception as exc:
    write_report([("", "", "QURANENC_CATALOG_FETCH_FAILED",
                   f"catalogue response after retries", f"{type(exc).__name__}: {exc}")])
    print(f"CATALOG_FETCH_FAILED error={type(exc).__name__}: {exc}", flush=True)
    raise
catalog = catalog_payload.get("translations", []) if isinstance(catalog_payload, dict) else catalog_payload
matches = [x for x in catalog if x.get("key") == KEY and str(x.get("version")) == VERSION]
if len(matches) != 1:
    raise RuntimeError(f"QuranEnc catalogue does not contain exactly one {KEY}@{VERSION}: {len(matches)} matches")

# Fetch authoritative API translation, preserving text exactly as returned.
api_rows = {}
for surah, expected_count in enumerate(EXPECTED_AYAH_COUNTS, 1):
    try:
        payload = get_json(f"/translation/sura/{urllib.parse.quote(KEY, safe='')}/{surah}")
    except Exception as exc:
        write_report([(surah, "", "QURANENC_API_FETCH_FAILED",
                       "HTTP/API response after retries", f"{type(exc).__name__}: {exc}")])
        print(f"API_FETCH_FAILED surah={surah} error={type(exc).__name__}: {exc}", flush=True)
        raise
    rows = payload.get("result", [])
    print(f"QURANENC_SURAH_FETCHED surah={surah}/114 ayat={len(rows)}", flush=True)
    time.sleep(0.25)
    if len(rows) != expected_count:
        raise RuntimeError(f"Surah {surah}: expected {expected_count} ayat, API returned {len(rows)}")
    for expected_ayah, row in enumerate(rows, 1):
        key = (int(row["sura"]), int(row["aya"]))
        if key != (surah, expected_ayah) or key in api_rows:
            raise RuntimeError(f"Invalid/duplicate API coordinates: expected {surah}:{expected_ayah}, got {key}")
        text = row.get("translation")
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError(f"Empty translation from QuranEnc at {surah}:{expected_ayah}")
        api_rows[key] = text
if len(api_rows) != EXPECTED_TOTAL:
    raise RuntimeError(f"API coordinate count invalid: {len(api_rows)}")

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
          select q.surah_number, q.verse_number, q.translation,
                 q.translation_source, q.dataset_version, q.is_verified,
                 vs.id, vs.edition, vs.reference, vs.excerpt,
                 vs.license_info, vs.verified
            from public.quran_verses q
            left join public.verse_sources vs
              on vs.verse_id=q.id
             and vs.source_type='TRANSLATION'
             and vs.source_name=%s
           order by q.surah_number,q.verse_number,vs.created_at
        """, (SOURCE_NAME,))
        fetched = cur.fetchall()
finally:
    conn.close()

db = {}
for s,a,translation,translation_source,dataset_version,is_verified,source_id,edition,reference,excerpt,license_info,source_verified in fetched:
    key=(int(s),int(a))
    db.setdefault(key, {"translation":translation, "translation_source":translation_source,
                         "version":str(dataset_version), "is_verified":bool(is_verified), "sources":[]})
    if source_id:
        db[key]["sources"].append({
            "edition":str(edition or ""), "reference":str(reference or ""),
            "excerpt":excerpt, "license_info":str(license_info or ""),
            "verified":bool(source_verified)
        })

issues=[]
api_keys=set(api_rows)
db_keys=set(db)
for key in sorted(api_keys | db_keys):
    if key not in db:
        issue(issues,key,"MISSING_DATABASE_VERSE","present","missing")
        continue
    if key not in api_rows:
        issue(issues,key,"UNEXPECTED_DATABASE_VERSE","absent","present")
        continue
    rec=db[key]
    expected=api_rows[key]
    if rec["translation"] != expected:
        issue(issues,key,"TRANSLATION_TEXT_MISMATCH",expected,rec["translation"] or "")
    if rec["translation_source"] != TRANSLATION_SOURCE:
        issue(issues,key,"TRANSLATION_SOURCE_FIELD_MISMATCH",TRANSLATION_SOURCE,rec["translation_source"])
    if rec["version"] != VERSION:
        issue(issues,key,"TRANSLATION_VERSION_FIELD_MISMATCH",VERSION,rec["version"])
    if rec["is_verified"]:
        issue(issues,key,"VERSE_UNEXPECTEDLY_VERIFIED","false","true")
    if len(rec["sources"]) != 1:
        issue(issues,key,"TRANSLATION_SOURCE_ROW_COUNT","1",len(rec["sources"]))
    for src in rec["sources"]:
        if src["excerpt"] != expected:
            issue(issues,key,"SOURCE_EXCERPT_MISMATCH",expected,src["excerpt"] or "")
        if src["edition"] != VERSION:
            issue(issues,key,"SOURCE_EDITION_MISMATCH",VERSION,src["edition"])
        if src["reference"] != f"{key[0]}:{key[1]}":
            issue(issues,key,"SOURCE_REFERENCE_MISMATCH",f"{key[0]}:{key[1]}",src["reference"])
        if src["verified"]:
            issue(issues,key,"SOURCE_UNEXPECTEDLY_VERIFIED","false","true")
        lic=src["license_info"].lower()
        if "quranenc" not in lic or "verbatim" not in lic or "version" not in lic:
            issue(issues,key,"SOURCE_TERMS_METADATA_INCOMPLETE","QuranEnc + verbatim + version",src["license_info"])

write_report(issues)

matched=sum(1 for k in api_keys & db_keys if db[k]["translation"]==api_rows[k])
print(f"AUDIT_SUMMARY source_rows={len(api_rows)} database_coordinates={len(db)} exact_translation_matches={matched} issues={len(issues)} edition={KEY}@{VERSION}")
print("AUDIT_CSV=quranenc-translation-audit.csv")
if issues:
    raise SystemExit(1)
print("AUDIT_SUCCESS: all QuranEnc translations and source metadata passed exact comparison.")
