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
- `POST /apply` — Accepts `{ job_id, name, email, ... }` JSON and returns `201 Created` with an application confirmation ID.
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
├── config.js              # Optional Render API base URL for Vercel frontend
├── server.py              # Zero-dependency Python HTTP server
├── render.yaml            # Render Blueprint for backend deployment
├── vercel.json            # Vercel static hosting config for frontend
├── requirements.txt       # Python test dependency (stdlib-only runtime)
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

## Deployment (Backend on Render + Frontend on Vercel)

### 1. Deploy Backend on Render
1. Go to [Render](https://render.com) -> **New +** -> **Web Service** (or **Blueprint** using [`render.yaml`](render.yaml)).
2. Connect `shlokborawake13/Engineering-Backend-Frontend-`.
3. Use these settings:
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python server.py`
   - **Health Check Path:** `/health`
4. Once deployed, copy your Render URL (e.g. `https://pehlakadam-job-feed-api.onrender.com`) and verify `/jobs?city=Pune&q=analyst`.

### 2. Deploy Frontend on Vercel
1. (Optional) Set your Render URL in [`config.js`](config.js):
   ```js
   window.JOB_FEED_API_URL = "https://pehlakadam-job-feed-api.onrender.com";
   ```
   *(Or connect anytime by clicking the status pill in the UI or passing `?api=https://your-render-url.onrender.com`.)*
2. Go to [Vercel](https://vercel.com) -> **Add New Project** -> import `shlokborawake13/Engineering-Backend-Frontend-`.
3. Keep **Framework Preset** as `Other` and **Root Directory** as `./`, then click **Deploy**.
4. Even if the Render free-tier backend is asleep or unconfigured, [`index.html`](index.html) automatically falls back to [`data/jobs.json`](data/jobs.json) so the feed always loads.
