"""
backend/routes/ranking.py
------------------------------------------------------------------------
Ranking page for a single job: shows all candidates sorted by
final_score, plus two algorithm-driven views:

  - Greedy Shortlist: top `headcount` candidates by score alone
    (algorithms/greedy.greedy_shortlist)
  - Greedy Skill Coverage: smallest team that collectively covers
    every required skill (algorithms/greedy.greedy_skill_coverage)
  - Optimal Team (DP): best-scoring subset of candidates that fits
    within the job's budget_units (algorithms/dp.optimal_team_knapsack)
------------------------------------------------------------------------
"""

from flask import Blueprint, render_template, session

from backend.models.job import Job
from backend.models.candidate import Candidate
from backend.routes.auth import login_required
from backend.algorithms.greedy import greedy_shortlist, greedy_skill_coverage
from backend.algorithms.dp import optimal_team_knapsack

ranking_bp = Blueprint("ranking", __name__)


@ranking_bp.route("/jobs/<int:job_id>/ranking")
@login_required
def job_ranking(job_id):
    job = Job.query.filter_by(id=job_id, user_id=session["user_id"]).first_or_404()
    candidates = Candidate.query.filter_by(job_id=job.id).order_by(Candidate.final_score.desc()).all()

    shortlist = greedy_shortlist(candidates, headcount=job.headcount or 1)
    coverage = greedy_skill_coverage(candidates, job.get_required_skills())
    knapsack = optimal_team_knapsack(candidates, job.budget_units or 0)

    return render_template(
        "ranking.html",
        job=job,
        candidates=candidates,
        shortlist=shortlist,
        coverage=coverage,
        knapsack=knapsack,
        user_name=session.get("user_name"),
    )
