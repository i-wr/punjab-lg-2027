#!/usr/bin/env python3
"""
Checks ECP and Punjab LG&CD portals for newly published Local Government
notification PDFs or candidate list links, and updates data/sync_status.json.
Never overwrites verified data/candidates.json automatically (so OCR typos
cannot corrupt published candidate profiles).
"""
import datetime as dt
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PATH = ROOT / "data" / "sync_status.json"
CAND_PATH = ROOT / "data" / "candidates.json"

TARGETS = [
    "https://ecp.gov.pk/",
    "https://lgcd.punjab.gov.pk/",
]

KEYWORDS = re.compile(r"(local\s*gov|punjab|union\s*council|nomination|candidate|phase|schedule|election)", re.I)
LINK_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.I)

def fetch_html(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; PunjabLG2027Tracker/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def main():
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    prev = {}
    if STATUS_PATH.exists():
        try:
            prev = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        except Exception:
            prev = {}

    seen = set(prev.get("seen_pdf_links", []))
    found_new = []
    errors = []

    for base in TARGETS:
        try:
            html = fetch_html(base)
            for match in LINK_RE.findall(html):
                if KEYWORDS.search(match):
                    full = match if match.startswith("http") else base.rstrip("/") + "/" + match.lstrip("/")
                    if full not in seen:
                        seen.add(full)
                        found_new.append(full)
        except Exception as exc:
            errors.append(f"{base}: {type(exc).__name__}: {exc}")

    cand_count = 0
    if CAND_PATH.exists():
        try:
            cdata = json.loads(CAND_PATH.read_text(encoding="utf-8"))
            cand_count = len(cdata.get("candidates", cdata if isinstance(cdata, list) else []))
        except Exception:
            pass

    status = {
        "last_checked": now_iso,
        "candidate_count": cand_count,
        "sources_checked": TARGETS,
        "new_links_detected": found_new[:50],
        "seen_pdf_links": sorted(seen)[:500],
        "errors": errors,
        "notes": f"Checked {len(TARGETS)} official portals. {len(found_new)} new PDF link(s) detected."
    }
    STATUS_PATH.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"checked": now_iso, "new_links": len(found_new), "errors": len(errors)}))

if __name__ == "__main__":
    main()
