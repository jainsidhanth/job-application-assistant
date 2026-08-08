"""H1B sponsorship signal (rough prior, not a hard filter).

backend/data/h1b_employers.csv is a small starter seed, NOT the authoritative DOL/USCIS
disclosure dataset. Replace it by downloading the current DOL OFLC LCA disclosure data (or
the USCIS H-1B Employer Data Hub) yourself and running `refresh_from_source(path)` below —
the exact download URL isn't hardcoded here since it changes across releases.
"""
import csv
from pathlib import Path

from rapidfuzz import process, fuzz

DATA_PATH = Path(__file__).parent / "data" / "h1b_employers.csv"

_SUFFIXES = [" inc", " inc.", " llc", " corp", " corporation", " co", " co.", " ltd",
             " ltd.", " limited", " company", " technology", " technologies"]


def _normalize(name):
    n = (name or "").lower().strip()
    for suf in _SUFFIXES:
        if n.endswith(suf):
            n = n[: -len(suf)].strip()
    return n


def _load():
    entries = {}
    if not DATA_PATH.exists():
        return entries
    with open(DATA_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = (row.get("employer_name") or "").strip()
            if not name:
                continue
            entries[_normalize(name)] = {
                "employer_name_raw": name,
                "petition_count": int(row.get("petition_count") or 0),
                "data_year": row.get("data_year", ""),
            }
    return entries


_EMPLOYERS = _load()
_NAMES = list(_EMPLOYERS.keys())


def lookup_employer(company_name, score_cutoff=88):
    if not company_name or not _NAMES:
        return {"seen": False, "petition_count": None}
    key = _normalize(company_name)
    if key in _EMPLOYERS:
        return {"seen": True, "petition_count": _EMPLOYERS[key]["petition_count"]}
    match = process.extractOne(key, _NAMES, scorer=fuzz.WRatio, score_cutoff=score_cutoff)
    if not match:
        return {"seen": False, "petition_count": None}
    return {"seen": True, "petition_count": _EMPLOYERS[match[0]]["petition_count"]}


def refresh_from_source(csv_path):
    """Re-normalize an externally downloaded disclosure CSV into backend/data/h1b_employers.csv.

    Expects the input CSV to have 'employer_name' and 'petition_count' columns (rename/adapt
    if the source dataset uses different header names). Run manually/quarterly, not on the
    app's request path.
    """
    global _EMPLOYERS, _NAMES
    out_rows = {}
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            name = (row.get("employer_name") or row.get("EMPLOYER_NAME") or "").strip()
            if not name:
                continue
            key = _normalize(name)
            count = int(row.get("petition_count") or row.get("INITIAL_APPROVAL") or 0)
            if key not in out_rows or count > out_rows[key]["petition_count"]:
                out_rows[key] = {"employer_name": name, "petition_count": count,
                                  "data_year": row.get("data_year", "")}

    with open(DATA_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["employer_name", "petition_count", "data_year"])
        writer.writeheader()
        for row in out_rows.values():
            writer.writerow(row)

    _EMPLOYERS = _load()
    _NAMES = list(_EMPLOYERS.keys())
    return len(out_rows)
