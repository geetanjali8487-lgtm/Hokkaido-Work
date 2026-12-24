"""Refresh public Greenhouse postings whose listed location is in Japan."""
import html
import json
import re
import urllib.request
from pathlib import Path

BOARDS = {
    "stripe": "Stripe", "airbnb": "Airbnb", "datadog": "Datadog",
    "mongodb": "MongoDB", "elastic": "Elastic", "anthropic": "Anthropic",
    "databricks": "Databricks", "figma": "Figma", "gitlab": "GitLab",
}
JAPAN = re.compile(r"\b(Japan|Tokyo|Sapporo|Hokkaido|Osaka|Kyoto|Nagoya|Fukuoka|Yokohama)\b|日本|東京|札幌|北海道|大阪", re.I)
NO_JAPANESE = re.compile(r"japanese(?:\s+language)?\s+(?:is\s+)?(?:not\s+(?:required|necessary|needed)|optional)|no\s+japanese(?:\s+language)?\s+(?:required|needed|necessary)|日本語(?:能力)?(?:は|が)?(?:不要|不問)", re.I)

def main():
    results = []
    failures = []
    for token, company in BOARDS.items():
        url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
        try:
            with urllib.request.urlopen(url, timeout=40) as response:
                postings = json.load(response)["jobs"]
            for job in postings:
                location = (job.get("location") or {}).get("name", "")
                if not JAPAN.search(location):
                    continue
                description = re.sub(r"<[^>]*>", " ", html.unescape(job.get("content") or ""))
                description = re.sub(r"\s+", " ", description).strip()
                results.append({
                    "id": f"greenhouse:{token}:{job['id']}",
                    "jobTitle": job.get("title", ""),
                    "companyName": company,
                    "jobGeo": location,
                    "jobIndustry": ", ".join(d.get("name", "") for d in job.get("departments", [])),
                    "jobType": [],
                    "jobLevel": "",
                    "jobExcerpt": description[:3000],
                    "noJapanese": bool(NO_JAPANESE.search(description)),
                    "url": job.get("absolute_url", ""),
                    "source": "Greenhouse",
                })
        except Exception as exc:
            failures.append(f"{token}: {exc}")
    # Preserve the last successful snapshot when any board fails.
    if failures:
        raise RuntimeError("Feed refresh failed: " + "; ".join(failures))
    from datetime import datetime, timezone
    payload = {"updatedAt": datetime.now(timezone.utc).isoformat(), "jobs": results}
    Path("japan-jobs.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(results)} Japan postings")

if __name__ == "__main__":
    main()
