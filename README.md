# AI Resume Screening & Smart Candidate Ranking System

**Live Demo:** https://ai-resume-screening-yyf0.onrender.com

> Hosted on Render's free tier, so the first load after inactivity can take up to ~50 seconds.

A Flask app that lets a recruiter post a job, upload resumes (PDF/DOCX),
and automatically parses, scores, and ranks candidates — combining
rule-based ATS scoring with three classic algorithm families and
Gemini AI narration.

## Features

- **Auth**: recruiter signup/login (session-based)
- **Jobs**: create job postings with required skills, min experience,
  headcount, and a hiring "budget"
- **Resume parsing**: PDF/DOCX text extraction, email/phone/skills/
  experience/education detection
- **Scoring**: ATS formatting score + job-match percentage + weighted
  composite final score
- **Algorithms**
  - **Greedy** (`backend/algorithms/greedy.py`): top-K shortlist by
    score, and a set-cover style "skill coverage" team builder
  - **Dynamic Programming** (`backend/algorithms/dp.py`): 0/1 knapsack
    to find the optimal team under a budget constraint, plus an LCS
    (longest common subsequence) skill-alignment score
  - **Graph + Topological Sort** (`backend/algorithms/graph.py`):
    builds a skill-prerequisite DAG and uses Kahn's algorithm to
    generate an ordered learning roadmap for a candidate's missing
    skills
- **Gemini AI**: candidate summary, feedback, and roadmap narration via
  the Gemini REST API (falls back to rule-based text if no API key is
  configured). Uses plain `requests` instead of the Google SDK, so it
  works on any Python version, including 3.13/3.14
- **Dashboard & Analytics**: Chart.js visualizations of score
  distribution, top skills, experience spread, and shortlist/reject
  breakdown

## Setup

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Optional) configure environment variables
copy .env.example .env
# edit .env and add your GEMINI_API_KEY if you want live AI text
# (the app works without it — it just uses fallback text)

# 4. Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

> Requires Python 3.10+ (tested up to 3.14).

## Using the App

1. Sign up and log in
2. Create a job (title, required skills, min experience, headcount)
3. Upload resumes (PDF/DOCX) - they are parsed and scored automatically
4. Open the ranking page for the greedy shortlist and knapsack team
5. Open a candidate for the score breakdown, AI analysis, and a
   **Recalculate** button if the job's required skills changed

## Project Structure

```
AI-Resume-Screening/
├── app.py                     # App factory + entry point
├── config.py                  # Environment-driven config
├── requirements.txt
├── backend/
│   ├── models/                # User, Job, Candidate (SQLAlchemy)
│   ├── routes/                # auth, dashboard, upload, analysis, ranking
│   ├── services/               # resume_parser, ats, scoring, gemini_service
│   ├── algorithms/            # greedy, dp, graph (topological sort)
│   ├── templates/             # Jinja2 HTML pages
│   └── static/                # css, js, uploaded resumes
└── instance/                  # SQLite DB (created automatically)
```

## Notes

- The SQLite database and `instance/` folder are created automatically
  on first run — no manual migration step needed.
- Without a `GEMINI_API_KEY`, AI summary/feedback/roadmap text falls
  back to rule-based sentences so the app remains fully functional.
- Uploaded resumes are saved under `backend/static/uploads/resumes/`
  with randomized filenames to avoid collisions.
