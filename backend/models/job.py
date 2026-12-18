"""
backend/models/job.py
------------------------------------------------------------------------
A job posting created by a recruiter. Required skills and prerequisite
skill pairs are stored as JSON text so the graph/topological-sort
algorithm can rebuild a skill-dependency graph per job.
------------------------------------------------------------------------
"""

import json
from datetime import datetime

from backend.models.database import db


class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_skills_json = db.Column(db.Text, default="[]")   # JSON list[str]
    min_experience = db.Column(db.Float, default=0)           # years
    headcount = db.Column(db.Integer, default=1)              # positions to fill
    budget_units = db.Column(db.Integer, default=100)         # abstract "cost budget" for DP team-selection
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    candidates = db.relationship("Candidate", backref="job", lazy=True, cascade="all, delete-orphan")

    # ---- helpers -----------------------------------------------------
    def get_required_skills(self):
        try:
            return json.loads(self.required_skills_json or "[]")
        except (ValueError, TypeError):
            return []

    def set_required_skills(self, skills_list):
        self.required_skills_json = json.dumps([s.strip() for s in skills_list if s.strip()])

    def __repr__(self):
        return f"<Job {self.title}>"
