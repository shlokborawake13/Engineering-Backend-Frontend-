# Pehla Kadam · Fresher Job Feed

A Python-powered job feed application for freshers and early-career candidates (0–1 years experience), featuring a cleaned dataset of 325 fictional job posts, a zero-dependency HTTP API, and a mobile-first web interface.

---

## Tech Stack

- **Backend & Data Cleaning:** Python 3 (standard library only: `http.server`, `json`, `re`, `urllib.parse`, `pathlib`)
- **Frontend:** Vanilla HTML5, CSS3 (mobile-first responsive layout), and ES6+ JavaScript (`fetch` API with automatic static JSON fallback)
- **Testing:** `pytest` (unit tests for feed cleaning/search + live HTTP endpoint tests)
- **Data Store:** Local JSON dataset ([`data/jobs.json`](data/jobs.json))

---

## What Was Fixed & Built

### 1. Core Feed Fixes ([`jobfeed/feed.py`](jobfeed/feed.py))
- **Case-insensitive city normalization (`normalize_city`):** Maps aliases (`bangalore` -> `Bengaluru`, `gurgaon` -> `Gurugram`, `delhi` -> `New Delhi`, `navi mumbai` -> `Mumbai`) regardless of casing and title-cases remaining cities.
- **Accurate experience parsing (`min_years`):** Extracts the minimum required years from ranges (`"0-2 yrs"` -> `0`, `"1-3 years"` -> `1`) instead of the maximum, and treats `"Fresher"` / `"Internship"` as `0`.
- **Smart deduplication (`dedupe`):** Deduplicates case-insensitively on `(company, title, normalize_city(city))` as well as canonical URLs after stripping tracking query parameters (`utm_*`, `ref`, `fbclid`, `gclid`).
- **Search helper (`search`):** `search(jobs, city=None, role_contains=None, fresher_only=True)` filters deduplicated, city-normalized jobs and sorts results newest first by `posted_on`.

### 2. HTTP API Server ([`server.py`](server.py))
Zero-dependency `ThreadingHTTPServer` serving both the JSON API and the frontend:
- `GET /jobs` — Returns matching jobs as JSON sorted newest first.
  - Query params:
    - `city` (optional, e.g. `Pune`, `bangalore`)
    - `q` or `role_contains` (optional case-insensitive title substring, e.g. `analyst`)
    - `fresher_only` (optional boolean, defaults to `true`)
- `GET /cities` — Returns sorted list of canonical cities available in the feed.
- `GET /health` — Health check endpoint returning `{"status": "ok"}`.
- `GET /` — Serves the mobile-first frontend ([`index.html`](index.html)).

### 3. Mobile-First Frontend ([`index.html`](index.html))
- Responsive single-page UI with sticky search bar, city dropdown, one-tap scrollable city filter chips, and a **Fresher friendly only (0–1 yrs)** toggle.
- Automatically queries `GET /jobs` when served by [`server.py`](server.py), and falls back seamlessly to `./data/jobs.json` with matching client-side filtering when deployed on static hosts (GitHub Pages, Netlify, Vercel).

---

## Project Structure

```text
.
├── data/
│   └── jobs.json          # 325 fictional job posts
├── jobfeed/
│   ├── __init__.py
│   └── feed.py            # Cleaning, deduplication, and search logic
├── tests/
│   ├── test_feed.py       # Original starter tests (unmodified)
│   └── test_search.py     # Search and HTTP API endpoint tests
├── index.html             # Mobile-first frontend (live API + static fallback)
├── server.py              # Zero-dependency Python HTTP server
├── ISSUE.md               # Task specification
├── NOTES.md               # Concise summary of bugs, changes, and trade-offs
└── README.md
```

---

## Local Setup & Usage

### Prerequisites
- Python 3.10+ (tested on Python 3.12)
- `pytest` (for running the test suite)

### 1. Clone the repository
```bash
git clone https://github.com/shlokborawake13/Engineering-Backend-Frontend-.git
cd Engineering-Backend-Frontend-
```

### 2. Run the test suite
```bash
pip install pytest
pytest -q
```
All 7 tests pass (`tests/test_feed.py` and `tests/test_search.py`).

### 3. Start the local server
```bash
python server.py
```
By default, the server listens on `0.0.0.0:8000` (configurable via `HOST` and `PORT` environment variables):
- Web UI: `http://127.0.0.1:8000/`
- Example API request: `http://127.0.0.1:8000/jobs?city=Pune&q=analyst`

---

## Deployment Options

- **Static Frontend (GitHub Pages / Vercel / Netlify):**
  Deploy the repository root directly. [`index.html`](index.html) detects that `/jobs` is unavailable on a static host and loads [`data/jobs.json`](data/jobs.json) client-side with identical normalization, deduplication, and filtering.
- **Full-Stack Python Server (Render / Railway / Fly.io):**
  Set the start command to `python server.py`. The server binds to `0.0.0.0:$PORT` automatically.
