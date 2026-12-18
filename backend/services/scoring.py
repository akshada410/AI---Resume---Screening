"""
backend/services/scoring.py
------------------------------------------------------------------------
Combines the ATS score, job-match percentage and other signals into
the single weighted `final_score` used for ranking. Weights come from
config.RANKING_WEIGHTS so they're tunable in one place.
------------------------------------------------------------------------
"""

from backend.algorithms.dp import skill_match_lcs


def calculate_job_match_percent(candidate_skills, required_skills):
    """
    Raw overlap-based match: what fraction of the job's required
    skills does this candidate have? 0-100 scale.
    """
    required = {s.strip().lower() for s in required_skills if s.strip()}
    if not required:
        return 100.0  # no specific requirements -> nothing to fail on

    have = {s.strip().lower() for s in candidate_skills}
    overlap = required & have
    return round((len(overlap) / len(required)) * 100, 2)


def get_missing_skills(candidate_skills, required_skills):
    have = {s.strip().lower() for s in candidate_skills}
    required = {s.strip().lower() for s in required_skills if s.strip()}
    return sorted(required - have)


def calculate_experience_score(candidate_years, min_required_years):
    """0-100: meets/exceeds requirement = 100, scales down linearly below it."""
    if min_required_years <= 0:
        return 100.0
    if candidate_years >= min_required_years:
        return 100.0
    return round(max(candidate_years / min_required_years, 0) * 100, 2)


def calculate_education_score(education_text):
    return 100.0 if education_text and education_text != "Not specified" else 40.0


def calculate_projects_score(projects_count):
    return round(min(projects_count, 5) / 5 * 100, 2)


def calculate_final_score(candidate, job, weights):
    """
    Weighted composite score (0-100) combining:
      - ats_score            (resume formatting/completeness)
      - job_match_percent    (required-skill overlap)
      - skills breadth bonus (LCS alignment with priority order)
      - experience fit
      - project count
      - education presence

    Args:
        candidate: Candidate model instance (scores/fields already set
                   for ats_score / job_match_percent before calling)
        job: Job model instance
        weights: dict, e.g. config.RANKING_WEIGHTS

    Returns:
        float, 0-100
    """
    exp_score = calculate_experience_score(candidate.total_experience_years or 0, job.min_experience or 0)
    edu_score = calculate_education_score(candidate.education)
    proj_score = calculate_projects_score(candidate.projects_count or 0)

    # LCS gives a small ordering-aware nudge on top of raw overlap,
    # normalized against the number of required skills.
    required = job.get_required_skills()
    lcs_len = skill_match_lcs(candidate.get_skills(), required)
    lcs_bonus = (lcs_len / len(required) * 100) if required else 0

    skills_component = (candidate.job_match_percent or 0) * 0.7 + lcs_bonus * 0.3

    final = (
        (candidate.ats_score or 0) * weights.get("resume_score", 0.30) +
        (candidate.job_match_percent or 0) * weights.get("job_match", 0.35) +
        skills_component * weights.get("skills", 0.15) +
        exp_score * weights.get("experience", 0.10) +
        proj_score * weights.get("projects", 0.05) +
        edu_score * weights.get("education", 0.05)
    )

    return round(min(final, 100.0), 2)
