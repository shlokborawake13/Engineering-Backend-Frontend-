"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "ref",
    "fbclid",
    "gclid",
}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    c = (city or "").strip()
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience", ""))
    return y is not None and y <= 1


def _clean_url(url):
    if not url:
        return ""
    parsed = urlparse(url.strip())
    kept_qs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if not k.lower().startswith("utm_") and k.lower() not in TRACKING_PARAMS
    ]
    path = parsed.path.rstrip("/") or ("/" if parsed.path else "")
    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        parsed.params,
        urlencode(kept_qs),
        "",
    ))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, or same URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        k = (
            (j.get("company") or "").strip().lower(),
            (j.get("title") or "").strip().lower(),
            normalize_city(j.get("city") or "").lower(),
        )
        u = _clean_url(j.get("url", ""))
        if k in seen_keys or (u and u in seen_urls):
            continue
        seen_keys.add(k)
        if u:
            seen_urls.add(u)
        out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter and clean jobs by fresher status, city, and role substring, sorted newest first."""
    results = [
        dict(j, city=normalize_city(j.get("city", "")))
        for j in dedupe(jobs)
        if not fresher_only or is_fresher(j)
    ]
    if city is not None and city.strip():
        target_city = normalize_city(city).lower()
        results = [j for j in results if j["city"].lower() == target_city]
    if role_contains is not None and role_contains.strip():
        query = role_contains.strip().lower()
        results = [j for j in results if query in (j.get("title") or "").lower()]
    results.sort(key=lambda j: j.get("posted_on") or "", reverse=True)
    return results
