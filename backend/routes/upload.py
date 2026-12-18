"""
backend/routes/upload.py
------------------------------------------------------------------------
Job creation + resume upload routes.

Flow:
  1. Recruiter creates a Job (title, description, required skills,
     min experience, headcount, budget).
  2. Recruiter uploads one or more resumes (PDF/DOCX) against that
     Job. Each resume is parsed, scored (ATS + job-match), and saved
     as a Candidate row.
------------------------------------------------------------------------
"""

import os
import uuid

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    session, flash, current_app
)
from werkzeug.utils import secure_filename

from backend.models.database import db
from backend.models.job import Job
from backend.models.candidate import Candidate
from backend.routes.auth import login_required
from backend.services import resume_parser, ats, scoring

upload_bp = Blueprint("upload", __name__)


def _allowed_resume(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_RESUME_EXTENSIONS"]


@upload_bp.route("/jobs")
@login_required
def list_jobs():
    jobs = Job.query.filter_by(user_id=session["user_id"]).order_by(Job.created_at.desc()).all()
    return render_template("jobs.html", jobs=jobs, user_name=session.get("user_name"))


@upload_bp.route("/jobs/new", methods=["GET", "POST"])
@login_required
def new_job():
    if request.method == "GET":
        return render_template("job_new.html", user_name=session.get("user_name"))

    title = (request.form.get("title") or "").strip()
    description = (request.form.get("description") or "").strip()
    skills_raw = (request.form.get("required_skills") or "").strip()
    min_experience = request.form.get("min_experience") or 0
    headcount = request.form.get("headcount") or 1
    budget_units = request.form.get("budget_units") or 100

    if not title or not description:
        flash("Job title and description are required.", "danger")
        return redirect(url_for("upload.new_job"))

    job = Job(
        user_id=session["user_id"],
        title=title,
        description=description,
        min_experience=float(min_experience or 0),
        headcount=int(headcount or 1),
        budget_units=int(budget_units or 100),
    )
    job.set_required_skills(skills_raw.split(","))

    db.session.add(job)
    db.session.commit()

    flash(f"Job '{title}' created. Now upload resumes for it.", "success")
    return redirect(url_for("upload.upload_resumes", job_id=job.id))


@upload_bp.route("/jobs/<int:job_id>/upload", methods=["GET", "POST"])
@login_required
def upload_resumes(job_id):
    job = Job.query.filter_by(id=job_id, user_id=session["user_id"]).first_or_404()

    if request.method == "GET":
        return render_template("upload.html", job=job, user_name=session.get("user_name"))

    files = request.files.getlist("resumes")
    if not files or all(f.filename == "" for f in files):
        flash("Please choose at least one resume file.", "danger")
        return redirect(url_for("upload.upload_resumes", job_id=job.id))

    weights = current_app.config["RANKING_WEIGHTS"]
    saved_count, failed = 0, []

    for file in files:
        if not file or file.filename == "":
            continue
        if not _allowed_resume(file.filename):
            failed.append(f"{file.filename} (unsupported type)")
            continue

        try:
            safe_name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            save_path = os.path.join(current_app.config["RESUME_UPLOAD_FOLDER"], safe_name)
            file.save(save_path)

            parsed = resume_parser.parse_resume(save_path)

            candidate = Candidate(
                job_id=job.id,
                name=parsed["name"],
                email=parsed["email"],
                phone=parsed["phone"],
                resume_filename=file.filename,
                resume_path=save_path,
                raw_text=parsed["raw_text"],
                total_experience_years=parsed["total_experience_years"],
                education=parsed["education"],
                projects_count=parsed["projects_count"],
                # candidates with more experience are modeled as "costing"
                # proportionally more budget for the knapsack team-selector
                cost_units=max(int(parsed["total_experience_years"] * 4) + 5, 5),
            )
            candidate.set_skills(parsed["skills"])

            candidate.ats_score = ats.calculate_ats_score(
                parsed["raw_text"], parsed["skills"], parsed["total_experience_years"]
            )
            candidate.job_match_percent = scoring.calculate_job_match_percent(
                parsed["skills"], job.get_required_skills()
            )
            candidate.final_score = scoring.calculate_final_score(candidate, job, weights)

            db.session.add(candidate)
            saved_count += 1
        except Exception as e:
            current_app.logger.warning(f"Failed to process {file.filename}: {e}")
            failed.append(file.filename)

    db.session.commit()

    if saved_count:
        flash(f"{saved_count} resume(s) processed and scored successfully.", "success")
    if failed:
        flash(f"Could not process: {', '.join(failed)}", "warning")

    return redirect(url_for("ranking.job_ranking", job_id=job.id))
