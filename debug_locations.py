"""One-off diagnostic: show raw location strings for title-matched postings,
so target_locations in config.yaml can be tuned against real data instead
of guessed. Delete once location filtering looks right.

Usage:
    python debug_locations.py
"""

from fetch_jobs import fetch_company_jobs, load_yaml, title_matches_target_roles


def main():
    companies = load_yaml("companies.yaml")["companies"]
    config = load_yaml("config.yaml")
    role_terms = config["role_terms"]
    intern_terms = config["intern_terms"]

    for company in companies:
        postings = fetch_company_jobs(company)
        matched = [p for p in postings if title_matches_target_roles(p["title"], role_terms, intern_terms)]
        for job in matched:
            print(f"{company['name']!r:20} title={job['title']!r:55} location={job.get('location')!r}")


if __name__ == "__main__":
    main()
