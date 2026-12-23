#!/usr/bin/env python3
"""Read-only Tanzil vs Supabase Arabic comparison. Never updates database rows."""
import csv
import hashlib
import os
import re
import unicodedata
import urllib.parse
import urllib.request

import psycopg2

SOURCE = "https://tanzil.net/pub/download/index.php?quranType=uthmani&outType=txt-2&marks=true&sajdah=true&rub=true&agree=true"
BASMALA = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"

def without_leading_basmala(text, surah):
    if surah in (1, 9):
        return text
    words = text.strip().split()
    expected = strip_marks(BASMALA).split()
    if len(words) >= 4 and [strip_marks(w) for w in words[:4]] == expected:
        return " ".join(words[4:])
    return text

def strip_marks(text):
    # Diagnostic only: remove Unicode combining marks, not letters.
    return "".join(ch for ch in text if unicodedata.category(ch) not in ("Mn", "Me"))

def db_connection():
    raw = os.environ["SUPABASE_DB_JDBC_URL"].removeprefix("jdbc:")
    parsed = urllib.parse.urlparse(raw)
    query = urllib.parse.parse_qs(parsed.query)
    return psycopg2.connect(
        host=parsed.hostname, port=parsed.port or 5432,
        dbname=parsed.path.lstrip("/") or "postgres",
        user=os.environ["SUPABASE_DB_USERNAME"],
        password=os.environ["SUPABASE_DB_PASSWORD"],
        sslmode=query.get("sslmode", ["require"])[0],
    )

req = urllib.request.Request(SOURCE, headers={"User-Agent": "PULANG-Tanzil-Compare/1.0"})
with urllib.request.urlopen(req, timeout=60) as response:
    source_bytes = response.read()
source_sha256 = hashlib.sha256(source_bytes).hexdigest()
source_text = source_bytes.decode("utf-8-sig")
tanzil = {}
for line_no, line in enumerate(source_text.splitlines(), 1):
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    parts = line.split("|", 2)
    if len(parts) != 3:
        raise RuntimeError(f"Unexpected Tanzil format at line {line_no}")
    key = (int(parts[0]), int(parts[1]))
    if key in tanzil:
        raise RuntimeError(f"Duplicate Tanzil coordinate: {key}")
    tanzil[key] = parts[2].strip()

conn = db_connection()
try:
    with conn.cursor() as cur:
        cur.execute("""
            select surah_number, verse_number, arabic_text
            from public.quran_verses
            order by surah_number, verse_number
        """)
        database = {(int(s), int(a)): text for s, a, text in cur.fetchall()}
finally:
    conn.close()

if len(tanzil) != 6236 or len(database) != 6236:
    raise RuntimeError(f"Expected 6236 rows each; Tanzil={len(tanzil)}, database={len(database)}")

results = []
for key in sorted(set(tanzil) | set(database)):
    s, a = key
    source = tanzil.get(key, "")
    current = database.get(key, "")
    if not source:
        status = "MISSING_IN_TANZIL"
    elif not current:
        status = "MISSING_IN_DATABASE"
    elif source == current:
        status = "EXACT_MATCH"
    else:
        source_no_basmala = without_leading_basmala(source, s)
        current_no_basmala = without_leading_basmala(current, s)
        if source_no_basmala == current_no_basmala:
            status = "BASMALA_ONLY"
        elif strip_marks(source_no_basmala) == strip_marks(current_no_basmala):
            status = "HARAKAT_OR_QURANIC_MARKS_ONLY"
        else:
            status = "LETTER_OR_TEXT_DIFFERENCE"
    results.append((s, a, status, source, current))

with open("tanzil-comparison.csv", "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(["surah_number", "verse_number", "status", "tanzil_text", "database_text"])
    writer.writerows(results)

counts = {}
for row in results:
    counts[row[2]] = counts.get(row[2], 0) + 1
with open("tanzil-comparison-summary.txt", "w", encoding="utf-8") as f:
    f.write("READ-ONLY TANZIL COMPARISON\n")
    f.write(f"Source URL: {SOURCE}\n")
    f.write(f"Source SHA-256: {source_sha256}\n")
    f.write(f"Tanzil rows: {len(tanzil)}\nDatabase rows: {len(database)}\n")
    for status, count in sorted(counts.items()):
        f.write(f"{status}: {count}\n")
    f.write("\nNo database rows were modified.\n")
print("\n".join([f"source_sha256={source_sha256}", f"tanzil_rows={len(tanzil)}", f"database_rows={len(database)}"] + [f"{k}={v}" for k,v in sorted(counts.items())]))
