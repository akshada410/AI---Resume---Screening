"""
backend/routes/dashboard.py
------------------------------------------------------------------------
HR Dashboard routes.

Shows the recruiter an overview of everything happening across all
their job postings: totals, averages, recent uploads and the data
needed to render the Chart.js graphs (Resume Score Distribution,
Top Skills, Experience Distribution, Shortlisted vs Rejected).
------------------------------------------------------------------------
"""

from collections import Counter

from flask import Blueprint, render_template, session, jsonify

from backend.models.job import Job
from backend.models.candidate import Candidate
from backend.routes.auth import login_required

dashboard_bp = Blueprint("dashboard", __name__)


def _get_recruiter_candidates():
    job_ids = [j.id for j in Job.query.filter_by(user_id=session["user_id"]).all()]
    if not job_ids:
        return []
    return Candidate.query.filter(Candidate.job_id.in_(job_ids)).all()


@dashboard_bp.route("/dashboard")
@login_required
def index():
    jobs = Job.query.filter_by(user_id=session["user_id"]).order_by(Job.created_at.desc()).all()
    candidates = _get_recruiter_candidates()

    total_candidates = len(candidates)
    shortlisted = len([c for c in candidates if c.status == "Shortlisted"])
    rejected = len([c for c in candidates if c.status == "Rejected"])
    pending = total_candidates - shortlisted - rejected

    avg_resume_score = round(sum(c.ats_score for c in candidates) / total_candidates, 2) if total_candidates else 0
    avg_job_match = round(sum(c.job_match_percent for c in candidates) / total_candidates, 2) if total_candidates else 0

    recent_uploads = sorted(candidates, key=lambda c: c.uploaded_at or 0, reverse=True)[:5]

    stats = {
        "total_jobs": len(jobs),
        "total_candidates": total_candidates,
        "shortlisted": shortlisted,
        "rejected": rejected,
        "pending": pending,
        "avg_resume_score": avg_resume_score,
        "avg_job_match": avg_job_match,
    }

    return render_template(
        "dashboard.html",
        stats=stats,
        jobs=jobs,
        recent_uploads=recent_uploads,
        user_name=session.get("user_name"),
    )


@dashboard_bp.route("/analytics")
@login_required
def analytics():
    jobs = Job.query.filter_by(user_id=session["user_id"]).all()
    return render_template("analytics.html", jobs=jobs, user_name=session.get("user_name"))


@dashboard_bp.route("/api/dashboard/chart-data")
@login_required
def chart_data():
    candidates = _get_recruiter_candidates()

    buckets = {"0-20": 0, "21-40": 0, "41-60": 0, "61-80": 0, "81-100": 0}
    for c in candidates:
        score = c.ats_score or 0
        if score <= 20:
            buckets["0-20"] += 1
        elif score <= 40:
            buckets["21-40"] += 1
        elif score <= 60:
            buckets["41-60"] += 1
        elif score <= 80:
            buckets["61-80"] += 1
        else:
            buckets["81-100"] += 1

    skill_counter = Counter()
    for c in candidates:
        for skill in c.get_skills():
            skill_counter[skill.strip().title()] += 1
    top_skills = skill_counter.most_common(10)

    exp_buckets = {"0-1 yrs": 0, "1-3 yrs": 0, "3-5 yrs": 0, "5-10 yrs": 0, "10+ yrs": 0}
    for c in candidates:
        exp = c.total_experience_years or 0
        if exp <= 1:
            exp_buckets["0-1 yrs"] += 1
        elif exp <= 3:
            exp_buckets["1-3 yrs"] += 1
        elif exp <= 5:
            exp_buckets["3-5 yrs"] += 1
        elif exp <= 10:
            exp_buckets["5-10 yrs"] += 1
        else:
            exp_buckets["10+ yrs"] += 1

    status_counter = Counter(c.status for c in candidates)

    return jsonify({
        "resume_score_distribution": {
            "labels": list(buckets.keys()),
            "values": list(buckets.values()),
        },
        "top_skills": {
            "labels": [s[0] for s in top_skills],
            "values": [s[1] for s in top_skills],
        },
        "experience_distribution": {
            "labels": list(exp_buckets.keys()),
            "values": list(exp_buckets.values()),
        },
        "status_breakdown": {
            "labels": list(status_counter.keys()) or ["No data"],
            "values": list(status_counter.values()) or [0],
        },
    })
