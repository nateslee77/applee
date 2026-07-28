"""Stage 1: pull open roles from public ATS JSON endpoints into the jobs table.

Usage:
    python fetch_jobs.py
"""

import datetime
import sys

import requests
import yaml

import db
from fetchers import ashby, greenhouse, lever

FETCHERS = {
    "greenhouse": greenhouse.fetch,
    "lever": lever.fetch,
    "ashby": ashby.fetch,
}


def load_yaml(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def title_matches_target_roles(title: str, role_terms: list[str], intern_terms: list[str]) -> bool:
    title_lower = title.lower()
    has_role = any(term.lower() in title_lower for term in role_terms)
    has_intern = any(term.lower() in title_lower for term in intern_terms)
    return has_role and has_intern


def location_matches_target_locations(location: str | None, target_locations: list[str]) -> bool:
    if not location:
        return False
    location_lower = location.lower()
    return any(loc.lower() in location_lower for loc in target_locations)


def fetch_company_jobs(company: dict) -> list[dict]:
    ats = company["ats"]
    fetcher = FETCHERS.get(ats)
    if fetcher is None:
        print(f"  [skip] {company['name']}: unknown ats '{ats}'")
        return []

    try:
        postings = fetcher(company["board_token"])
    except requests.HTTPError as e:
        print(f"  [error] {company['name']} ({ats}): HTTP {e.response.status_code} "
              f"-- check board_token in companies.yaml")
        return []
    except requests.RequestException as e:
        print(f"  [error] {company['name']} ({ats}): {e}")
        return []

    for posting in postings:
        posting["company"] = company["name"]
    return postings


def main():
    companies = load_yaml("companies.yaml")["companies"]
    config = load_yaml("config.yaml")
    role_terms = config["role_terms"]
    intern_terms = config["intern_terms"]
    target_locations = config["target_locations"]

    db.init_db()
    conn = db.get_connection()
    cur = conn.cursor()

    scraped_at = datetime.datetime.now(datetime.timezone.utc).isoformat()

    totals = {"fetched": 0, "matched": 0, "inserted": 0, "duplicates": 0}

    print(f"Fetching jobs for {len(companies)} companies...\n")

    for company in companies:
        print(f"{company['name']} ({company['ats']}: {company['board_token']})")
        postings = fetch_company_jobs(company)
        totals["fetched"] += len(postings)

        matched = [
            p for p in postings
            if title_matches_target_roles(p["title"], role_terms, intern_terms)
            and location_matches_target_locations(p.get("location"), target_locations)
        ]
        totals["matched"] += len(matched)
        print(f"  fetched {len(postings)} postings, {len(matched)} match target roles + location")

        for job in matched:
            if not job.get("url"):
                continue
            cur.execute(
                """
                INSERT OR IGNORE INTO jobs
                    (company, title, location, url, description, date_posted, date_scraped, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'new')
                """,
                (
                    job["company"],
                    job["title"],
                    job.get("location"),
                    job["url"],
                    job.get("description"),
                    str(job.get("date_posted")) if job.get("date_posted") else None,
                    scraped_at,
                ),
            )
            if cur.rowcount:
                totals["inserted"] += 1
            else:
                totals["duplicates"] += 1

    conn.commit()
    conn.close()

    print("\n--- Summary ---")
    print(f"Total postings fetched:        {totals['fetched']}")
    print(f"Matched target roles:          {totals['matched']}")
    print(f"New jobs inserted:             {totals['inserted']}")
    print(f"Already in database (skipped): {totals['duplicates']}")


if __name__ == "__main__":
    main()
