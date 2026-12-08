# Notes

- **What broke:** `normalize_city` looked up `CITY_ALIASES` case-sensitively; `min_years` returned `nums[-1]` (max) instead of `min(nums)`; `dedupe` compared raw strings and ignored URL tracking params like `utm_source`.
- **What changed:** Fixed `normalize_city`, `min_years`, and `dedupe` (case-insensitive `(company, title, normalized_city)` + URL normalization stripping `utm_*`/tracking params) in `jobfeed/feed.py` without touching `tests/test_feed.py`.
- **Added:** `search(jobs, city=None, role_contains=None, fresher_only=True)` returning newest-first cleaned results, a zero-dependency `http.server` API (`server.py` serving `GET /jobs`, `/cities`, `/health`, `/`), a mobile-first `index.html` (works with live `/jobs` API or static `./data/jobs.json` fallback), and `tests/test_search.py`.
- **Threw away / limits:** Skipped heavy frameworks (Flask/FastAPI/React) to keep setup zero-dependency; `data/jobs.json` stays in-memory/static with no database, and live cloud deployment + GitHub push were left for your GitHub/hosting account.
