"""
backend/services/ats.py
------------------------------------------------------------------------
ATS (Applicant Tracking System) formatting/completeness score.

This is independent of any specific job - it measures how "parseable"
and complete the resume itself is: does it have contact info, a
clear skills section, quantifiable experience, education, etc. Real
ATS systems reject or down-rank resumes that are hard to parse or
missing basic sections, so we approximate that here with simple,
transparent rules (0-100 scale).
------------------------------------------------------------------------
"""

import re

SECTION_KEYWORDS = {
    "contact": [r"@", r"\+?\d{10}"],
    "summary": [r"\bsummary\b", r"\bobjective\b", r"\bprofile\b"],
    "experience": [r"\bexperience\b", r"\bwork history\b", r"\bemployment\b"],
    "education": [r"\beducation\b", r"\bacademic\b"],
    "skills": [r"\bskills\b", r"\btechnologies\b", r"\btech stack\b"],
    "projects": [r"\bprojects?\b"],
}

WEIGHTS = {
    "contact": 15,
    "summary": 10,
    "experience": 25,
    "education": 15,
    "skills": 20,
    "projects": 10,
    "length": 5,
}


def _section_present(text: str, patterns: list) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def calculate_ats_score(raw_text: str, skills_found: list, experience_years: float) -> float:
    """
    Returns an ATS score 0-100 based on:
      - presence of key resume sections (contact, summary, experience,
        education, skills, projects)
      - resume length being in a reasonable range (not empty, not a
        wall of unstructured text)
      - number of recognizable skills detected
    """
    if not raw_text or not raw_text.strip():
        return 0.0

    score = 0.0

    for section, patterns in SECTION_KEYWORDS.items():
        if _section_present(raw_text, patterns):
            score += WEIGHTS[section]

    # Length sanity check: too short (< 150 chars) suggests a parsing
    # failure or an empty/near-empty resume.
    word_count = len(raw_text.split())
    if 150 <= word_count <= 2000:
        score += WEIGHTS["length"]
    elif word_count > 0:
        score += WEIGHTS["length"] * 0.5

    # Small bonus for breadth of recognizable skills (capped)
    skill_bonus = min(len(skills_found), 10) * 0.5
    score = min(score + skill_bonus, 100.0)

    return round(score, 2)
