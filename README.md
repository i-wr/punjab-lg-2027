# Punjab Local Government Elections 2027 — Live Sync Kit

This folder gives you a **free, reliable, zero-server** setup so **every visitor** automatically sees the latest verified data on Android, iPhone, Windows, and Mac.

## What's Inside
- `index.html` — The complete trilingual (English / Urdu / Saraiki) election portal with all **21 Phase 1 districts** and **3,161 official Union Councils**. It automatically fetches `data/candidates.json` and `data/sync_status.json` when hosted online.
- `data/candidates.json` — Public candidate list shared with every visitor (empty until ECP publishes nominations/final lists).
- `data/sync_status.json` — Live sync timestamp and any newly detected official PDF links.
- `scripts/sync_ecp.py` — Checks `ecp.gov.pk` and `lgcd.punjab.gov.pk` for newly posted PDF links every 6 hours.
- `scripts/import_candidates_csv.py` — Converts an official ECP candidate CSV into clean `data/candidates.json` and automatically strips sensitive fields (CNIC, phone, email, home address).
- `.github/workflows/ecp_sync.yml` — Runs `scripts/sync_ecp.py` automatically on GitHub for free.

## What You Need to Do (5 Minutes)
1. **Create a free GitHub repository** (for example: `punjab-lg-2027`).
2. **Upload all files from this folder** (keeping the exact folder structure: `data/`, `scripts/`, `.github/workflows/`).
3. **Turn on GitHub Pages**: Go to **Settings → Pages → Build and deployment → Source: Deploy from a branch → `main` / `/ (root)` → Save**. Your site goes live at `https://<your-username>.github.io/punjab-lg-2027/`.
4. **Enable Actions**: Go to the **Actions** tab and click **Enable workflows** (it will run every 6 hours automatically and update `data/sync_status.json`).
5. **When ECP releases candidate lists (Dec 19 nominated list, Dec 28 valid list, Jan 11 final list)**:
   - Run locally: `python3 scripts/import_candidates_csv.py official_candidates.csv`
   - Commit & push the updated `data/candidates.json` to GitHub.
   - **Every visitor automatically sees the new candidates immediately.**
