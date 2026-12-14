#!/usr/bin/env python3
"""
Punjab LG 2027 Official-Source Collector (v2)
Monitors ECP and Punjab LG&CD portals for new official notification PDFs,
computes SHA-256 content hashes, stores immutable versioned snapshots under
data/history/, and updates data/sync_status.json + data/notifications.json.

Design rule: Discovery and archiving are automatic; unverified PDF extractions
are flagged as "verification_pending" and never silently overwrite verified
data/candidates.json or data/uc_voters.json.
"""
import datetime as dt
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
HISTORY_DIR = DATA_DIR / "history"
STATUS_PATH = DATA_DIR / "sync_status.json"
NOTIF_PATH = DATA_DIR / "notifications.json"
CAND_PATH = DATA_DIR / "candidates.json"

TARGETS = [
    ("ECP", "https://ecp.gov.pk/"),
    ("Punjab LG&CD", "https://lgcd.punjab.gov.pk/"),
    ("Punjab LG&CD Notifications", "https://lgcd.punjab.gov.pk/notifications"),
]

KEYWORDS = re.compile(
    r"(local\s*gov|plga|punjab|union\s*council|delimitation|nomination|candidate|phase|schedule|election|symbol|polling|result)",
    re.I,
)
LINK_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.I)

def fetch_bytes(url: str, timeout: int = 25, max_bytes: int = 12_000_000) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; PunjabLG2027Collector/2.0)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(max_bytes)

def load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default

def main():
    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    date_slug = now_iso[:10]
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    prev_status = load_json(STATUS_PATH, {})
    notif_doc = load_json(NOTIF_PATH, {"notifications": []})
    notifications = notif_doc.get("notifications", []) if isinstance(notif_doc, dict) else []
    known_by_url = {n["url"]: n for n in notifications if isinstance(n, dict) and n.get("url")}

    seen_urls = set(prev_status.get("seen_pdf_links", [])) | set(known_by_url.keys())
    found_new = []
    errors = []
    any_source_ok = False

    for source_name, base in TARGETS:
        try:
            raw = fetch_bytes(base, timeout=20, max_bytes=3_000_000)
            html = raw.decode("utf-8", errors="ignore")
            any_source_ok = True
            for match in LINK_RE.findall(html):
                if not KEYWORDS.search(match):
                    continue
                full = urllib.parse.urljoin(base, match)
                if not full.lower().startswith("https://"):
                    continue
                if full not in seen_urls:
                    seen_urls.add(full)
                    pdf_hash = None
                    try:
                        pdf_bytes = fetch_bytes(full, timeout=20, max_bytes=12_000_000)
                        pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
                    except Exception:
                        pdf_hash = None
                    record = {
                        "url": full,
                        "source": source_name,
                        "detected_at": now_iso,
                        "sha256": pdf_hash,
                        "verification_status": "verification_pending",
                        "notes": "Automatically discovered. Verify before adding extracted rows to live JSON.",
                    }
                    notifications.insert(0, record)
                    known_by_url[full] = record
                    found_new.append(full)
        except Exception as exc:
            errors.append(f"{source_name} ({base}): {type(exc).__name__}: {exc}")

    cand_doc = load_json(CAND_PATH, [])
    cand_list = cand_doc if isinstance(cand_doc, list) else cand_doc.get("candidates", [])
    cand_count = len(cand_list) if isinstance(cand_list, list) else 0

    pending_count = sum(
        1 for n in notifications
        if isinstance(n, dict) and n.get("verification_status") == "verification_pending"
    )

    last_success = now_iso if any_source_ok else prev_status.get("last_successful_update", "")

    status = {
        "last_attempted_check": now_iso,
        "last_successful_update": last_success,
        "last_checked": last_success or now_iso,
        "candidate_count": cand_count,
        "pending_verification_count": pending_count,
        "sources_checked": [u for _, u in TARGETS],
        "seen_pdf_links": sorted(seen_urls),
        "new_links_detected": found_new,
        "errors": errors,
        "notes": "Automated hourly check via GitHub Actions. New PDFs are marked verification_pending until reviewed.",
    }

    STATUS_PATH.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    NOTIF_PATH.write_text(
        json.dumps({"updated_at": now_iso, "notifications": notifications[:500]}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    if found_new:
        snap = HISTORY_DIR / f"detected_{date_slug}.json"
        existing = load_json(snap, [])
        existing.extend([{"detected_at": now_iso, "url": u} for u in found_new])
        snap.write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Sources OK: {any_source_ok} | New PDFs: {len(found_new)} | Pending review: {pending_count} | Errors: {len(errors)}")

if __name__ == "__main__":
    main()
