import requests

BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"


def fetch(board_token: str) -> list[dict]:
    """Fetch open postings for a company from Greenhouse's public job board API."""
    resp = requests.get(
        BASE_URL.format(token=board_token),
        params={"content": "true"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    postings = []
    for job in data.get("jobs", []):
        postings.append(
            {
                "title": job.get("title", "").strip(),
                "location": (job.get("location") or {}).get("name"),
                "url": job.get("absolute_url"),
                "description": job.get("content"),
                "date_posted": job.get("updated_at") or job.get("first_published"),
            }
        )
    return postings
