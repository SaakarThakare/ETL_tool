"""
Imports Unique_Companies.xlsx into the MySQL `companies` table.

Usage:
    pip install mysql-connector-python openpyxl --break-system-packages
    python import_companies.py "C:\\path\\to\\Unique_Companies.xlsx"

Re-run this any time you want to refresh the reference data — it clears and reloads the table.
"""

import sys
import re
import openpyxl
import mysql.connector

# ---- EDIT THESE to match your local MySQL setup ----
DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",          # XAMPP's default MySQL root password is blank
    "database": "field_mapper",
}
# -----------------------------------------------------

STOPWORDS = {"of", "and", "the", "for", "&", "a", "an", "in", "to"}
LEGAL_SUFFIX_RE = re.compile(
    r"\b(private\s+limited|limited|ltd\.?|llp|inc\.?|incorporated|corp\.?|corporation|co\.?|llc)\b"
)
PVT_LTD_RE = re.compile(r"\b(pvt\.?|private)\s*ltd\.?\b")
PAREN_RE = re.compile(r"\([^)]*\)")
NON_ALNUM_RE = re.compile(r"[^a-z0-9]")
WORD_RE = re.compile(r"[A-Za-z0-9']+")


def normalize_company_name(name: str) -> str:
    if not name:
        return ""
    s = name.lower()
    s = PAREN_RE.sub(" ", s)
    s = PVT_LTD_RE.sub(" ", s)
    s = LEGAL_SUFFIX_RE.sub(" ", s)
    s = NON_ALNUM_RE.sub("", s)
    return s.strip()


def company_acronym(name: str) -> str:
    cleaned = PAREN_RE.sub(" ", name)
    words = WORD_RE.findall(cleaned)
    letters = [w[0].upper() for w in words if w.lower() not in STOPWORDS]
    return "".join(letters)


def extract_pairs_from_workbook(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    pairs = {}
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(h or "").strip().lower() for h in rows[0]]
        sector_col = next((i for i, h in enumerate(header) if "sector" in h or "industry" in h), 0)
        name_col = next((i for i, h in enumerate(header) if "company" in h or "account" in h or "name" in h), 1)

        for row in rows[1:]:
            if row is None or len(row) <= max(sector_col, name_col):
                continue
            company_name = str(row[name_col] or "").strip()
            sector = str(row[sector_col] or "").strip()
            if not company_name:
                continue
            key = normalize_company_name(company_name)
            if key and key not in pairs:
                pairs[key] = (company_name, sector)
    return list(pairs.values())


def main():
    if len(sys.argv) < 2:
        print("Usage: python import_companies.py <path to Unique_Companies.xlsx>")
        sys.exit(1)

    xlsx_path = sys.argv[1]
    print(f"Reading {xlsx_path} ...")
    pairs = extract_pairs_from_workbook(xlsx_path)
    print(f"Found {len(pairs)} unique companies.")

    # Compute acronym candidates, keeping only unambiguous ones (same rule as the HTML tool).
    acronym_candidates = {}  # acr_key -> set of normalized names
    for company_name, _ in pairs:
        acr = company_acronym(company_name)
        if len(acr) >= 2:
            acr_key = normalize_company_name(acr)
            if acr_key:
                acronym_candidates.setdefault(acr_key, set()).add(normalize_company_name(company_name))

    print("Connecting to MySQL...")
    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()

    print("Clearing existing data...")
    cur.execute("DELETE FROM companies")

    print("Inserting companies...")
    insert_sql = (
        "INSERT INTO companies (canonical_name, sector, normalized_key, acronym_key) "
        "VALUES (%s, %s, %s, %s)"
    )
    batch = []
    for company_name, sector in pairs:
        key = normalize_company_name(company_name)
        acr = company_acronym(company_name)
        acr_key = normalize_company_name(acr) if len(acr) >= 2 else None
        # Only store the acronym if it's unambiguous (maps to exactly one company).
        if acr_key and len(acronym_candidates.get(acr_key, set())) != 1:
            acr_key = None
        batch.append((company_name, sector, key, acr_key))

    # Insert in small chunks — sending all rows in a single executemany() builds one
    # giant SQL statement that can exceed MySQL's max_allowed_packet limit on large lists.
    CHUNK_SIZE = 500
    total_inserted = 0
    for i in range(0, len(batch), CHUNK_SIZE):
        chunk = batch[i:i + CHUNK_SIZE]
        cur.executemany(insert_sql, chunk)
        conn.commit()
        total_inserted += len(chunk)
        print(f"  ...inserted {total_inserted}/{len(batch)}")

    print(f"Done. Inserted {total_inserted} rows.")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()