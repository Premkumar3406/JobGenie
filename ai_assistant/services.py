from html import unescape
import re

from .intent_classifier import ADMIN_INTENTS, classify_intent
from .rag_engine import (
    retrieve_admin_data,
    retrieve_active_jobs,
    retrieve_applications,
    retrieve_jobs,
    retrieve_relevant_job,
    retrieve_saved_jobs,
)


def _format_jobs(jobs):
    if not jobs:
        return "I couldn't find matching jobs in JobGenie's database."
    lines = []
    for job in jobs:
        lines.append(
            f"- **{job['title']}** at {job['company']} "
            f"({job['role']}); skills: {job['skills'] or 'not specified'}; "
            f"experience: {job['experience'] or 'not specified'}; "
            f"location: {job['location'] or 'not specified'}; "
            f"type: {job['employment_type']}; salary: "
            f"{job['salary'] or 'not specified'}; "
            f"openings: {job['openings']}."
        )
    return "\n".join(lines)


def _admin_answer(intent, data):
    if intent == "admin_total_jobs":
        return f"There are {data['count']} jobs posted in the database."
    if intent == "admin_active_job_count":
        return f"There are {data['count']} active jobs currently available."
    if intent == "admin_total_applications":
        return f"There have been {data['count']} job applications submitted."
    if intent == "admin_total_users":
        return f"There are {data['count']} registered job seeker accounts."
    if intent == "admin_active_jobs":
        return (
            f"There are {len(data['jobs'])} active job notifications:\n"
            f"{_format_jobs(data['jobs'])}"
        )
    if intent == "admin_latest_jobs":
        return f"Latest posted jobs:\n{_format_jobs(data['jobs'])}"
    if intent == "admin_most_applied":
        if not data["jobs"]:
            return "There are no jobs in the database yet."
        lines = [
            f"- **{job['title']}** at {job['company']}: "
            f"{job['application_count']} application(s)"
            for job in data["jobs"]
        ]
        return "Jobs ranked by application count:\n" + "\n".join(lines)
    if intent == "admin_jobs_without_applications":
        if not data["jobs"]:
            if not data["has_jobs"]:
                return "No jobs have been posted yet."
            return "Every posted job has at least one application."
        return (
            "Jobs with no applications:\n"
            + "\n".join(
                f"- **{job['title']}** at {job['company']}"
                for job in data["jobs"]
            )
        )
    if intent == "admin_popular_categories":
        if not data["categories"]:
            return "No job categories are available yet."
        return (
            "Most common job roles (the database's closest category field):\n"
            + "\n".join(
                f"- {item['job_role']}: {item['job_count']} job(s)"
                for item in data["categories"]
            )
        )
    return (
        "Current database summary: "
        f"{data['jobs']} jobs ({data['active_jobs']} active, "
        f"{data['closed_jobs']} closed), {data['users']} job seeker accounts, "
        f"and {data['applications']} applications."
    )


def _plain_description(value):
    value = unescape(value or "")
    value = re.sub(r"<[^>]*>", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def generate_answer(question, customer, is_admin, prior_questions=""):
    """Return a factual answer using allow-listed Django ORM retrieval."""
    intent = classify_intent(question)

    if intent in ADMIN_INTENTS:
        if not is_admin:
            if intent == "admin_active_jobs":
                return _format_jobs(retrieve_active_jobs()), intent
            if intent == "admin_latest_jobs":
                return _format_jobs(retrieve_active_jobs(limit=5)), intent
            return (
                "I can't provide administrative statistics or job-management "
                "data to a job seeker."
            ), intent
        return _admin_answer(intent, retrieve_admin_data(intent)), intent

    if intent == "application_history":
        if is_admin:
            return (
                "Application history is available to job seekers for their own "
                "account. Admin reports can show aggregate application counts."
            ), intent
        applications = retrieve_applications(customer)
        if not applications:
            return "You haven't submitted any applications yet.", intent
        lines = [
            f"- **{item['job_title']}** at {item['company']} "
            f"(applied {item['applied_at'][:10]})"
            for item in applications
        ]
        if "status" in question.casefold():
            return (
                "The current application records don't store a separate status "
                "field. Your submitted applications are:\n" + "\n".join(lines)
            ), intent
        return "Your submitted applications:\n" + "\n".join(lines), intent

    if intent == "saved_jobs":
        if is_admin:
            return "Saved-job lists are private to each job seeker.", intent
        jobs = retrieve_saved_jobs(customer)
        if not jobs:
            return "You haven't saved any jobs yet.", intent
        return "Your saved jobs:\n" + _format_jobs(jobs), intent

    if intent == "how_to_apply":
        return (
            "Open a job from the Job Seeker dashboard, choose **Apply Now**, "
            "and complete the application form. You can review submissions "
            "under **My applications**."
        ), intent

    if intent in ("job_search", "job_recommendations"):
        jobs = retrieve_jobs(
            question,
            prior_questions=prior_questions,
            limit=5,
        )
        if not jobs and intent == "job_recommendations":
            return (
                "I don't have enough skill or interest details to make a useful "
                "match yet. Tell me a few skills or roles you are interested in."
            ), intent
        return _format_jobs(jobs), intent

    if intent in ("explain_job", "skills_to_learn"):
        job = retrieve_relevant_job(question, prior_questions)
        if job is None:
            return (
                "Tell me the job title or a skill from the listing, and I'll "
                "look up its description and requirements."
            ), intent
        if intent == "skills_to_learn":
            skills = job["skills"] or "No required skills are listed."
            return (
                f"For **{job['title']}**, the posting lists these required "
                f"skills: {skills}. These are taken from the job record."
            ), intent

        description = _plain_description(job["description"])
        return (
            f"**{job['title']}** at {job['company']} is listed as a "
            f"{job['role']} role. In practical terms, review the employer's "
            f"description: {description or 'No description was provided.'} "
            f"Required skills: {job['skills'] or 'not specified'}; experience: "
            f"{job['experience'] or 'not specified'}."
        ), intent

    if intent == "unknown" and not is_admin:
        jobs = retrieve_jobs(
            question,
            prior_questions=prior_questions,
            limit=5,
        )
        if jobs:
            return (
                "These active JobGenie listings appear relevant to your "
                "question:\n" + _format_jobs(jobs)
            ), "job_search"

    return (
        "I can answer using JobGenie job listings and your own saved or "
        "applied jobs. Try including a job title, skill, company, location, "
        "or ask about applying, recommendations, or your application history."
    ), intent
