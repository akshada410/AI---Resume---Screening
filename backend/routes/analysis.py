"""
backend/routes/analysis.py
------------------------------------------------------------------------
Per-candidate deep-dive: view parsed details, generate AI summary /
feedback / learning roadmap (topological-sort ordered, then narrated
by Gemini), and shortlist/reject actions.
------------------------------------------------------------------------
"""

from flask import Blueprint, render_template, redirect, url_for, session, flash, current_app

from backend.models.database import db
from backend.models.job import Job
from backend.models.candidate import Candidate
from backend.routes.auth import login_required
from backend.services import scoring, gemini_service
from backend.algorithms.graph import generate_learning_roadmap
from backend.algorithms.dp import skill_match_lcs

analysis_bp = Blueprint("analysis", __name__)


def _get_owned_candidate(candidate_id):
    """Ensure the candidate belongs to a job owned by the logged-in recruiter."""
    candidate = Candidate.query.get_or_404(candidate_id)
    job = Job.query.filter_by(id=candidate.job_id, user_id=session["user_id"]).first_or_404()
    return candidate, job


@analysis_bp.route("/candidates/<int:candidate_id>")
@login_required
def candidate_detail(candidate_id):
    candidate, job = _get_owned_candidate(candidate_id)

    required_skills = set(job.get_required_skills())
    candidate_skills = set(candidate.get_skills())

    matched_skills = sorted(required_skills & candidate_skills)
    missing_skills = sorted(required_skills - candidate_skills)
    extra_skills = sorted(candidate_skills - required_skills)

    match_percent = candidate.job_match_percent
    if required_skills:
        match_percent = round((len(matched_skills) / len(required_skills)) * 100, 2)

    # ---- Final Score breakdown (recomputed for transparent display) ----
    weights = current_app.config["RANKING_WEIGHTS"]

    exp_score = scoring.calculate_experience_score(candidate.total_experience_years or 0, job.min_experience or 0)
    edu_score = scoring.calculate_education_score(candidate.education)
    proj_score = scoring.calculate_projects_score(candidate.projects_count or 0)

    required_list = job.get_required_skills()
    lcs_len = skill_match_lcs(candidate.get_skills(), required_list)
    lcs_bonus = (lcs_len / len(required_list) * 100) if required_list else 0
    skills_component = (match_percent or 0) * 0.7 + lcs_bonus * 0.3

    score_breakdown = [
        {"label": "ATS / Resume Score", "raw": candidate.ats_score or 0, "weight": weights.get("resume_score", 0.30)},
        {"label": "Job Match", "raw": match_percent or 0, "weight": weights.get("job_match", 0.35)},
        {"label": "Skills Alignment", "raw": round(skills_component, 2), "weight": weights.get("skills", 0.15)},
        {"label": "Experience Fit", "raw": exp_score, "weight": weights.get("experience", 0.10)},
        {"label": "Projects", "raw": proj_score, "weight": weights.get("projects", 0.05)},
        {"label": "Education", "raw": edu_score, "weight": weights.get("education", 0.05)},
    ]
    for row in score_breakdown:
        row["contribution"] = round(row["raw"] * row["weight"], 2)

    return render_template(
        "candidate_detail.html",
        candidate=candidate,
        job=job,
        required_skills=sorted(required_skills),
        candidate_skills=sorted(candidate_skills),
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        extra_skills=extra_skills,
        match_percent=match_percent,
        score_breakdown=score_breakdown,
        user_name=session.get("user_name"),
    )


@analysis_bp.route("/candidates/<int:candidate_id>/recalculate", methods=["POST"])
@login_required
def recalculate_score(candidate_id):
    """
    Re-runs job-match and final-score calculations against the job's
    CURRENT required skills, and saves the result. Needed because
    scores are normally calculated once at upload time and don't
    auto-update if the job's requirements change afterwards.
    """
    candidate, job = _get_owned_candidate(candidate_id)
    weights = current_app.config["RANKING_WEIGHTS"]

    candidate.job_match_percent = scoring.calculate_job_match_percent(
        candidate.get_skills(), job.get_required_skills()
    )
    candidate.final_score = scoring.calculate_final_score(candidate, job, weights)

    db.session.commit()
    flash("Score recalculated against the job's current requirements.", "success")
    return redirect(url_for("analysis.candidate_detail", candidate_id=candidate.id))


@analysis_bp.route("/candidates/<int:candidate_id>/analyze", methods=["POST"])
@login_required
def run_ai_analysis(candidate_id):
    candidate, job = _get_owned_candidate(candidate_id)
    missing_skills = scoring.get_missing_skills(candidate.get_skills(), job.get_required_skills())

    # Graph + topological sort determines the *order*; Gemini only narrates it.
    roadmap_order = generate_learning_roadmap(missing_skills)
    candidate.set_roadmap(roadmap_order)

    candidate.ai_summary = gemini_service.generate_summary(candidate, job)
    candidate.ai_feedback = gemini_service.generate_feedback(candidate, job, missing_skills)
    roadmap_narration = gemini_service.narrate_roadmap(candidate, roadmap_order)
    candidate.ai_feedback = f"{candidate.ai_feedback}\n\nLearning roadmap: {roadmap_narration}"

    db.session.commit()
    flash("AI analysis generated.", "success")
    return redirect(url_for("analysis.candidate_detail", candidate_id=candidate.id))


@analysis_bp.route("/candidates/<int:candidate_id>/shortlist", methods=["POST"])
@login_required
def shortlist(candidate_id):
    candidate, _ = _get_owned_candidate(candidate_id)
    candidate.status = "Shortlisted"
    db.session.commit()
    flash(f"{candidate.name} shortlisted.", "success")
    return redirect(url_for("analysis.candidate_detail", candidate_id=candidate.id))


@analysis_bp.route("/candidates/<int:candidate_id>/reject", methods=["POST"])
@login_required
def reject(candidate_id):
    candidate, _ = _get_owned_candidate(candidate_id)
    candidate.status = "Rejected"
    db.session.commit()
    flash(f"{candidate.name} rejected.", "info")
    return redirect(url_for("analysis.candidate_detail", candidate_id=candidate.id))