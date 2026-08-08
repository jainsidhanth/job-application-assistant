"""Parse a LinkedIn 'Connections' data export CSV. Pure parsing only - no DB access,
same separation as domain.py. The caller (server.py) handles upserting into Mongo.
"""
import csv
import uuid
from datetime import datetime, timezone


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def parse_connections_csv(raw_bytes):
    """LinkedIn's export has a few preamble/notes lines before the real header row
    (the header starts with 'First Name'). Skip anything before that so the parse
    doesn't break if LinkedIn's exact preamble text changes."""
    text = raw_bytes.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    header_idx = next((i for i, l in enumerate(lines) if l.strip().startswith("First Name")), 0)
    reader = csv.DictReader(lines[header_idx:])

    batch_id = str(uuid.uuid4())
    rows = []
    for row in reader:
        first = (row.get("First Name") or "").strip()
        last = (row.get("Last Name") or "").strip()
        if not first and not last:
            continue
        rows.append({
            "id": str(uuid.uuid4()),
            "first_name": first,
            "last_name": last,
            "full_name": f"{first} {last}".strip(),
            "company": (row.get("Company") or "").strip(),
            "position": (row.get("Position") or "").strip(),
            "connected_on": (row.get("Connected On") or "").strip(),
            "linkedin_url": (row.get("URL") or "").strip(),
            "csv_batch_id": batch_id,
            "imported_at": _now_iso(),
        })
    return rows
