import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from jobfeed.feed import load, search
from server import make_handler


SAMPLE_JOBS = [
    {
        "id": "1",
        "title": "Data Analyst",
        "company": "Acme Labs",
        "city": "pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
        "url": "https://x/1",
    },
    {
        "id": "2",
        "title": "DATA ANALYST",
        "company": "Acme Labs",
        "city": "Pune",
        "experience": "0-2 yrs",
        "posted_on": "2026-11-10",
        "url": "https://x/1?utm_source=feed",
    },
    {
        "id": "3",
        "title": "Junior Business Analyst",
        "company": "Beta Tech",
        "city": "PUNE",
        "experience": "1-3 years",
        "posted_on": "2026-11-25",
        "url": "https://x/3",
    },
    {
        "id": "4",
        "title": "Senior Data Analyst",
        "company": "Gamma Corp",
        "city": "Pune",
        "experience": "3-5 years",
        "posted_on": "2026-11-28",
        "url": "https://x/4",
    },
    {
        "id": "5",
        "title": "Backend Intern",
        "company": "Delta AI",
        "city": "bangalore",
        "experience": "Internship",
        "posted_on": "2026-11-20",
        "url": "https://x/5",
    },
]


def test_search_filters_and_sorts_newest_first():
    res = search(SAMPLE_JOBS, city="pune", role_contains="analyst")
    assert [j["id"] for j in res] == ["3", "1"]
    assert all(j["city"] == "Pune" for j in res)


def test_search_city_alias_and_fresher_toggle():
    bengaluru = search(SAMPLE_JOBS, city="Bangalore")
    assert [j["id"] for j in bengaluru] == ["5"]
    assert bengaluru[0]["city"] == "Bengaluru"

    all_pune_analysts = search(SAMPLE_JOBS, city="Pune", role_contains="analyst", fresher_only=False)
    assert [j["id"] for j in all_pune_analysts] == ["4", "3", "1"]


def test_search_on_dataset_is_sorted_and_cleaned():
    jobs = load("data/jobs.json")
    pune_analysts = search(jobs, city="Pune", role_contains="analyst")
    assert len(pune_analysts) > 0
    dates = [j["posted_on"] for j in pune_analysts]
    assert dates == sorted(dates, reverse=True)
    assert all(j["city"] == "Pune" for j in pune_analysts)


def test_http_endpoints():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(SAMPLE_JOBS))
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/jobs?city=Pune&q=analyst") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert [j["id"] for j in data] == ["3", "1"]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/jobs?city=Pune&q=analyst&fresher_only=false") as resp:
            data = json.loads(resp.read().decode("utf-8"))
            assert [j["id"] for j in data] == ["4", "3", "1"]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/cities") as resp:
            assert json.loads(resp.read().decode("utf-8")) == ["Bengaluru", "Pune"]

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health") as resp:
            assert json.loads(resp.read().decode("utf-8")) == {"status": "ok"}

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            assert "text/html" in resp.headers.get("Content-Type", "")

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/config.js") as resp:
            assert resp.status == 200
            assert "JOB_FEED_API_URL" in resp.read().decode("utf-8")

        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/missing")
            assert False, "Expected 404"
        except urllib.error.HTTPError as err:
            assert err.code == 404

        apply_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/apply",
            data=json.dumps({
                "job_id": "3",
                "title": "Junior Business Analyst",
                "company": "Beta Tech",
                "city": "Pune",
                "name": "Aarav Sharma",
                "email": "aarav@example.com",
            }).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(apply_req) as resp:
            assert resp.status == 201
            created = json.loads(resp.read().decode("utf-8"))
            assert created["application_id"] == "APP-001"
            assert created["status"] == "submitted"
            assert created["job_id"] == "3"

        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/apply",
            data=json.dumps({"job_id": "3", "name": "Aarav"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(bad_req)
            assert False, "Expected 400"
        except urllib.error.HTTPError as err:
            assert err.code == 400
    finally:
        srv.shutdown()
        srv.server_close()
