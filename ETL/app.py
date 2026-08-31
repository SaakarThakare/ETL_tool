"""
Field Mapper company-lookup API.

Run:
    pip install -r requirements.txt --break-system-packages
    python app.py

Then open the Field Mapper HTML — it will automatically try http://127.0.0.1:5001
and fall back to the built-in embedded data if this server isn't running.
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import re

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "field_mapper",
}

app = Flask(__name__)
CORS(app)  # allow the HTML file (opened via file:// or a different port) to call this API

PAREN_RE = re.compile(r"\([^)]*\)")
PVT_LTD_RE = re.compile(r"\b(pvt\.?|private)\s*ltd\.?\b")
LEGAL_SUFFIX_RE = re.compile(
    r"\b(private\s+limited|limited|ltd\.?|llp|inc\.?|incorporated|corp\.?|corporation|co\.?|llc)\b"
)
NON_ALNUM_RE = re.compile(r"[^a-z0-9]")


def normalize_company_name(name: str) -> str:
    if not name:
        return ""
    s = name.lower()
    s = PAREN_RE.sub(" ", s)
    s = PVT_LTD_RE.sub(" ", s)
    s = LEGAL_SUFFIX_RE.sub(" ", s)
    s = NON_ALNUM_RE.sub("", s)
    return s.strip()


def get_conn():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/api/health", methods=["GET"])
def health():
    try:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM companies")
        count = cur.fetchone()[0]
        cur.close()
        conn.close()
        return jsonify({"status": "ok", "companies_loaded": count})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/companies/lookup", methods=["POST"])
def lookup_companies():
    """
    Body: { "names": ["MMM Media Works LLP", "SBI", ...] }
    Returns: { "results": { "<original name>": {"canonical": "...", "sector": "..."} or null } }
    """
    payload = request.get_json(silent=True) or {}
    names = payload.get("names", [])
    if not isinstance(names, list):
        return jsonify({"error": "Expected 'names' to be a list."}), 400

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    results = {}

    for original_name in names:
        key = normalize_company_name(original_name)
        if not key:
            results[original_name] = None
            continue

        # 1. Overrides always win.
        cur.execute(
            "SELECT canonical_name, sector FROM company_overrides WHERE alias_normalized = %s LIMIT 1",
            (key,),
        )
        row = cur.fetchone()
        if row:
            results[original_name] = {"canonical": row["canonical_name"], "sector": row["sector"]}
            continue

        # 2. Exact normalized name match.
        cur.execute(
            "SELECT canonical_name, sector FROM companies WHERE normalized_key = %s LIMIT 1",
            (key,),
        )
        row = cur.fetchone()
        if row:
            results[original_name] = {"canonical": row["canonical_name"], "sector": row["sector"]}
            continue

        # 3. Unambiguous acronym match (e.g. "SBI" -> "State Bank of India").
        cur.execute(
            "SELECT canonical_name, sector FROM companies WHERE acronym_key = %s LIMIT 1",
            (key,),
        )
        row = cur.fetchone()
        results[original_name] = {"canonical": row["canonical_name"], "sector": row["sector"]} if row else None

    cur.close()
    conn.close()
    return jsonify({"results": results})


@app.route("/api/overrides", methods=["GET"])
def list_overrides():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT alias_normalized, canonical_name, sector FROM company_overrides")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"overrides": rows})


@app.route("/api/overrides", methods=["POST"])
def add_override():
    """Body: { "aliases": ["JioStar", "JioHotstar", ...], "canonical": "JioStar", "sector": "Digital Entertainment" }"""
    payload = request.get_json(silent=True) or {}
    aliases = payload.get("aliases", [])
    canonical = payload.get("canonical", "")
    sector = payload.get("sector", "")
    if not aliases or not canonical:
        return jsonify({"error": "Need 'aliases' (list) and 'canonical' (string)."}), 400

    conn = get_conn()
    cur = conn.cursor()
    for alias in aliases:
        key = normalize_company_name(alias)
        if not key:
            continue
        cur.execute(
            """INSERT INTO company_overrides (alias_normalized, canonical_name, sector)
               VALUES (%s, %s, %s)
               ON DUPLICATE KEY UPDATE canonical_name = VALUES(canonical_name), sector = VALUES(sector)""",
            (key, canonical, sector),
        )
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
