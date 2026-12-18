"""
backend/services/gemini_service.py
------------------------------------------------------------------------
Thin wrapper around Google's Gemini API for the three AI-generated
pieces of text shown on the candidate analysis page:

  1. generate_summary()   - short recruiter-facing candidate summary
  2. generate_feedback()  - constructive feedback on strengths/gaps
  3. narrate_roadmap()    - turns the topologically-sorted skill
                             roadmap (backend/algorithms/graph.py)
                             into a friendly paragraph

If GEMINI_API_KEY isn't configured (e.g. local dev without a key),
every function degrades gracefully to a rule-based fallback string
instead of raising, so the rest of the app keeps working.
------------------------------------------------------------------------
"""

"""
backend/services/gemini_service.py
------------------------------------------------------------------------
Thin wrapper around Google's Gemini API for the three AI-generated
pieces of text shown on the candidate analysis page:

  1. generate_summary()   - short recruiter-facing candidate summary
  2. generate_feedback()  - constructive feedback on strengths/gaps
  3. narrate_roadmap()    - turns the topologically-sorted skill
                             roadmap (backend/algorithms/graph.py)
                             into a friendly paragraph

If GEMINI_API_KEY isn't configured (e.g. local dev without a key),
every function degrades gracefully to a rule-based fallback string
instead of raising, so the rest of the app keeps working.

NOTE: this calls the Gemini REST API directly with `requests` instead
of the `google-generativeai` SDK. The SDK pulls in `protobuf`, whose
compiled C-extension is currently incompatible with Python 3.13+/3.14
(a known upstream bug, unresolved as of mid-2025 - see
https://github.com/protocolbuffers/protobuf/issues/12186). Calling the
plain HTTPS endpoint sidesteps that dependency entirely and works on
any Python version.
------------------------------------------------------------------------
"""

import requests
from flask import current_app

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _call_gemini(prompt: str) -> str | None:
    api_key = current_app.config.get("GEMINI_API_KEY")
    model_name = current_app.config.get("GEMINI_MODEL", "gemini-1.5-flash")

    if not api_key:
        return None

    url = f"{GEMINI_API_BASE}/{model_name}:generateContent?key={api_key}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        resp = requests.post(url, json=payload, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (requests.RequestException, KeyError, IndexError) as e:
        current_app.logger.warning(f"Gemini generation failed, using fallback: {e}")
        return None


def _safe_generate(prompt: str, fallback: str) -> str:
    text = _call_gemini(prompt)
    return text or fallback


def generate_summary(candidate, job) -> str:
    fallback = (
        f"{candidate.name} has {candidate.total_experience_years or 0} years of experience "
        f"and matches {candidate.job_match_percent or 0}% of the required skills for {job.title}. "
        f"Detected skills: {', '.join(candidate.get_skills()) or 'none detected'}."
    )
    prompt = (
        "You are an HR assistant. Write a concise 3-4 sentence professional summary of this "
        f"candidate for the role of '{job.title}'.\n"
        f"Candidate name: {candidate.name}\n"
        f"Experience: {candidate.total_experience_years} years\n"
        f"Education: {candidate.education}\n"
        f"Detected skills: {', '.join(candidate.get_skills())}\n"
        f"Job required skills: {', '.join(job.get_required_skills())}\n"
        f"Job match: {candidate.job_match_percent}%\n"
        "Keep it factual and neutral, no headers, plain prose only."
    )
    return _safe_generate(prompt, fallback)


def generate_feedback(candidate, job, missing_skills) -> str:
    fallback = (
        f"Strengths: {', '.join(candidate.get_skills()) or 'general profile fit'}. "
        f"Gaps: {', '.join(missing_skills) or 'none identified'}. "
        f"Consider {'shortlisting' if (candidate.job_match_percent or 0) >= 60 else 'reviewing further before deciding on'} "
        "this candidate."
    )
    prompt = (
        "You are an HR assistant giving constructive, balanced feedback on a resume for a "
        f"'{job.title}' role. List 2-3 strengths and 2-3 gaps in plain prose (no markdown headers).\n"
        f"Candidate skills: {', '.join(candidate.get_skills())}\n"
        f"Missing required skills: {', '.join(missing_skills)}\n"
        f"Experience: {candidate.total_experience_years} years (job requires {job.min_experience})\n"
    )
    return _safe_generate(prompt, fallback)


def narrate_roadmap(candidate, ordered_roadmap) -> str:
    if not ordered_roadmap:
        return f"{candidate.name} already covers all required skills for this role - no learning roadmap needed."

    fallback = (
        f"To close the remaining skill gaps, we recommend learning in this order: "
        f"{' -> '.join(ordered_roadmap)}. This order respects typical prerequisites "
        "(e.g. foundational skills before the tools built on top of them)."
    )
    prompt = (
        "You are a career coach. A candidate is missing some skills for a job. Below is the "
        "recommended learning order (already correctly sequenced by prerequisite - do not reorder it). "
        "Write a short, encouraging 2-3 sentence explanation of this roadmap in plain prose.\n"
        f"Roadmap order: {' -> '.join(ordered_roadmap)}"
    )
    return _safe_generate(prompt, fallback)
