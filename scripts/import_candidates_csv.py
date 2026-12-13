#!/usr/bin/env python3
"""
Converts an official ECP candidate CSV file into clean, privacy-safe
data/candidates.json ready for your live hosted site.

Usage:
    python3 scripts/import_candidates_csv.py path/to/official_ecp_candidates.csv
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "candidates.json"

PHASE1_DISTRICTS = {
    "lahore", "rawalpindi", "murree", "chakwal", "talagang", "sialkot", "narowal",
    "chiniot", "kasur", "nankana sahib", "okara", "pakpattan", "khanewal",
    "bahawalpur", "lodhran", "rajanpur", "dera ghazi khan", "taunsa",
    "sargodha", "hafizabad", "bhakkar"
}

REDACT_KEYS = ("cnic", "nic", "id_card", "phone", "mobile", "cell", "address", "home_address", "email")

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/import_candidates_csv.py <candidates.csv>")
        sys.exit(1)

    csv_file = Path(sys.argv[1])
    if not csv_file.exists():
        print(f"File not found: {csv_file}")
        sys.exit(1)

    records = []
    skipped = 0
    warnings = 0

    with csv_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row_num, row in enumerate(reader, start=2):
            clean = {}
            for k, v in (row or {}).items():
                if not k:
                    continue
                kl = k.strip().lower()
                if any(rk in kl for rk in REDACT_KEYS):
                    continue
                clean[kl] = (v or "").strip()
            if not clean.get("name"):
                skipped += 1
                continue
            d_low = clean.get("district", "").lower()
            if d_low and d_low not in PHASE1_DISTRICTS:
                print(f"Warning row {row_num}: district '{clean.get('district')}' not in Phase 1 list")
                warnings += 1
            records.append(clean)

    payload = {
        "updated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "source": f"Imported from {csv_file.name}",
        "count": len(records),
        "candidates": records,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(records)} candidates to {OUT_PATH} (skipped {skipped}, district warnings {warnings}).")

if __name__ == "__main__":
    main()
