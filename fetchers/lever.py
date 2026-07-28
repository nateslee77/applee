import requests

BASE_URL = "https://api.lever.co/v0/postings/{token}"


def fetch(board_token: str) -> list[dict]:
    """Fetch open postings for a company from Lever's public postings API."""
    resp = requests.get(
        BASE_URL.format(token=board_token),
        params={"mode": "json"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    postings = []
    for job in data:
        categories = job.get("categories") or {}
        postings.append(
            {
                "title": (job.get("text") or "").strip(),
                "location": categories.get("location"),
                "url": job.get("hostedUrl"),
                "description": job.get("descriptionPlain") or job.get("description"),
                "date_posted": job.get("createdAt"),
            }
        )
    return postings
