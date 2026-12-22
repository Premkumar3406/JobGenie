import re


ADMIN_INTENTS = {
    "admin_total_jobs",
    "admin_active_job_count",
    "admin_active_jobs",
    "admin_total_applications",
    "admin_total_users",
    "admin_latest_jobs",
    "admin_most_applied",
    "admin_jobs_without_applications",
    "admin_popular_categories",
    "admin_summary",
}


def classify_intent(message):
    text = re.sub(r"\s+", " ", message.casefold()).strip()

    if any(phrase in text for phrase in (
        "application status",
        "status of my application",
        "my applications",
        "my applied jobs",
        "application history",
        "jobs i applied",
        "applied jobs",
        "have i applied",
        "did i apply",
    )):
        return "application_history"

    if any(phrase in text for phrase in (
        "saved jobs",
        "jobs i saved",
        "my saved",
        "show saved",
        "what jobs did i save",
    )):
        return "saved_jobs"

    if any(phrase in text for phrase in (
        "how do i apply",
        "how to apply",
        "how can i apply",
        "application process",
        "where do i apply",
        "can i apply to more than one",
    )):
        return "how_to_apply"

    if any(phrase in text for phrase in (
        "what skills should i learn",
        "skills should i learn",
        "skills to learn",
        "what should i learn",
    )):
        return "skills_to_learn"

    if any(phrase in text for phrase in (
        "explain",
        "in simple english",
        "in simple terms",
        "simplify",
        "job description",
    )):
        return "explain_job"

    if any(phrase in text for phrase in (
        "recommend",
        "recommendation",
        "suggest jobs",
        "jobs match my skills",
        "match my skills",
        "based on my interests",
        "suitable for me",
        "jobs suited for me",
        "what jobs fit",
        "match my profile",
    )):
        return "job_recommendations"

    if any(phrase in text for phrase in (
        "most applications",
        "most applied",
        "received the most",
        "highest applications",
        "most popular job",
    )):
        return "admin_most_applied"

    if any(phrase in text for phrase in (
        "no applications",
        "without applications",
        "zero applications",
        "not received any applications",
    )):
        return "admin_jobs_without_applications"

    if any(phrase in text for phrase in (
        "popular categories",
        "popular job categories",
        "most popular categories",
        "popular roles",
    )):
        return "admin_popular_categories"

    if any(phrase in text for phrase in (
        "latest jobs",
        "latest posted",
        "recently posted",
        "newly posted",
        "most recent jobs",
    )):
        return "admin_latest_jobs"

    if any(phrase in text for phrase in (
        "application statistics",
        "job statistics",
        "summarize",
        "summary",
        "overall statistics",
    )):
        return "admin_summary"

    if any(phrase in text for phrase in (
        "how many users",
        "registered users",
        "total users",
        "number of users",
        "how many candidates",
    )):
        return "admin_total_users"

    if any(phrase in text for phrase in (
        "how many applications",
        "total applications",
        "applications submitted",
        "number of applications",
        "total applications submitted",
    )):
        return "admin_total_applications"

    if any(phrase in text for phrase in (
        "how many active jobs",
        "how many jobs are active",
        "how many jobs currently available",
        "how many jobs are currently available",
        "number of active jobs",
        "count active jobs",
        "active job count",
        "total active jobs",
    )):
        return "admin_active_job_count"

    if any(phrase in text for phrase in (
        "active job notifications",
        "all active jobs",
        "show active jobs",
        "currently active jobs",
        "available jobs",
        "all job listings",
    )):
        return "admin_active_jobs"

    if any(phrase in text for phrase in (
        "how many jobs",
        "total jobs",
        "jobs currently available",
        "jobs currently posted",
        "number of jobs",
        "count of jobs",
        "jobs have been posted",
    )):
        return "admin_total_jobs"

    if any(phrase in text for phrase in (
        "search",
        "find",
        "show",
        "list",
        "are there",
        "jobs for",
        "jobs related to",
        "job related to",
        "developer jobs",
        "jobs suitable for",
    )):
        return "job_search"

    if re.search(r"\b(jobs?|roles?|positions?|openings?)\b", text):
        return "job_search"

    return "unknown"
