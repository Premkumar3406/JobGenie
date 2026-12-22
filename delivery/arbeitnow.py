import html
import logging
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urlsplit

import requests
from django.core.cache import cache


logger = logging.getLogger(__name__)
ARBEITNOW_API_URL = "https://www.arbeitnow.com/api/job-board-api"
ARBEITNOW_CACHE_KEY = "arbeitnow_jobs_v1"
ARBEITNOW_CACHE_SECONDS = 10 * 60


class ArbeitnowError(Exception):
    pass


class _DescriptionParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._ignored_tags = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self._ignored_tags.append(tag)

    def handle_endtag(self, tag):
        if self._ignored_tags and tag == self._ignored_tags[-1]:
            self._ignored_tags.pop()

    def handle_data(self, data):
        if not self._ignored_tags:
            self.parts.append(data)


def _plain_description(value):
    parser = _DescriptionParser()
    parser.feed(html.unescape(str(value or "")))
    parser.close()
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()[:1200]


def _safe_application_url(value):
    url = str(value or "").strip()
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in {
        "arbeitnow.com",
        "www.arbeitnow.com",
    }:
        return ""
    return url


def _normalize_job(item):
    if not isinstance(item, dict):
        return None

    slug = str(item.get("slug") or "").strip()
    title = str(item.get("title") or "").strip()
    company = str(item.get("company_name") or "").strip()
    if not slug or not title or not company:
        return None

    tags = item.get("tags")
    tags = [str(tag).strip() for tag in tags if str(tag).strip()] if isinstance(tags, list) else []
    job_types = item.get("job_types")
    job_types = (
        [str(job_type).strip() for job_type in job_types if str(job_type).strip()]
        if isinstance(job_types, list)
        else []
    )
    location = str(item.get("location") or "").strip()
    remote = item.get("remote") is True
    try:
        posted_date = datetime.fromtimestamp(
            int(item.get("created_at")),
            tz=timezone.utc,
        ).date().isoformat()
    except (TypeError, ValueError, OSError, OverflowError):
        posted_date = ""

    return {
        "id": f"arbeitnow:{slug}",
        "source": "Arbeitnow",
        "job_title": title,
        "company_name": company,
        "job_description": _plain_description(item.get("description")),
        "job_role": title,
        "required_skills": ", ".join(tags),
        "experience_required": "Not specified",
        "job_location": (
            f"Remote · {location}" if remote and location
            else "Remote" if remote
            else location or "Not specified"
        ),
        "employment_type": ", ".join(job_types) or "Not specified",
        "salary_package": "Not specified",
        "number_of_openings": 1,
        "application_deadline": None,
        "apply_link": _safe_application_url(item.get("url")),
        "posted_date": posted_date,
        "job_status": "Active",
        "company_logo": "",
        "remote": remote,
        "tags": tags,
        "job_types": job_types,
    }


def _matches(job, query, location, skills, experience, employment_type):
    title_company = f"{job['job_title']} {job['company_name']}".casefold()
    location_text = job["job_location"].casefold()
    search_text = " ".join((
        job["job_title"],
        job["company_name"],
        job["job_location"],
        job["required_skills"],
        job["employment_type"],
        job["job_description"],
    )).casefold()

    if query and query.casefold() not in title_company:
        return False
    if location:
        location_query = location.casefold()
        if location_query not in location_text and not (
            location_query == "remote" and job["remote"]
        ):
            return False
    if skills and skills.casefold() not in search_text:
        return False
    if experience and experience.casefold() not in search_text:
        return False

    requested_type = employment_type.casefold()
    if requested_type and requested_type != "all":
        type_text = " ".join(job["job_types"]).casefold()
        if requested_type == "full-time":
            matches_type = "full" in type_text or "permanent" in type_text
        elif requested_type == "part-time":
            matches_type = "part" in type_text
        elif requested_type == "internship":
            matches_type = "intern" in type_text
        else:
            matches_type = requested_type in type_text
        if not matches_type:
            return False

    return True


def get_arbeitnow_jobs(
    query="",
    location="",
    skills="",
    experience="",
    employment_type="",
):
    jobs = cache.get(ARBEITNOW_CACHE_KEY)
    if jobs is None:
        try:
            response = requests.get(
                ARBEITNOW_API_URL,
                timeout=10,
                headers={"User-Agent": "JOBGENIE job board integration"},
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as error:
            logger.warning("Unable to fetch Arbeitnow jobs: %s", error)
            raise ArbeitnowError("Arbeitnow job listings are temporarily unavailable.") from error

        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            logger.warning("Arbeitnow API returned an unexpected response shape.")
            raise ArbeitnowError("Arbeitnow returned an unexpected job listing response.")

        jobs = [
            job
            for item in payload["data"]
            if (job := _normalize_job(item)) is not None
        ]
        cache.set(ARBEITNOW_CACHE_KEY, jobs, ARBEITNOW_CACHE_SECONDS)

    return [
        job for job in jobs
        if _matches(job, query, location, skills, experience, employment_type)
    ]
