import re

from django.db.models import Count, Q

from delivery.models import Customer, JobApplication, JobNotification, SavedJob


STOP_WORDS = {
    "a", "about", "an", "and", "are", "as", "at", "based", "be", "can",
    "could", "do", "does", "for", "from", "find", "get", "good", "have",
    "how", "i", "in", "is", "it", "job", "jobs", "me", "my", "of", "on",
    "or", "please", "recommend", "show", "suitable", "tell", "the", "there",
    "to", "what", "which", "with", "would", "you", "your", "interests",
    "skills", "developer", "role", "roles", "position", "positions",
}


def _tokens(text):
    return {
        token.rstrip(".")
        for token in re.findall(r"[a-z0-9+#.]{2,}", text.casefold())
        if token.rstrip(".") not in STOP_WORDS
    }


def _job_data(job):
    return {
        "id": job.id,
        "title": job.job_title,
        "company": job.company_name,
        "role": job.job_role,
        "skills": job.required_skills,
        "experience": job.experience_required,
        "location": job.job_location,
        "employment_type": job.employment_type,
        "salary": job.salary_package,
        "openings": job.number_of_openings,
        "description": job.job_description,
        "status": job.job_status,
        "posted_at": job.posted_date.isoformat(),
    }


def retrieve_admin_data(intent):
    if intent == "admin_total_jobs":
        return {"count": JobNotification.objects.count()}

    if intent == "admin_active_job_count":
        return {
            "count": JobNotification.objects.filter(job_status="Active").count()
        }

    if intent == "admin_active_jobs":
        return {
            "jobs": [
                _job_data(job)
                for job in JobNotification.objects.filter(
                    job_status="Active"
                ).order_by("-posted_date")
            ]
        }

    if intent == "admin_total_applications":
        return {"count": JobApplication.objects.count()}

    if intent == "admin_total_users":
        return {
            "count": Customer.objects.exclude(username__iexact="admin").count()
        }

    if intent == "admin_latest_jobs":
        return {
            "jobs": [
                _job_data(job)
                for job in JobNotification.objects.order_by("-posted_date")[:10]
            ]
        }

    if intent == "admin_most_applied":
        jobs = list(
            JobNotification.objects.annotate(
                application_count=Count("applications")
            ).order_by("-application_count", "-posted_date")[:5]
        )
        return {
            "jobs": [
                {**_job_data(job), "application_count": job.application_count}
                for job in jobs
            ]
        }

    if intent == "admin_jobs_without_applications":
        return {
            "jobs": [
                _job_data(job)
                for job in JobNotification.objects.filter(
                    applications__isnull=True
                ).order_by("-posted_date").distinct()
            ],
            "has_jobs": JobNotification.objects.exists(),
        }

    if intent == "admin_popular_categories":
        return {
            "categories": list(
                JobNotification.objects.values("job_role")
                .annotate(job_count=Count("id"))
                .order_by("-job_count", "job_role")[:10]
            )
        }

    if intent == "admin_summary":
        return {
            "jobs": JobNotification.objects.count(),
            "active_jobs": JobNotification.objects.filter(
                job_status="Active"
            ).count(),
            "closed_jobs": JobNotification.objects.filter(
                job_status="Closed"
            ).count(),
            "users": Customer.objects.exclude(
                username__iexact="admin"
            ).count(),
            "applications": JobApplication.objects.count(),
        }

    raise ValueError(f"Unsupported admin retrieval intent: {intent}")


def retrieve_active_jobs(limit=None):
    jobs = JobNotification.objects.filter(job_status="Active").order_by(
        "-posted_date"
    )
    if limit is not None:
        jobs = jobs[:limit]
    return [_job_data(job) for job in jobs]


def retrieve_jobs(question, prior_questions="", limit=5):
    terms = _tokens(f"{question} {prior_questions}")
    fresher_search = any(term in terms for term in ("fresher", "freshers"))
    if fresher_search:
        terms.difference_update({"fresher", "freshers"})

    jobs = JobNotification.objects.filter(job_status="Active").order_by(
        "-posted_date"
    )
    if fresher_search:
        jobs = jobs.filter(
            Q(experience_required__icontains="fresher")
            | Q(experience_required__icontains="entry")
            | Q(experience_required__icontains="intern")
            | Q(experience_required__startswith="0")
        )

    if not terms and not fresher_search:
        return []

    ranked = []
    for job in jobs[:500]:
        fields = (
            (job.job_title, 5),
            (job.job_role, 4),
            (job.required_skills, 3),
            (job.experience_required, 2),
            (job.company_name, 2),
            (job.job_location, 1),
            (job.job_description, 1),
            (job.employment_type, 2),
            (job.salary_package, 2),
            (str(job.number_of_openings), 1),
        )
        score = int(fresher_search) + sum(
            weight for term in terms for value, weight in fields
            if term in value.casefold()
        )
        if score:
            ranked.append((score, job))

    ranked.sort(key=lambda result: (result[0], result[1].posted_date), reverse=True)
    return [_job_data(job) for _, job in ranked[:limit]]


def retrieve_applications(customer):
    return [
        {
            "job_title": application.job.job_title,
            "company": application.job.company_name,
            "applied_at": application.applied_at.isoformat(),
        }
        for application in JobApplication.objects.filter(
            customer=customer
        ).select_related("job").order_by("-applied_at")
    ]


def retrieve_saved_jobs(customer):
    return [
        _job_data(saved.job)
        for saved in SavedJob.objects.filter(
            customer=customer
        ).select_related("job").order_by("-saved_at")
    ]


def retrieve_relevant_job(question, prior_questions=""):
    matches = retrieve_jobs(question, prior_questions, limit=1)
    return matches[0] if matches else None
