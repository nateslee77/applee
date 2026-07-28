import requests

# Ashby's public board pages live at jobs.ashbyhq.com/{token}, but the JSON
# data backing them is served from this separate posting-api host.
BASE_URL = "https://api.ashbyhq.com/posting-api/job-board/{token}"


def fetch(board_token: str) -> list[dict]:
    """Fetch open postings for a company from Ashby's public job board API."""
    resp = requests.get(
        BASE_URL.format(token=board_token),
        params={"includeCompensation": "false"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    postings = []
    for job in data.get("jobs", []):
        postings.append(
            {
                "title": (job.get("title") or "").strip(),
                "location": job.get("location"),
                "url": job.get("jobUrl") or job.get("applyUrl"),
                "description": job.get("descriptionPlain") or job.get("description"),
                "date_posted": job.get("publishedAt"),
            }
        )
    return postings
